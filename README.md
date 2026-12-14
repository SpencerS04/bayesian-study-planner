# bayesian-study-planner

COSC 329 final project (1-person option) by Spencer Stephen.

- **Repo:** https://github.com/SpencerS04/bayesian-study-planner
- **Final report:** [docs/report.md](docs/report.md)

## Project Description

Use a calendar API to build a personalized, Bayesian study planning system. The system should take as input upcoming exam dates and dynamically schedule study sessions based on the user's mastery of course concepts. These scheduling needs should be modeled using a Bayesian network that considers variables like concept difficulty, current stress level, and days remaining until the exam. The system's decision-making process must use a utility function that balances exam success against student stress. The system will choose between three or more specific actions (e.g., (i) schedule an intense, mandatory 5-hour study block today, (ii) schedule a light 1-hour review session, or (iii) clear the calendar for a rest day). To demonstrate your system works as intended, you'll need to simulate different types of student scenarios (e.g., a struggling student vs. an advanced student) and show that the system adapts its scheduling behavior accordingly.

1-person option: Create a simple Bayes net with variables that model difficulty of 3+ concepts and develops a study plan that maximizes exam success and minimizes last minute cramming stress (use additional variables in your model as needed, but keep your network to ~10 variables or less). Handcraft the model variables and CPTs clearly with an explanation of the parameters, identify the inference task and which variable(s) you query (be sure to document this), define 3+ specific actions for the system, define a utility function that expresses exam success and stress while depending on the query variables, use a built-in inference algorithm to make your query, compute the expected utility of each system action, take the best action, incorporate this into the calendar API and demonstrate this with different concept difficulties that will result in the system taking different actions.

## Project Status

All the features from the original plan are done and working. 110 tests pass.

| Feature (from the plan) | Status | Where the code is | Where it's shown working |
|---|---|---|---|
| Bayes net with ~10 variables, 3 concept difficulties | Done | `src/model.py` | `tests/test_model.py`, [network diagram](docs/network_diagram.png) |
| Handcrafted CPTs with explanations | Done | `src/model.py` | [docs/cpt_explanations.md](docs/cpt_explanations.md) |
| Inference task (query ExamSuccess and Stress) with Variable Elimination | Done | `src/inference.py` | `tests/test_inference.py`, [docs/inference_task.md](docs/inference_task.md) |
| 3 actions (intense / light / rest) | Done | `src/decision.py` | `tests/test_decision.py` |
| Utility function + expected utility, pick best action | Done | `src/decision.py` | `tests/test_decision.py`, [docs/decision.md](docs/decision.md) |
| Google Calendar integration | Done | `src/calendar_api.py`, `src/config.py` | `tests/test_calendar_api.py`, `scripts/calendar_smoke_test.py`, presentation video |
| Full pipeline (evidence -> inference -> decision -> calendar) | Done | `src/main.py` | `tests/test_main.py`, presentation video |
| Simulated students (struggling, average, advanced) | Done | `src/scenarios.py`, `src/results.py` | `tests/test_scenarios.py`, charts in `results/` |
| Demo notebook | Done | `notebooks/demo.ipynb` | run it in Jupyter |
| Sensitivity analysis (for the report discussion) | Done | `scripts/sensitivity.py` | `tests/test_sensitivity.py`, report section 8 |

### Known bugs / limitations

There are no known bugs right now. Some limitations:

- The CPTs and the utility values are made up by me (handcrafted), not learned from real student data. So the decisions are only as good as those numbers.
- Some decisions are really close (e.g. intense vs light is only 0.1 EU apart for a struggling student with low stress and 4-7 days left). The sensitivity analysis shows small changes to the CPTs can flip these.
- The planner only decides one day at a time. It doesn't plan the whole week at once.
- In the two week countdown simulation, the way stress changes from day to day is a fixed rule I wrote, it doesn't come from the network.
- The calendar part needs your own Google Cloud credentials (`credentials.json`) so it can't run without doing the setup in [docs/setup.md](docs/setup.md). Everything else (tests, `--dry-run`, results, notebook) works without it.
- pgmpy prints a `FutureWarning` about its own code when imported. It's not from this project and doesn't affect anything.

## Folder Structure

