# bayesian-study-planner

A Bayesian network study planner that picks one study action per day (an intense
5-hour block, a 1-hour light review, or a rest day) by expected utility, and writes
it to Google Calendar.

- **Repository:** https://github.com/SpencerS04/bayesian-study-planner
- **Final report:** [docs/report.pdf](docs/report.pdf)

## Project Description

Use a calendar API to build a personalized, Bayesian study planning system. The system should take as input upcoming exam dates and dynamically schedule study sessions based on the user's mastery of course concepts. These scheduling needs should be modeled using a Bayesian network that considers variables like concept difficulty, current stress level, and days remaining until the exam. The system's decision-making process must use a utility function that balances exam success against student stress. The system will choose between three or more specific actions (e.g., (i) schedule an intense, mandatory 5-hour study block today, (ii) schedule a light 1-hour review session, or (iii) clear the calendar for a rest day). To demonstrate your system works as intended, you'll need to simulate different types of student scenarios (e.g., a struggling student vs. an advanced student) and show that the system adapts its scheduling behavior accordingly.

1-person option: Create a simple Bayes net with variables that model difficulty of 3+ concepts and develops a study plan that maximizes exam success and minimizes last minute cramming stress (use additional variables in your model as needed, but keep your network to ~10 variables or less). Handcraft the model variables and CPTs clearly with an explanation of the parameters, identify the inference task and which variable(s) you query (be sure to document this), define 3+ specific actions for the system, define a utility function that expresses exam success and stress while depending on the query variables, use a built-in inference algorithm to make your query, compute the expected utility of each system action, take the best action, incorporate this into the calendar API and demonstrate this with different concept difficulties that will result in the system taking different actions.

## Project Status

**Complete.** Every feature in the original plan is implemented, tested, and
demonstrated. All 107 tests pass.

| Feature (from the plan) | Status | Code | Demonstrated in |
|---|---|---|---|
| Bayes net with 3+ concept difficulties, ≤10 variables | Done | `src/model.py` | [model_design.md](docs/model_design.md), [diagram](docs/network_diagram.png) |
| Handcrafted CPTs with explanations | Done | `src/model.py` | [cpt_explanations.md](docs/cpt_explanations.md) |
| Inference task with documented query variables | Done | `src/inference.py` | [inference_task.md](docs/inference_task.md) |
| Built-in inference algorithm (Variable Elimination) | Done | `src/inference.py` | `tests/test_inference.py` (checked against brute-force enumeration) |
| 3 actions and a utility over the query variables | Done | `src/decision.py` | [decision.md](docs/decision.md) |
| Expected utility of each action, best action taken | Done | `src/decision.py` | `python -m src.main ... --dry-run` prints the EU table |
| Google Calendar integration | Done | `src/calendar_api.py`, `src/main.py` | `scripts/calendar_smoke_test.py`, [setup.md](docs/setup.md) |
| Different concept difficulties lead to different actions | Done | `src/scenarios.py`, `src/results.py` | [scenarios.md](docs/scenarios.md), `results/` |
| Network diagram | Done | `src/diagram.py` | `docs/network_diagram.png` |
| Demo notebook | Done | `notebooks/demo.ipynb` | Presentation |
| Sensitivity analysis (for the report discussion) | Done | `scripts/sensitivity_analysis.py` | Report, Section 9 |

### Known issues and limitations

There are no known bugs. These are limitations of the design:

- **The CPTs and utility are handcrafted**, not learned from data. Some decisions
  are close: for a struggling student with low stress and 4–7 days left, intense and
  light differ by 0.1 EU. The sensitivity analysis shows that ±0.05 noise on the
  CPTs changes an average of 3.5 of 18 decisions.
- **The three-way split depends on the stress weight.** The three students get three
  different actions only for 0.79 ≤ λ < 1.88. The default is λ = 1.
- **The planner is myopic.** It maximises expected utility one day at a time.
  In the two-week countdown, current stress follows a fixed rule rather than being
  inferred.
- **The calendar needs your own Google OAuth client** (`credentials.json`) and a
  calendar ID in `.env`. Everything else, including `--dry-run`, works without them.
- **pgmpy prints a `FutureWarning`** about `StructureScore` on import. It comes from
  pgmpy itself and does not affect results.

## Folder Structure

```
bayesian-study-planner/
├── src/
│   ├── model.py            # Bayes net: 10 variables, structure, handcrafted CPTs
│   ├── inference.py        # Variable Elimination query of P(ExamSuccess, Stress | evidence, action)
│   ├── decision.py         # 3 actions, utility function, expected utility, best action
│   ├── calendar_api.py     # Google Calendar: create study blocks, clear tagged events for rest days
│   ├── config.py           # calendar ID from .env, paths to credentials.json and token.json
│   ├── main.py             # full pipeline CLI: evidence → inference → decision → calendar
│   ├── scenarios.py        # struggling / average / advanced students, decision grid, countdown
│   ├── results.py          # writes the scenario tables and charts to results/
│   └── diagram.py          # draws docs/network_diagram.png from model.py
├── scripts/
│   ├── calendar_smoke_test.py   # manual check against a real Google Calendar
│   └── sensitivity_analysis.py  # λ and CPT-noise sensitivity (report discussion)
├── tests/                  # pytest suite, one file per module (see Testing)
│   ├── fakes.py            # in-memory fake of the Google Calendar API
│   └── conftest.py         # makes src/ importable
├── results/                # generated CSV tables and PNG charts
├── docs/                   # design docs, setup guide, network diagram, report
├── notebooks/demo.ipynb    # presentation walkthrough of the whole pipeline
├── requirements.txt
└── README.md
```

