"""Project settings, read from a local .env file (see .env.example)."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.json"

load_dotenv(PROJECT_ROOT / ".env")


def get_calendar_id():
    """Return the ID of the calendar the planner writes to.

    This should be a separate test calendar, never your primary one, because
    the planner deletes its own events from it when it reschedules.
    """
    calendar_id = os.getenv("STUDY_CALENDAR_ID", "").strip()
    if not calendar_id or calendar_id.startswith("your_calendar_id"):
        raise RuntimeError(
            "STUDY_CALENDAR_ID is not set. Copy .env.example to .env and add your test calendar's ID."
        )
    return calendar_id
