"""Check the Google Calendar connection by scheduling one planner event.

Run from the project root:

    python -m scripts.calendar_smoke_test                  # light review tomorrow
    python -m scripts.calendar_smoke_test --action intense --date 2026-12-05
    python -m scripts.calendar_smoke_test --clear          # remove tomorrow's planner events

Only events created by the planner are ever deleted.
"""

import argparse
from datetime import date, timedelta

from src.calendar_api import ACTION_EVENTS, clear_planner_events, get_service, schedule_action
from src.config import get_calendar_id


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--action", choices=list(ACTION_EVENTS), default="light")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today() + timedelta(days=1),
                        help="day to schedule, YYYY-MM-DD (default: tomorrow)")
    parser.add_argument("--clear", action="store_true", help="delete the planner's events on that day instead")
    args = parser.parse_args()

    calendar_id = get_calendar_id()
    service = get_service()

    if args.clear:
        removed = clear_planner_events(service, calendar_id, args.date)
        print(f"Removed {removed} planner event(s) on {args.date}.")
        return

    event = schedule_action(service, calendar_id, args.action, args.date, note="Created by calendar_smoke_test.")
    print(f"Scheduled '{event['summary']}' on {args.date}.")
    print(f"Open it here: {event.get('htmlLink')}")


if __name__ == "__main__":
    main()
