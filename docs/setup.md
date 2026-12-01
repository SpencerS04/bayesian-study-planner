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
