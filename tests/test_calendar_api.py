"""Tests for src/calendar_api.py using an in-memory fake of the Calendar API."""
from datetime import date, datetime, timedelta

import pytest

from src import calendar_api, config
from src.calendar_api import (
    PLANNER_TAG,
    build_event,
    clear_planner_events,
    day_bounds,
    list_planner_events,
    schedule_action,
)

DAY = date(2026, 12, 3)
CAL = "test-calendar"


class _Request:
    def __init__(self, result=None, action=None):
        self._result, self._action = result, action

    def execute(self):
        if self._action:
            self._action()
        return self._result


class FakeEvents:
    """Mimics service.events() closely enough for the planner's calls.

    list() returns one event per page to exercise pagination, and honours the
    privateExtendedProperty filter and the time window like the real API.
    """

    def __init__(self, events):
        self.store = {e["id"]: e for e in events}
        self._next_id = 0

    @staticmethod
    def _event_day(event):
        start = event["start"]
        return date.fromisoformat(start["date"]) if "date" in start else datetime.fromisoformat(start["dateTime"]).date()

    def list(self, calendarId, timeMin, timeMax, privateExtendedProperty=None, pageToken=None, **_):
        key, value = privateExtendedProperty.split("=")
        day = datetime.fromisoformat(timeMin).date()
        matches = [
            e for e in self.store.values()
            if e.get("extendedProperties", {}).get("private", {}).get(key) == value and self._event_day(e) == day
        ]
        index = int(pageToken or 0)
        page = {"items": matches[index:index + 1]}
        if index + 1 < len(matches):
            page["nextPageToken"] = str(index + 1)
        return _Request(page)

    def delete(self, calendarId, eventId):
        return _Request(action=lambda: self.store.pop(eventId))

    def insert(self, calendarId, body):
        self._next_id += 1
        event = {**body, "id": f"new{self._next_id}"}
        return _Request(event, action=lambda: self.store.__setitem__(event["id"], event))


class FakeService:
    def __init__(self, events=()):
        self._events = FakeEvents(list(events))

    def events(self):
        return self._events

    @property
    def store(self):
        return self._events.store


def planner_event(event_id, day=DAY, action="light"):
    return {"id": event_id, **build_event(action, day)}


def personal_event(event_id, day=DAY):
    return {"id": event_id, "summary": "Dentist", "start": {"date": day.isoformat()}, "end": {"date": day.isoformat()}}


# --- build_event -------------------------------------------------------------

@pytest.mark.parametrize("action, hours", [("intense", 5), ("light", 1)])
def test_study_actions_are_timed_events_of_the_right_length(action, hours):
    event = build_event(action, DAY)
    start = datetime.fromisoformat(event["start"]["dateTime"])
    end = datetime.fromisoformat(event["end"]["dateTime"])
    assert start.date() == DAY
    assert start.tzinfo is not None
    assert end - start == timedelta(hours=hours)


def test_rest_day_is_an_all_day_marker():
    event = build_event("rest", DAY)
    assert event["start"] == {"date": "2026-12-03"}
    assert event["end"] == {"date": "2026-12-04"}


@pytest.mark.parametrize("action", ["intense", "light", "rest"])
def test_every_event_is_tagged_as_a_planner_event(action):
    private = build_event(action, DAY)["extendedProperties"]["private"]
    assert private == {PLANNER_TAG: "true", "action": action}


def test_note_is_added_to_the_description():
    assert "EU = 71.2" in build_event("light", DAY, note="EU = 71.2")["description"]


def test_unknown_action_is_rejected():
    with pytest.raises(ValueError):
        build_event("nap", DAY)


def test_day_bounds_cover_exactly_one_local_day():
    start, end = (datetime.fromisoformat(t) for t in day_bounds(DAY))
    assert start.date() == DAY and start.hour == 0
    assert end.date() == DAY + timedelta(days=1) and end.hour == 0


# --- API calls ---------------------------------------------------------------

def test_list_returns_only_planner_events_across_pages():
    service = FakeService([planner_event("a"), planner_event("b"), personal_event("p"),
                           planner_event("other-day", day=DAY + timedelta(days=1))])
    assert {e["id"] for e in list_planner_events(service, CAL, DAY)} == {"a", "b"}


def test_clear_never_touches_personal_events():
    service = FakeService([planner_event("a"), planner_event("b"), personal_event("p")])
    assert clear_planner_events(service, CAL, DAY) == 2
    assert set(service.store) == {"p"}


def test_schedule_replaces_the_previous_plan_for_that_day():
    service = FakeService([planner_event("old", action="intense"), personal_event("p")])
    created = schedule_action(service, CAL, "light", DAY)
    assert set(service.store) == {"p", created["id"]}
    assert service.store[created["id"]]["summary"] == "Light review (1h)"


def test_schedule_with_bad_action_deletes_nothing():
    service = FakeService([planner_event("old")])
    with pytest.raises(ValueError):
        schedule_action(service, CAL, "nap", DAY)
    assert set(service.store) == {"old"}


# --- config ------------------------------------------------------------------

def test_calendar_id_is_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("STUDY_CALENDAR_ID", "abc@group.calendar.google.com")
    assert config.get_calendar_id() == "abc@group.calendar.google.com"


@pytest.mark.parametrize("value", ["", "your_calendar_id@group.calendar.google.com"])
def test_missing_calendar_id_gives_a_helpful_error(monkeypatch, value):
    monkeypatch.setenv("STUDY_CALENDAR_ID", value)
    with pytest.raises(RuntimeError, match=".env"):
        config.get_calendar_id()


def test_missing_credentials_file_gives_a_helpful_error(monkeypatch, tmp_path):
    monkeypatch.setattr(calendar_api, "TOKEN_PATH", tmp_path / "token.json")
    monkeypatch.setattr(calendar_api, "CREDENTIALS_PATH", tmp_path / "credentials.json")
    with pytest.raises(FileNotFoundError, match="docs/setup.md"):
        calendar_api.get_service()