```
bayesian-study-planner/
├── src/
│   ├── model.py          # Bayes net structure + all the handcrafted CPTs
│   ├── inference.py      # Variable Elimination query for P(ExamSuccess, Stress | evidence, action)
│   ├── decision.py       # the 3 actions, utility function, expected utility, picks the best action
│   ├── calendar_api.py   # Google Calendar: add study blocks, clear planner events for rest days
│   ├── config.py         # loads the calendar ID from .env
│   ├── scenarios.py      # struggling/average/advanced students + the 2 week countdown simulation
│   ├── results.py        # makes the tables and charts in results/
│   ├── diagram.py        # draws docs/network_diagram.png from the model
│   └── main.py           # runs the full pipeline from the command line
├── scripts/
│   ├── calendar_smoke_test.py  # checks the Google Calendar connection works
│   └── sensitivity.py          # stress weight + CPT noise sensitivity analysis (for the report)
├── tests/                # pytest tests, one file per module (see Testing below)
├── notebooks/demo.ipynb  # walks through the whole pipeline, used for the presentation
├── results/              # CSV tables and PNG charts made by src/results.py and scripts/sensitivity.py
├── docs/                 # report, setup guide, model design, CPTs, inference task, decision layer, scenarios
├── requirements.txt
└── README.md
```

How the files line up with the plan:

- **Model design / Bayes net / CPTs** -> `src/model.py`, `src/diagram.py`, `docs/model_design.md`, `docs/cpt_explanations.md`
- **Inference task** -> `src/inference.py`, `docs/inference_task.md`
- **Calendar functions** -> `src/calendar_api.py`, `src/config.py`, `scripts/calendar_smoke_test.py`, `docs/setup.md`
- **Decision layer** -> `src/decision.py`, `docs/decision.md`
- **Full pipeline** -> `src/main.py`
- **Scenario simulation** -> `src/scenarios.py`, `src/results.py`, `results/`, `docs/scenarios.md`
- **Presentation** -> `notebooks/demo.ipynb`
- **Final report** -> `docs/report.md`, `scripts/sensitivity.py`

## Getting Started

You need Python 3.12 or newer.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Make sure the venv is activated before running anything, otherwise you'll get errors like `No module named 'dotenv'`.

You only need the next part if you want the planner to actually write to a Google Calendar. See [docs/setup.md](docs/setup.md) for the Google Calendar API setup, then copy `.env.example` to `.env`, put your calendar ID in it, and check the connection with:

```bash
python -m scripts.calendar_smoke_test
```

## Running the Planner

Run the full pipeline (evidence, then inference, then decision, then calendar update) by describing the student and the exam:

```bash
python -m src.main --exam-date 2026-12-10 --probability hard --bayes-nets hard --decision-theory hard --stress low
```

Add `--dry-run` to see the decision without touching the calendar (this works without any Google setup). If you leave out a difficulty or stress flag the model just uses its prior for it. `--date` plans a day other than today, and `--stress-weight` changes how much stress counts against passing. Run `python -m src.main --help` for every option.

To use one of the simulated students instead:

```bash
python -m src.main --days 2 --student struggling --stress high --dry-run
```

Example output:

```
action       EU  P(pass)  P(high stress)
intense    32.9     0.57            0.70 *
light      26.6     0.43            0.40
rest       21.6     0.34            0.25

Decision: Schedule a mandatory 5-hour intense study block today.
```

