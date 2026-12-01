"""Google Calendar functions: turn a study action into calendar events.

Every event the planner creates is tagged with a private extended property, so
it can find and remove its own events without touching anything else on the
calendar.
"""

from datetime import datetime, time, timedelta

from src.config import CREDENTIALS_PATH, TOKEN_PATH

# Only lets the app manage events, not calendar settings or sharing.
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]

PLANNER_TAG = "studyPlanner"

# What each StudyAction looks like on the calendar.
ACTION_EVENTS = {
    "intense": {
        "summary": "Intense study block (5h)",
        "start": time(9, 0),
        "hours": 5,
        "description": "Mandatory 5-hour study block scheduled by the Bayesian study planner.",
    },
    "light": {
        "summary": "Light review (1h)",
        "start": time(19, 0),
        "hours": 1,
        "description": "1-hour light review session scheduled by the Bayesian study planner.",
    },
    "rest": {
        "summary": "Rest day",
        "start": None,  # all-day marker, no study blocks
        "hours": 0,
        "description": "Rest day: the Bayesian study planner cleared today's study sessions.",
    },
}


def _local(day, at):
    """Timezone-aware datetime for `at` on `day` in the computer's local timezone."""
    return datetime.combine(day, at).astimezone()


def build_event(action, day, note=None):
    """Return the Google Calendar event body for `action` on `day`.

    Study actions become timed events. A rest day becomes an all-day marker so
    it is visible on the calendar during the demo.
    """
    if action not in ACTION_EVENTS:
        raise ValueError(f"Unknown action {action!r}; expected one of {list(ACTION_EVENTS)}.")
    spec = ACTION_EVENTS[action]
    description = spec["description"] + (f"\n\n{note}" if note else "")

    if spec["start"] is None:
        start = {"date": day.isoformat()}
        end = {"date": (day + timedelta(days=1)).isoformat()}
    else:
        begin = _local(day, spec["start"])
        start = {"dateTime": begin.isoformat()}
        end = {"dateTime": (begin + timedelta(hours=spec["hours"])).isoformat()}

    return {
        "summary": spec["summary"],
        "description": description,
        "start": start,
        "end": end,
        "extendedProperties": {"private": {PLANNER_TAG: "true", "action": action}},
    }


def day_bounds(day):
    """RFC 3339 start and end of `day` in local time, for event list queries."""
    # Build the end separately (not start + 1 day) so DST changes are handled.
    return _local(day, time.min).isoformat(), _local(day + timedelta(days=1), time.min).isoformat()


# ---------------------------------------------------------------------------
# Google Calendar API calls
# ---------------------------------------------------------------------------


def get_service():
    """Return an authorized Calendar API client.

    The first run opens a browser to sign in and saves token.json, so later
    runs reuse (and refresh) that token without asking again.
    """
    # Imported here so the rest of the module (and its tests) works without
    # Google credentials set up.
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                raise FileNotFoundError(
                    f"No OAuth client file at {CREDENTIALS_PATH}. See docs/setup.md."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json())
    return build("calendar", "v3", credentials=creds)


def list_planner_events(service, calendar_id, day):
    """Events on `day` that were created by the planner (and only those)."""
    time_min, time_max = day_bounds(day)
    events, page_token = [], None
    while True:
        response = service.events().list(
            calendarId=calendar_id,
            timeMin=time_min,
            timeMax=time_max,
            privateExtendedProperty=f"{PLANNER_TAG}=true",
            singleEvents=True,
            orderBy="startTime",
            pageToken=page_token,
        ).execute()
        events.extend(response.get("items", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            return events


def clear_planner_events(service, calendar_id, day):
    """Delete the planner's events on `day`. Returns how many were deleted."""
    events = list_planner_events(service, calendar_id, day)
    for event in events:
        service.events().delete(calendarId=calendar_id, eventId=event["id"]).execute()
    return len(events)


def schedule_action(service, calendar_id, action, day, note=None):
    """Put `action` on the calendar for `day`, replacing any earlier plan.

    Earlier planner events on that day are removed first, so re-running the
    planner updates the day instead of stacking duplicate sessions. Returns
    the created event.
    """
    event = build_event(action, day, note)  # validates the action before deleting anything
    clear_planner_events(service, calendar_id, day)
    return service.events().insert(calendarId=calendar_id, body=event).execute()
