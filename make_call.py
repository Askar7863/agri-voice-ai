"""
make_call.py — Initiate an outbound call via the Twilio REST API.

Usage:
    python make_call.py +1234567890

The script tells Twilio to call the given number.  When the callee picks up,
Twilio will POST to {BASE_URL}/voice — which is handled by app.py.
"""

import argparse
import logging
import sys

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException

from config import (
    BASE_URL,
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
)
logger = logging.getLogger(__name__)


def make_call(to_number: str) -> str:
    """
    Place an outbound call.

    Parameters
    ----------
    to_number : str
        E.164 formatted phone number to call (e.g. "+14155551234").

    Returns
    -------
    str
        The Twilio CallSid of the initiated call.

    Raises
    ------
    TwilioRestException
        If the Twilio API rejects the request.
    """
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

    voice_url = f"{BASE_URL}/voice"
    status_url = f"{BASE_URL}/call-status"

    logger.info("Initiating call  to=%s  from=%s", to_number, TWILIO_PHONE_NUMBER)
    logger.info("Voice webhook URL : %s", voice_url)
    logger.info("Status callback   : %s", status_url)

    try:
        call = client.calls.create(
            to=to_number,
            from_=TWILIO_PHONE_NUMBER,
            url=voice_url,
            method="POST",
            status_callback=status_url,
            status_callback_method="POST",
            status_callback_event=[
                "initiated",
                "ringing",
                "answered",
                "completed",
            ],
            timeout=30,  # Ring for 30 seconds before giving up
        )
    except TwilioRestException as exc:
        logger.error("Twilio API error: %s", exc)
        raise

    logger.info("Call created successfully  CallSid=%s  status=%s", call.sid, call.status)
    return call.sid


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Place an outbound AI-powered call via Twilio.",
    )
    parser.add_argument(
        "to_number",
        help='Target phone number in E.164 format, e.g. "+14155551234"',
    )
    args = parser.parse_args()

    to_number = args.to_number.strip()
    if not to_number.startswith("+"):
        logger.error("Phone number must be in E.164 format (start with +)")
        sys.exit(1)

    try:
        call_sid = make_call(to_number)
        print(f"\n✓ Call initiated!  CallSid = {call_sid}")
        print("  Waiting for callee to answer …")
        print("  Twilio will POST to your webhook when the call connects.\n")
    except TwilioRestException:
        sys.exit(1)


if __name__ == "__main__":
    main()