To reproduce the calendar demo from the presentation (each run replaces that day's plan):

```bash
python -m src.main --days 2 --student struggling --stress high
python -m src.main --days 2 --student average --stress high
python -m src.main --days 2 --student advanced --stress high
```

The calendar should show an intense block, then a light review, then a rest day.

## Reproducing the Results

Regenerate the scenario tables and charts in `results/`:

```bash
python -m src.results
```

Run the sensitivity analysis used in the report discussion (takes a few seconds, the random noise uses a fixed seed so you get the same numbers):

```bash
python -m scripts.sensitivity
```

The demo notebook goes through the network, a query, the expected utility table, and the scenario charts:

```bash
jupyter notebook notebooks/demo.ipynb
```

## Testing

Run all the tests with:

```bash
pytest
```

**Testing criteria:** there's no trained model in this project (all the CPTs are handcrafted), so there's no accuracy number. A feature counts as working if all of its unit tests pass. Right now all **110 tests pass**. The tests check:

- the network is valid and every CPT row sums to 1
- the CPTs make sense (more hard concepts -> lower mastery, more studying -> more preparedness and more stress)
- Variable Elimination gives the same answer as brute force summing over the full joint distribution
- the utility function and expected utility are computed right and the planner picks the highest EU action
- the three students get three different actions in the same situation
- the calendar code makes the right events and never deletes events the planner didn't create
- the command line pipeline works end to end
- the sensitivity analysis keeps the CPTs valid and the results go the direction you'd expect

| Test file | What it tests |
|---|---|
| `tests/test_model.py` | network structure, CPTs are valid, CPTs go the right direction |
| `tests/test_inference.py` | VE matches enumeration, joint sums to 1, bad evidence is rejected |
| `tests/test_decision.py` | utility table, expected utility, best action, tie breaking, different students get different actions |
| `tests/test_calendar_api.py` | events have the right times, rest days, only planner events get cleared, errors for missing setup |
| `tests/test_main.py` | command line args, dry run, scheduling and re-scheduling a day |
| `tests/test_scenarios.py` | the simulated students, decision grid and two week countdown |
| `tests/test_diagram.py` | the network diagram gets drawn |
| `tests/test_sensitivity.py` | noisy CPTs are still valid, stress weight sweep goes intense -> light -> rest |

**Test data:** there's no outside dataset. The test inputs are the simulated students in `src/scenarios.py` and the evidence written in each test file. The calendar tests use a fake Google Calendar (`tests/fakes.py`) so they don't need internet or credentials. The real calendar was tested by hand with `scripts/calendar_smoke_test.py` and in the presentation video. All the generated results are in `results/`.

## Documentation

- [Final report](docs/report.md): the full write up, results and discussion
- [Setup guide](docs/setup.md): Google Calendar API setup
- [Model design](docs/model_design.md): variables, network structure ([diagram](docs/network_diagram.png))
- [CPT explanations](docs/cpt_explanations.md): every handcrafted number and why I picked it
- [Inference task](docs/inference_task.md): query variables, algorithm, example results
- [Decision layer](docs/decision.md): actions, utility function, expected utility
- [Scenario simulation](docs/scenarios.md): simulated students, charts, and the calendar demo

## Weekly Timeline

| Week | Milestone | Plan | Status |
|---|---|---|---|
| Week 8 (Oct 26–30) | Setup | Install pgmpy, the Google API libraries, pandas, and matplotlib. Set up a Google Cloud project with the Calendar API enabled, and confirm I can create a test event. | Done |
| Week 8 | Model design | Choose the network variables (~10 max), including 3+ concept difficulties, stress level, days remaining, and exam success. Sketch the network structure. | Done |
| Week 9 (Nov 2–6) | Build the Bayesian network | Implement the network in pgmpy, handcraft all CPTs, and write an explanation of each parameter. | Done |
| Week 9 | Inference task | Define and document the inference task and the query variables (e.g. ExamSuccess, Stress). Test queries using Variable Elimination. | Done |
| Week 10 (Nov 9–13) | Midterm break | Light workload. Write and test the calendar functions (create study blocks, clear tagged events for rest days) on a separate test calendar. This week also serves as a buffer to catch up on anything behind schedule. | Done |
| Week 11 (Nov 16–20) | Decision layer | Define 3+ actions (5-hour intense block, 1-hour light review, rest day) and a utility function that balances exam success against stress. Compute the expected utility of each action and select the best one. | Done |
| Week 11 | Full pipeline | Connect the decision output to Google Calendar so the full flow works: evidence, then inference, then decision, then calendar update. | Done |
| Week 12 (Nov 23–27) | Scenario simulation | Simulate struggling, average, and advanced students to show the system picks different actions. Produce tables and charts of results, and begin drafting the report. | Done |
| Week 13 (Nov 30–Dec 4) | Presentation video | Create slides and record a demo showing calendar events changing across scenarios. Submit the presentation video. | Done |
| Week 14 (Dec 7–11) | Final deliverables | Finalize the code, the report (network diagram, CPT explanations, query documentation, utility function, results), and the documentation. Submit all project deliverables. | Done |
