# Twilio AI-Powered Automated Calling System

An outbound calling system built with **Python + Flask + Twilio Voice API + OpenAI**.  
It places phone calls, asks a configurable list of questions, captures spoken answers via Twilio speech recognition, optionally analyses responses with an LLM, and stores everything in structured JSON files.

---

## Folder Structure

```
twilio_caller/
├── .env                 # Secrets (never commit)
├── .env.example         # Template for .env
├── .gitignore
├── requirements.txt
├── README.md            # ← you are here
├── config.py            # Central configuration & question list
├── app.py               # Flask webhook server (voice, gather, status)
├── make_call.py         # CLI script to initiate an outbound call
├── llm_processor.py     # OpenAI integration for response analysis
├── call_store.py        # In-memory session + JSON file persistence
├── logs/                # Rotating log files (auto-created)
└── call_data/           # One JSON file per completed call (auto-created)
```

---

## How It Works

```
┌──────────┐  REST API   ┌───────────┐  PSTN   ┌──────────┐
│make_call  │───────────►│  Twilio    │────────►│  Callee  │
│  .py      │            │  Cloud     │         │  Phone   │
└──────────┘             └─────┬─────┘         └────┬─────┘
                               │ POST /voice         │ picks up
                               ▼                     │
                         ┌───────────┐               │
                         │  app.py   │◄──────────────┘
                         │  Flask    │  POST /gather (speech→text)
                         └─────┬─────┘
                               │
                    ┌──────────┴──────────┐
                    │ llm_processor.py    │  (optional OpenAI analysis)
                    │ call_store.py       │  (save to JSON)
                    └─────────────────────┘
```

### Call Flow

1. **`make_call.py`** tells Twilio to dial the target number.
2. When the callee answers, Twilio POSTs to **`/voice`**.
3. The server plays an introduction and asks **Question 1** using `<Gather input="speech">`.
4. The callee speaks their answer; Twilio transcribes it and POSTs to **`/gather`**.
5. The answer is saved; optionally sent to OpenAI for sentiment/analysis.
6. Based on the LLM result (or simple sequential logic), the next question is selected.
7. Steps 3-6 repeat until all questions are done.
8. A closing message is played and the call ends with `<Hangup/>`.
9. Call status events are logged via **`/call-status`**.

---

## Prerequisites

| Tool | Purpose |
|------|---------|
| Python 3.11+ | Runtime |
| Twilio account | [twilio.com/console](https://www.twilio.com/console) — get Account SID, Auth Token, and a phone number |
| OpenAI API key | [platform.openai.com](https://platform.openai.com/) (optional — set `LLM_ENABLED=false` to skip) |
| ngrok | Expose localhost to the internet for Twilio webhooks |

---

## Setup Instructions

### 1. Install dependencies

```bash
cd twilio_caller
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy the example and fill in your real values:

```bash
cp .env.example .env
```

Edit `.env`:

```env
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_PHONE_NUMBER=+1234567890
OPENAI_API_KEY=sk-xxxxxxxx
BASE_URL=https://xxxx-xxxx.ngrok-free.app
```

### 3. Start ngrok

In a **separate terminal**:

```bash
ngrok http 5000
```

Copy the `https://xxxx-xxxx.ngrok-free.app` URL and paste it into `.env` as `BASE_URL`.

> **Important:** Every time you restart ngrok (free tier) you get a new URL.  
> Update `BASE_URL` in `.env` each time.

### 4. Start the Flask webhook server

```bash
python app.py
```

You should see:

```
Starting Twilio AI Caller webhook server on port 5000
 * Running on http://0.0.0.0:5000
```

### 5. Place a call

In a **second terminal** (same virtual env):

```bash
python make_call.py +1234567890
```

Replace `+1234567890` with the real target phone number in E.164 format.

---

## Customising the Questions

Open `config.py` and edit the `QUESTIONS` list:

```python
QUESTIONS: list[str] = [
    "Are you interested in this job opportunity?",
    "How many years of experience do you have?",
    "When can you join?",
    "What is your expected salary range?",   # ← add more here
]
```

You can also change `INTRO_MESSAGE` and `CLOSING_MESSAGE` in the same file.

---

## Output

After each call, a JSON file is saved in `call_data/`:

```json
{
  "call_sid": "CA1234567890abcdef",
  "to_number": "+1234567890",
  "started_at": "2026-02-13T12:00:00+00:00",
  "ended_at": "2026-02-13T12:03:45+00:00",
  "status": "completed",
  "questions": [
    "Are you interested in this job opportunity?",
    "How many years of experience do you have?",
    "When can you join?"
  ],
  "responses": [
    {
      "question": "Are you interested in this job opportunity?",
      "answer": "Yes, I am very interested.",
      "timestamp": "2026-02-13T12:01:10+00:00"
    },
    {
      "question": "How many years of experience do you have?",
      "answer": "I have about five years of experience.",
      "timestamp": "2026-02-13T12:01:55+00:00"
    },
    {
      "question": "When can you join?",
      "answer": "I can join within two weeks.",
      "timestamp": "2026-02-13T12:02:30+00:00"
    }
  ],
  "llm_analyses": [
    {
      "sentiment": "positive",
      "follow_up_needed": false,
      "suggested_next_question": null,
      "notes": "Candidate expressed strong interest."
    }
  ]
}
```

---

## Error Handling

| Scenario | Behaviour |
|----------|-----------|
| No speech detected | Retries up to `MAX_RETRIES` (default 2), then skips with `[no response]` |
| Twilio API error | Logged with full error code; `make_call.py` exits with code 1 |
| OpenAI API failure | Gracefully falls back to default analysis; call continues |
| Missing session | Returns apology TwiML and hangs up |
| Call timeout / busy / no-answer | Logged via `/call-status` webhook; session persisted |

---

## Configuration Reference

All tunables are in `config.py` and loaded from `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `TWILIO_ACCOUNT_SID` | — | Twilio Account SID |
| `TWILIO_AUTH_TOKEN` | — | Twilio Auth Token |
| `TWILIO_PHONE_NUMBER` | — | Your Twilio phone number |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `BASE_URL` | `http://localhost:5000` | Public URL for Twilio webhooks |
| `FLASK_PORT` | `5000` | Flask listen port |
| `LLM_ENABLED` | `true` | Enable/disable OpenAI analysis |
| `LLM_MODEL` | `gpt-4o-mini` | OpenAI model to use |
| `MAX_RETRIES` | `2` | Retry count for silence |
| `SPEECH_LANGUAGE` | `en-US` | Twilio speech recognition language |
| `LOG_LEVEL` | `INFO` | Python logging level |

---

## Security Notes

- **Never commit `.env`** — it is in `.gitignore`.
- All credentials are loaded from environment variables, not hard-coded.
- In production, use a proper WSGI server (Gunicorn) instead of Flask's dev server.
- Consider adding Twilio request validation (`twilio.request_validator`) to verify webhook authenticity.

---

## Production Deployment

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

Set `BASE_URL` to your production domain and configure Twilio webhooks to point there.
