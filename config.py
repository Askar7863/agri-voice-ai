"""
config.py — Central configuration for the Twilio AI Calling System.

Holds environment-variable loading, question definitions, Twilio settings,
and tunable parameters used across the application.
"""

import os
from dotenv import load_dotenv

# ── Load .env ────────────────────────────────────────────────────────────────
load_dotenv()

# ── Twilio credentials (never hard-code; always read from env) ───────────────
TWILIO_ACCOUNT_SID: str = os.environ["TWILIO_ACCOUNT_SID"]
TWILIO_AUTH_TOKEN: str = os.environ["TWILIO_AUTH_TOKEN"]
TWILIO_PHONE_NUMBER: str = os.environ["TWILIO_PHONE_NUMBER"]  # Your Twilio number

# ── OpenAI credentials ──────────────────────────────────────────────────────
OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")

# ── Base URL that Twilio will POST webhooks to (ngrok in dev) ────────────────
BASE_URL: str = os.environ.get("BASE_URL", "http://localhost:5000")

# ── Flask ────────────────────────────────────────────────────────────────────
FLASK_PORT: int = int(os.environ.get("FLASK_PORT", 5000))
FLASK_DEBUG: bool = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

# ── Questions the AI caller will ask ─────────────────────────────────────────
# Each question is a dict with "prompt" (what is spoken) and "options" (digit→label).
# The farmer presses 1, 2, 3… on the phone keypad to answer.
QUESTIONS: list[dict] = [
    {
        "prompt": (
            "What is the main crop you are currently growing? "
            "Press 1 for Rice. "
            "Press 2 for Wheat. "
            "Press 3 for Sugarcane. "
            "Press 4 for Cotton. "
            "Press 5 for Vegetables."
        ),
        "options": {
            "1": "Rice",
            "2": "Wheat",
            "3": "Sugarcane",
            "4": "Cotton",
            "5": "Vegetables",
        },
    },
    {
        "prompt": (
            "How many acres of land do you farm? "
            "Press 1 for Less than 2 acres. "
            "Press 2 for 2 to 5 acres. "
            "Press 3 for 5 to 10 acres. "
            "Press 4 for More than 10 acres."
        ),
        "options": {
            "1": "Less than 2 acres",
            "2": "2 to 5 acres",
            "3": "5 to 10 acres",
            "4": "More than 10 acres",
        },
    },
    {
        "prompt": (
            "What is your biggest farming challenge right now? "
            "Press 1 for Water shortage. "
            "Press 2 for Pest or disease problems. "
            "Press 3 for High cost of fertilizers. "
            "Press 4 for Low market price for crops. "
            "Press 5 for Labor shortage."
        ),
        "options": {
            "1": "Water shortage",
            "2": "Pest or disease problems",
            "3": "High cost of fertilizers",
            "4": "Low market price for crops",
            "5": "Labor shortage",
        },
    },
    {
        "prompt": (
            "Are you using any modern farming technology? "
            "Press 1 for Yes, drip irrigation. "
            "Press 2 for Yes, soil testing. "
            "Press 3 for Yes, drone or GPS. "
            "Press 4 for No, I use traditional methods."
        ),
        "options": {
            "1": "Yes, drip irrigation",
            "2": "Yes, soil testing",
            "3": "Yes, drone or GPS",
            "4": "No, traditional methods",
        },
    },
    {
        "prompt": (
            "Would you like to receive government scheme information by phone? "
            "Press 1 for Yes. "
            "Press 2 for No."
        ),
        "options": {
            "1": "Yes",
            "2": "No",
        },
    },
]

# ── Introduction spoken when the callee picks up ─────────────────────────────
INTRO_MESSAGE: str = (
    "Namaste! This is an automated agriculture survey call. "
    "I will ask you a few short questions. "
    "Please press the number on your phone keypad to answer each question."
)

# ── Closing spoken after all questions ───────────────────────────────────────
CLOSING_MESSAGE: str = (
    "Thank you for your valuable time, farmer friend. "
    "We have recorded all your responses. "
    "Our agriculture team will reach out to you soon. Goodbye!"
)

# ── Speech-recognition / Gather settings ─────────────────────────────────────
SPEECH_TIMEOUT: str = "auto"          # Twilio auto-detects end of speech
SPEECH_LANGUAGE: str = "en-US"        # BCP-47 language code
MAX_SPEECH_TIME: int = 15             # Max seconds to wait for input
INPUT_TYPE: str = "dtmf"              # "speech", "dtmf", or "speech dtmf"
MAX_RETRIES: int = 2                  # Retry count when no input detected
DTMF_NUM_DIGITS: int = 1              # Number of digits to collect per question

# ── LLM settings ─────────────────────────────────────────────────────────────
LLM_MODEL: str = os.environ.get("LLM_MODEL", "gpt-4o-mini")
LLM_ENABLED: bool = os.environ.get("LLM_ENABLED", "true").lower() == "true"

# ── Logging ──────────────────────────────────────────────────────────────────
LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
LOG_FILE: str = os.path.join(os.path.dirname(__file__), "logs", "app.log")

# ── Call-data persistence directory ──────────────────────────────────────────
CALL_DATA_DIR: str = os.path.join(os.path.dirname(__file__), "call_data")

# ── Data directories for farmer management system ────────────────────────────
DATA_DIR: str = os.path.join(os.path.dirname(__file__), "data")
FARMERS_DIR: str = os.path.join(DATA_DIR, "farmers")
CHECKLISTS_DIR: str = os.path.join(DATA_DIR, "checklists")
CALL_HISTORY_DIR: str = os.path.join(DATA_DIR, "call_history")

# ── Dynamic questions per call ───────────────────────────────────────────────
MAX_QUESTIONS_PER_CALL: int = int(os.environ.get("MAX_QUESTIONS_PER_CALL", 5))
