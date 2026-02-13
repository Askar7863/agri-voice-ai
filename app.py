"""
app.py — Flask application that serves Twilio Voice webhooks AND the
farmer-management REST API.

Webhook Endpoints (Twilio)
──────────────────────────
POST /voice          Twilio hits this when the callee picks up.
POST /gather         Receives DTMF / speech results from <Gather>.
POST /call-status    Receives call lifecycle status callbacks.

REST API Endpoints (UI)
───────────────────────
GET   /api/farmers                      List all farmers
POST  /api/farmers                      Create a farmer
GET   /api/farmers/<id>                 Get a farmer
PUT   /api/farmers/<id>                 Update a farmer
DELETE /api/farmers/<id>                Delete a farmer

GET   /api/farmers/<id>/checklist       Get checklist
POST  /api/farmers/<id>/checklist       Generate / regenerate checklist
PUT   /api/farmers/<id>/checklist/<ck>  Update single checklist item

POST  /api/farmers/<id>/call            Trigger a call to the farmer
GET   /api/farmers/<id>/calls           Call history

GET   /api/dashboard/stats              Dashboard summary

GET   /health                           Health-check
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from flask import Flask, Response, request, jsonify, send_from_directory
from flask_cors import CORS

from config import (
    BASE_URL,
    CLOSING_MESSAGE,
    DTMF_NUM_DIGITS,
    FLASK_DEBUG,
    FLASK_PORT,
    INPUT_TYPE,
    INTRO_MESSAGE,
    LOG_FILE,
    LOG_LEVEL,
    MAX_RETRIES,
    MAX_SPEECH_TIME,
    QUESTIONS,
    SPEECH_LANGUAGE,
    SPEECH_TIMEOUT,
)
from call_store import (
    add_llm_analysis,
    add_response,
    advance_question,
    create_session,
    finish_session,
    get_session,
    increment_retry,
    update_session,
)
from llm_processor import analyse_response, decide_next_question
import farmer_store
import checklist_store
import call_history
from question_generator import generate_questions_from_checklist, map_responses_to_checklist
from make_call import make_call

# ── Logging setup ────────────────────────────────────────────────────────────

def _setup_logging() -> None:
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    formatter = logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # File handler (rotating 5 MB × 3 backups)
    fh = RotatingFileHandler(LOG_FILE, maxBytes=5_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(formatter)
    # Console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))
    root.addHandler(fh)
    root.addHandler(ch)

_setup_logging()
logger = logging.getLogger(__name__)

# ── Flask app ────────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder="frontend_build", static_url_path="")
CORS(app)

# In-memory map: CallSid → farmer_id + dynamic questions for that call
_call_farmer_map: dict[str, dict] = {}


# ── TwiML helpers ────────────────────────────────────────────────────────────

def _twiml_response(body: str) -> Response:
    """Wrap raw TwiML XML in a proper Flask response."""
    return Response(body, mimetype="application/xml")


def _build_gather_twiml(question_text: str) -> str:
    """
    Build TwiML that speaks a question and uses <Gather> to capture DTMF
    key-presses (or speech, depending on INPUT_TYPE config).
    """
    if INPUT_TYPE == "dtmf":
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="dtmf"
            numDigits="{DTMF_NUM_DIGITS}"
            timeout="{MAX_SPEECH_TIME}"
            action="{BASE_URL}/gather"
            method="POST">
        <Say voice="Polly.Joanna">{question_text}</Say>
    </Gather>
    <!-- Fallback when no input detected -->
    <Redirect method="POST">{BASE_URL}/gather</Redirect>
</Response>"""
    else:
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="{INPUT_TYPE}"
            timeout="{MAX_SPEECH_TIME}"
            speechTimeout="{SPEECH_TIMEOUT}"
            language="{SPEECH_LANGUAGE}"
            action="{BASE_URL}/gather"
            method="POST">
        <Say voice="Polly.Joanna">{question_text}</Say>
    </Gather>
    <!-- Fallback when no input detected -->
    <Redirect method="POST">{BASE_URL}/gather</Redirect>
