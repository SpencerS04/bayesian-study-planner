# Setup

## Python environment

The project targets Python 3.12 (pgmpy and the Google client libraries support it well).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the tests from the project root:

```bash
pytest
```

## Google Calendar API (manual steps)

These steps happen in the Google Cloud console and can't be scripted from this repo.

1. Create a Google Cloud project (e.g. `bayesian-study-planner`).
2. Enable the **Google Calendar API** for that project.
3. Configure the OAuth consent screen as an *External* app in testing mode, and add
   your own Google account as a test user.
4. Create an **OAuth client ID** of type *Desktop app* and download the JSON file.
5. Save it in the project root as `credentials.json`. It is listed in `.gitignore`,
   so it will not be committed. The first run of the calendar code opens a browser
   to authorize and writes `token.json` (also ignored).
6. In Google Calendar, create a separate calendar (e.g. "Study Planner Test") so the
   planner never touches your real events. Its calendar ID is under
   *Settings → Settings for my calendars → Integrate calendar*.

## Connecting the planner to your calendar

1. Copy the template and add your test calendar's ID:

   ```bash
   cp .env.example .env
   ```

   ```
   STUDY_CALENDAR_ID=abc123...@group.calendar.google.com
   ```

   `.env` is in `.gitignore`, so the ID stays out of the repo.

2. Schedule a test event (a light review tomorrow evening):

   ```bash
   python -m scripts.calendar_smoke_test
   ```

   The first run opens a browser to sign in. Google may warn that the app is
   unverified, which is expected for a testing-mode app: continue with your test
   user account. The script prints a link to the new event.

3. Try the other actions, or remove the test events:

   ```bash
   python -m scripts.calendar_smoke_test --action intense --date 2026-12-05
   python -m scripts.calendar_smoke_test --action rest
   python -m scripts.calendar_smoke_test --clear
   ```

Each planner event is tagged with a private `studyPlanner` property. Scheduling a
day first removes that day's earlier planner events, and `--clear` deletes only
tagged events, so other events on the calendar are never touched.

If you change the API scope in `src/calendar_api.py`, delete `token.json` so the
next run signs in again with the new permissions.