## Getting Started

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Python 3.12 is recommended. The tests and `--dry-run` need no Google credentials.
See [docs/setup.md](docs/setup.md) for the Google Calendar API setup, then put your
calendar ID in `.env` and check the connection with:

```bash
python -m scripts.calendar_smoke_test
```

## Running the Planner

Run the full pipeline (evidence, then inference, then decision, then calendar update)
by describing the student and the exam:

```bash
python -m src.main --exam-date 2026-12-10 --probability hard --bayes-nets hard --decision-theory hard --stress low
```

Add `--dry-run` to see the decision without touching the calendar. Leave out any
difficulty or stress flag that is unknown, and the model uses its prior instead.
`--date` plans a day other than today, and `--stress-weight` changes how much
stress counts against passing. Run `python -m src.main --help` for every option.

To use one of the simulated students instead of individual difficulty flags:

```bash
python -m src.main --days 2 --student struggling --stress high
```

For the presentation, [notebooks/demo.ipynb](notebooks/demo.ipynb) walks through the
network, a query, the expected utility table, and the scenario charts:

```bash
jupyter notebook notebooks/demo.ipynb
```

Regenerate the scenario tables and charts in `results/` with:

```bash
python -m src.results
```

Run the sensitivity analysis used in the report's discussion (about 15 seconds).
It writes `results/sensitivity_lambda.csv` and `results/sensitivity_cpt_noise.csv`:

```bash
python -m scripts.sensitivity_analysis
```

## Testing

```bash
pytest
```

All 107 tests pass. There is no trained model, so there is no accuracy to report.
The testing criteria are:

- **Inference is correct:** Variable Elimination matches a brute-force sum over the
  full joint distribution (`pytest.approx`, relative tolerance 1e-6).
- **The model is valid:** every CPT row sums to 1 and covers every parent
  combination, and pgmpy's `check_model()` passes.
- **The model's assumptions hold:** for example, more hard concepts means lower
  mastery, and intense > light > rest for preparedness, in every row.
- **Decisions behave as designed:** the chosen action has the highest EU, ties go
  to the less demanding action, and students who differ only in concept difficulty
  get different actions.
- **The calendar is safe:** only the planner's own tagged events are listed or
  deleted, re-running replaces the day's plan, and a bad action deletes nothing.

| Test file | Tests | Feature | What it checks |
|---|---|---|---|
| `tests/test_model.py` | 20 | Bayes net, CPTs | 10 variables; complete tables that sum to 1; mastery, preparedness, stress orderings |
| `tests/test_inference.py` | 26 | Inference | VE matches enumeration (3 evidence sets × 3 actions); joint sums to 1; marginals agree; invalid input rejected; days → state |
| `tests/test_decision.py` | 20 | Utility, expected utility | Utility table; EU is a weighted sum; best action has the highest EU; tie-breaking; higher λ → rest; difficulty alone changes the action |
| `tests/test_calendar_api.py` | 17 | Calendar API | Event times and lengths; all-day rest marker; tagging; personal events untouched; pagination; setup errors |
| `tests/test_main.py` | 12 | Full pipeline | CLI → evidence; dry run schedules nothing; best action and EU table written; re-run replaces the plan; `--student` |
| `tests/test_scenarios.py` | 7 | Student scenarios | Students differ only in difficulty; each gets a different action; full grid; countdown stress rule; cramming only at the end |
| `tests/test_diagram.py` | 3 | Network diagram | Every variable placed; roles match the inference task; PNG written |
| `tests/test_sensitivity.py` | 2 | Sensitivity analysis | Perturbed CPTs are valid; original CPTs restored afterwards |

**Test data:**
- The simulated students are defined in [`src/scenarios.py`](src/scenarios.py).
- The fake Google Calendar used by the calendar and pipeline tests is in
  [`tests/fakes.py`](tests/fakes.py).
- The generated result tables are in [`results/`](results).

The real Google Calendar integration was checked by hand with
`scripts/calendar_smoke_test.py` on a separate test calendar.

## Documentation

- [Final report](docs/report.pdf): design, testing, results, and discussion
- [Model design](docs/model_design.md): variables, network structure ([diagram](docs/network_diagram.png)), decision node
- [CPT explanations](docs/cpt_explanations.md): every handcrafted parameter and its reasoning
- [Inference task](docs/inference_task.md): query variables, algorithm, example results
- [Decision layer](docs/decision.md): actions, utility function, expected utility, results by student type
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