</Response>"""


def _build_say_twiml(text: str, hangup: bool = False) -> str:
    """Build TwiML that simply speaks and optionally hangs up."""
    hangup_tag = "<Hangup/>" if hangup else ""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="Polly.Joanna">{text}</Say>
    {hangup_tag}
</Response>"""


# ── Webhook: /voice — called when the callee picks up ────────────────────────

@app.route("/voice", methods=["POST"])
def voice_webhook():
    """
    Handle the initial call connection.

    If the call was triggered via the API for a specific farmer,
    use dynamically generated questions from their checklist.
    Otherwise fall back to the default QUESTIONS list.
    """
    call_sid = request.form.get("CallSid", "unknown")
    to_number = request.form.get("To", "unknown")

    logger.info("Call answered  CallSid=%s  To=%s", call_sid, to_number)

    # Check if this call has farmer-specific dynamic questions
    call_meta = _call_farmer_map.get(call_sid)
    if call_meta and call_meta.get("questions"):
        questions = call_meta["questions"]
    else:
        questions = list(QUESTIONS)

    # Override session questions with dynamic ones
    session = create_session(call_sid, to_number)
    session["questions"] = questions
    if call_meta:
        session["farmer_id"] = call_meta.get("farmer_id")

    if not questions:
        logger.warning("No questions configured — ending call immediately")
        return _twiml_response(_build_say_twiml(CLOSING_MESSAGE, hangup=True))

    first_q = questions[0]
    first_prompt = first_q["prompt"] if isinstance(first_q, dict) else first_q
    intro_and_question = f"{INTRO_MESSAGE} Here is the first question. {first_prompt}"

    twiml = _build_gather_twiml(intro_and_question)
    return _twiml_response(twiml)


# ── Webhook: /gather — called with speech-to-text results ────────────────────

