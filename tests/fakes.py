"""In-memory fake of the Google Calendar API, shared by the tests."""
from datetime import date, datetime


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
