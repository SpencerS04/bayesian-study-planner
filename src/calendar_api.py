"""Google Calendar functions: turn a study action into calendar events.

Every event the planner creates is tagged with a private extended property, so
it can find and remove its own events without touching anything else on the
calendar.
"""

from datetime import datetime, time, timedelta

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