@app.route("/gather", methods=["POST"])
def gather_webhook():
    """
    Process one Gather result, save the answer, optionally analyse via LLM,
    then either ask the next question or close the call.
    """
    call_sid = request.form.get("CallSid", "unknown")

    # DTMF digit(s) or speech — check both fields
    digits = request.form.get("Digits", "").strip()
    speech_result = request.form.get("SpeechResult", "").strip()
    user_input = digits or speech_result  # DTMF takes priority

    session = get_session(call_sid)
    if session is None:
        logger.error("No session for CallSid=%s — hanging up", call_sid)
        return _twiml_response(_build_say_twiml("Sorry, an error occurred. Goodbye.", hangup=True))

    q_index = session["question_index"]
    questions = session["questions"]
    current_q = questions[q_index] if q_index < len(questions) else None

    # Extract prompt text and options map from current question
    if isinstance(current_q, dict):
        current_prompt = current_q["prompt"]
        current_options = current_q.get("options", {})
    else:
        current_prompt = current_q or "unknown"
        current_options = {}

    # ── Handle no input detected (silence / timeout) ─────────────────────────
    if not user_input:
        retry = increment_retry(call_sid)
        logger.warning(
            "No input  CallSid=%s  Q[%d]  retry=%d/%d",
            call_sid, q_index, retry, MAX_RETRIES,
        )
        if retry <= MAX_RETRIES and current_q:
            retry_prompt = (
                "I didn't receive your input. Please try again. "
                f"{current_prompt}"
            )
            return _twiml_response(_build_gather_twiml(retry_prompt))
        else:
            add_response(call_sid, current_prompt, "[no response]")
            new_index = advance_question(call_sid)
            if new_index < len(questions):
                update_session(call_sid, question_index=new_index)
                nq = questions[new_index]
                np = nq["prompt"] if isinstance(nq, dict) else nq
                prompt = f"Let's move on. {np}"
                return _twiml_response(_build_gather_twiml(prompt))
            else:
                finish_session(call_sid, status="completed")
                return _twiml_response(_build_say_twiml(CLOSING_MESSAGE, hangup=True))

    # ── Validate DTMF digit against allowed options ──────────────────────────
    if digits and current_options and digits not in current_options:
        retry = increment_retry(call_sid)
        logger.warning(
            "Invalid digit '%s'  CallSid=%s  Q[%d]  retry=%d/%d",
            digits, call_sid, q_index, retry, MAX_RETRIES,
        )
        if retry <= MAX_RETRIES:
            valid_keys = ", ".join(current_options.keys())
            retry_prompt = (
                f"Sorry, {digits} is not a valid option. "
                f"Please press {valid_keys}. {current_prompt}"
            )
            return _twiml_response(_build_gather_twiml(retry_prompt))
        else:
            add_response(call_sid, current_prompt, f"[invalid: {digits}]")
            new_index = advance_question(call_sid)
            if new_index < len(questions):
                update_session(call_sid, question_index=new_index)
                nq = questions[new_index]
                np = nq["prompt"] if isinstance(nq, dict) else nq
                prompt = f"Let's move on. {np}"
                return _twiml_response(_build_gather_twiml(prompt))
            else:
                finish_session(call_sid, status="completed")
                return _twiml_response(_build_say_twiml(CLOSING_MESSAGE, hangup=True))

    # ── Valid input — resolve the human-readable answer ──────────────────────
    if digits and current_options:
        answer_label = current_options[digits]
        answer_raw = digits
    else:
        answer_label = user_input
        answer_raw = user_input

    logger.info(
        "Input received  CallSid=%s  Q[%d]  digit=%s  answer='%s'",
        call_sid, q_index, answer_raw, answer_label,
    )
    add_response(call_sid, current_prompt, answer_label)

    # ── Optional LLM analysis ────────────────────────────────────────────────
    analysis = analyse_response(
        question=current_prompt,
        answer=answer_label,
        conversation_history=session.get("responses", []),
    )
    add_llm_analysis(call_sid, analysis)

    # ── Decide next question ─────────────────────────────────────────────────
    next_index = decide_next_question(q_index, questions, answer_label, analysis)

    if next_index is not None and next_index < len(questions):
        update_session(call_sid, question_index=next_index, retry_count=0)
        nq = questions[next_index]
        np = nq["prompt"] if isinstance(nq, dict) else nq
        prompt = f"Thank you. Next question: {np}"
        return _twiml_response(_build_gather_twiml(prompt))

    # ── All questions done ───────────────────────────────────────────────────
    finish_session(call_sid, status="completed")
    return _twiml_response(_build_say_twiml(CLOSING_MESSAGE, hangup=True))


# ── Webhook: /call-status — lifecycle status callbacks ───────────────────────

@app.route("/call-status", methods=["POST"])
def call_status_webhook():
    """
    Log Twilio call-status events and, on completion, update the farmer's
    checklist from the call responses.
    """
    call_sid = request.form.get("CallSid", "unknown")
    call_status = request.form.get("CallStatus", "unknown")
    duration = request.form.get("CallDuration", "")
    error_code = request.form.get("ErrorCode", "")
    error_message = request.form.get("ErrorMessage", "")

    logger.info(
        "Call status  CallSid=%s  status=%s  duration=%s  error=%s/%s",
        call_sid, call_status, duration, error_code, error_message,
    )

    # Persist session on terminal statuses
    if call_status in ("completed", "busy", "no-answer", "failed", "canceled"):
        session = get_session(call_sid)
        if session:
            finish_session(call_sid, status=call_status)

        # Link call to farmer and update checklist
        call_meta = _call_farmer_map.pop(call_sid, None)
        if call_meta and session:
            farmer_id = call_meta.get("farmer_id")
            dyn_questions = call_meta.get("questions", [])
            responses = session.get("responses", [])

            if farmer_id and responses:
                # Map raw responses to checklist item IDs
                mapped = map_responses_to_checklist(dyn_questions, responses)

                # Update checklist
                updated_items, changes = checklist_store.apply_call_responses(farmer_id, mapped)

                # Record in call history
                call_history.add_call_record(
                    farmer_id=farmer_id,
                    call_sid=call_sid,
                    responses=mapped,
                    checklist_changes=changes,
                    duration=int(duration) if duration else None,
                    status=call_status,
                )
                logger.info(
                    "Farmer %s checklist updated: %d changes from call %s",
                    farmer_id, len(changes), call_sid,
                )

    return Response("OK", status=200)


# ── Health check ─────────────────────────────────────────────────────────────

@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok"}


# ══════════════════════════════════════════════════════════════════════════════
#  REST API — Farmer Management
# ══════════════════════════════════════════════════════════════════════════════

# ── Farmers CRUD ─────────────────────────────────────────────────────────────

@app.route("/api/farmers", methods=["GET"])
def api_list_farmers():
    farmers = farmer_store.list_farmers()
    # Enrich with checklist stats
    for f in farmers:
        f["checklist_stats"] = checklist_store.get_checklist_stats(f["id"])
        f["call_count"] = call_history.get_call_count(f["id"])
    return jsonify(farmers)


@app.route("/api/farmers", methods=["POST"])
def api_create_farmer():
    data = request.get_json(force=True)
    required = ["name", "phone"]
    missing = [k for k in required if not data.get(k)]
    if missing:
        return jsonify({"error": f"Missing required fields: {missing}"}), 400

    # Ensure phone has country code prefix
    phone = data["phone"].strip()
    if not phone.startswith("+"):
        phone = "+91" + phone  # Default to India country code

    farmer = farmer_store.create_farmer(
        name=data["name"],
        phone=phone,
        location=data.get("location", ""),
        land_acres=data.get("land_acres", 0),
        crop=data.get("crop", ""),
        irrigation_mode=data.get("irrigation_mode", ""),
        soil_type=data.get("soil_type", ""),
        sowing_date=data.get("sowing_date", ""),
    )

    # Auto-generate checklist if crop is provided
    if farmer.get("crop"):
        checklist_store.generate_checklist(farmer)

    return jsonify(farmer), 201


@app.route("/api/farmers/<farmer_id>", methods=["GET"])
def api_get_farmer(farmer_id: str):
    farmer = farmer_store.get_farmer(farmer_id)
    if not farmer:
        return jsonify({"error": "Farmer not found"}), 404
    farmer["checklist_stats"] = checklist_store.get_checklist_stats(farmer_id)
    farmer["call_count"] = call_history.get_call_count(farmer_id)
    return jsonify(farmer)


@app.route("/api/farmers/<farmer_id>", methods=["PUT"])
def api_update_farmer(farmer_id: str):
    data = request.get_json(force=True)
    farmer = farmer_store.update_farmer(farmer_id, data)
    if not farmer:
        return jsonify({"error": "Farmer not found"}), 404

    # Recalculate checklist if crop or sowing_date changed
    if "crop" in data or "sowing_date" in data:
        checklist_store.recalculate_checklist(farmer)

    return jsonify(farmer)


@app.route("/api/farmers/<farmer_id>", methods=["DELETE"])
def api_delete_farmer(farmer_id: str):
    if not farmer_store.delete_farmer(farmer_id):
        return jsonify({"error": "Farmer not found"}), 404
    checklist_store.delete_checklist(farmer_id)
    call_history.delete_history(farmer_id)
    return jsonify({"deleted": True})


# ── Checklists ───────────────────────────────────────────────────────────────

@app.route("/api/farmers/<farmer_id>/checklist", methods=["GET"])
def api_get_checklist(farmer_id: str):
    farmer = farmer_store.get_farmer(farmer_id)
    if not farmer:
        return jsonify({"error": "Farmer not found"}), 404
    items = checklist_store.get_checklist(farmer_id)
    if items is None:
        return jsonify([])
    return jsonify(items)


@app.route("/api/farmers/<farmer_id>/checklist", methods=["POST"])
def api_generate_checklist(farmer_id: str):
    """Generate (or regenerate) checklist for a farmer."""
    farmer = farmer_store.get_farmer(farmer_id)
    if not farmer:
        return jsonify({"error": "Farmer not found"}), 404
    action = request.get_json(silent=True) or {}
    if action.get("recalculate"):
        items = checklist_store.recalculate_checklist(farmer)
    else:
        items = checklist_store.generate_checklist(farmer)
    return jsonify(items), 201


@app.route("/api/farmers/<farmer_id>/checklist/<item_id>", methods=["PUT"])
def api_update_checklist_item(farmer_id: str, item_id: str):
    data = request.get_json(force=True)
    item = checklist_store.update_item(farmer_id, item_id, data)
    if item is None:
        return jsonify({"error": "Item not found"}), 404
    return jsonify(item)


# ── Calls ────────────────────────────────────────────────────────────────────

@app.route("/api/farmers/<farmer_id>/call", methods=["POST"])
def api_trigger_call(farmer_id: str):
    """
    Trigger an outbound call to a farmer.
    Generates dynamic questions from their current checklist.
    """
    farmer = farmer_store.get_farmer(farmer_id)
    if not farmer:
        return jsonify({"error": "Farmer not found"}), 404

    phone = farmer.get("phone")
    if not phone:
        return jsonify({"error": "Farmer has no phone number"}), 400

    # Generate dynamic questions from checklist
    items = checklist_store.get_checklist(farmer_id)
    if not items:
        # Generate checklist first
        items = checklist_store.generate_checklist(farmer)

    dyn_questions = generate_questions_from_checklist(items)
    if not dyn_questions:
        return jsonify({"error": "No pending checklist items to ask about"}), 400

    try:
        call_sid = make_call(phone)
    except Exception as e:
        logger.error("Failed to initiate call to %s: %s", phone, e)
        return jsonify({"error": str(e)}), 500

    # Store mapping so /voice and /call-status can use farmer-specific questions
    _call_farmer_map[call_sid] = {
        "farmer_id": farmer_id,
        "questions": dyn_questions,
    }

    return jsonify({
        "call_sid": call_sid,
        "farmer_id": farmer_id,
        "questions_count": len(dyn_questions),
        "message": f"Call initiated to {phone}",
    }), 201


@app.route("/api/farmers/<farmer_id>/calls", methods=["GET"])
def api_call_history(farmer_id: str):
    farmer = farmer_store.get_farmer(farmer_id)
    if not farmer:
        return jsonify({"error": "Farmer not found"}), 404
    history = call_history.get_call_history(farmer_id)
    return jsonify(history)


# ── Dashboard ────────────────────────────────────────────────────────────────

@app.route("/api/dashboard/stats", methods=["GET"])
def api_dashboard_stats():
    farmers = farmer_store.list_farmers()
    total_farmers = len(farmers)
    total_calls = sum(call_history.get_call_count(f["id"]) for f in farmers)
    total_pending = 0
    total_done = 0
    total_at_risk = 0
    for f in farmers:
        stats = checklist_store.get_checklist_stats(f["id"])
        total_pending += stats.get("pending", 0)
        total_done += stats.get("done", 0)
        total_at_risk += stats.get("at_risk", 0)

    return jsonify({
        "total_farmers": total_farmers,
        "total_calls": total_calls,
        "total_checklist_items": total_pending + total_done + total_at_risk,
        "pending_items": total_pending,
        "done_items": total_done,
        "at_risk_items": total_at_risk,
    })


# ══════════════════════════════════════════════════════════════════════════════
#  Serve React frontend (production build)
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path):
    """Serve the React build.  Falls back to index.html for client-side routing."""
    build_dir = os.path.join(os.path.dirname(__file__), "frontend_build")
    if path and os.path.isfile(os.path.join(build_dir, path)):
        return send_from_directory(build_dir, path)
    index = os.path.join(build_dir, "index.html")
    if os.path.isfile(index):
        return send_from_directory(build_dir, "index.html")
    return jsonify({"message": "Twilio Farmer Management API running. Frontend not built yet."})


# ── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logger.info("Starting Twilio AI Caller webhook server on port %d", FLASK_PORT)
    app.run(host="0.0.0.0", port=FLASK_PORT, debug=FLASK_DEBUG)
