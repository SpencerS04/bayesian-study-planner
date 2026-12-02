# bayesian-study-planner

## Project Description

Use a calendar API to build a personalized, Bayesian study planning system. The system should take as input upcoming exam dates and dynamically schedule study sessions based on the user's mastery of course concepts. These scheduling needs should be modeled using a Bayesian network that considers variables like concept difficulty, current stress level, and days remaining until the exam. The system's decision-making process must use a utility function that balances exam success against student stress. The system will choose between three or more specific actions (e.g., (i) schedule an intense, mandatory 5-hour study block today, (ii) schedule a light 1-hour review session, or (iii) clear the calendar for a rest day). To demonstrate your system works as intended, you'll need to simulate different types of student scenarios (e.g., a struggling student vs. an advanced student) and show that the system adapts its scheduling behavior accordingly.

1-person option: Create a simple Bayes net with variables that model difficulty of 3+ concepts and develops a study plan that maximizes exam success and minimizes last minute cramming stress (use additional variables in your model as needed, but keep your network to ~10 variables or less). Handcraft the model variables and CPTs clearly with an explanation of the parameters, identify the inference task and which variable(s) you query (be sure to document this), define 3+ specific actions for the system, define a utility function that expresses exam success and stress while depending on the query variables, use a built-in inference algorithm to make your query, compute the expected utility of each system action, take the best action, incorporate this into the calendar API and demonstrate this with different concept difficulties that will result in the system taking different actions.

## Folder Structure

bayesian-study-planner/
├── src/
│ ├── model.py # Bayes net structure + CPTs
│ ├── inference.py # Variable Elimination queries (ExamSuccess, Stress)
│ ├── decision.py # actions, utility function, expected utility
│ ├── calendar_api.py # Google Calendar insert/clear functions
│ ├── config.py # loads the calendar ID from .env
│ ├── scenarios.py # struggling/average/advanced student evidence
│ ├── results.py # generates the tables and charts in results/
│ ├── diagram.py # draws docs/network_diagram.png from the model
│ └── main.py # runs the full pipeline
├── notebooks/ # demo.ipynb walks through the pipeline for the presentation
├── results/ # charts and tables from scenarios
├── docs/ # setup guide, model design, CPT explanations, inference task
├── scripts/ # calendar smoke test
├── tests/
├── requirements.txt
└── README.md

## Getting Started

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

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

## Documentation

- [Model design](docs/model_design.md): variables, network structure ([diagram](docs/network_diagram.png)), decision node
- [CPT explanations](docs/cpt_explanations.md): every handcrafted parameter and its reasoning
- [Inference task](docs/inference_task.md): query variables, algorithm, example results
- [Decision layer](docs/decision.md): actions, utility function, expected utility, results by student type
- [Scenario simulation](docs/scenarios.md): simulated students, charts, and the calendar demo

## Weekly Timeline

Week 8 (Oct 26–30), Setup: Install pgmpy, the Google API libraries, pandas, and matplotlib. Set up a Google Cloud project with the Calendar API enabled, and confirm I can create a test event.
Week 8, Model design: Choose the network variables (~10 max), including 3+ concept difficulties, stress level, days remaining, and exam success. Sketch the network structure.
Week 9 (Nov 2–6), Build the Bayesian network: Implement the network in pgmpy, handcraft all CPTs, and write an explanation of each parameter.
Week 9, Inference task: Define and document the inference task and the query variables (e.g. ExamSuccess, Stress). Test queries using Variable Elimination.
Week 10 (Nov 9–13), Midterm break: Light workload. Write and test the calendar functions (create study blocks, clear tagged events for rest days) on a separate test calendar. This week also serves as a buffer to catch up on anything behind schedule.
Week 11 (Nov 16–20), Decision layer: Define 3+ actions (5-hour intense block, 1-hour light review, rest day) and a utility function that balances exam success against stress. Compute the expected utility of each action and select the best one.
Week 11, Full pipeline: Connect the decision output to Google Calendar so the full flow works: evidence, then inference, then decision, then calendar update.
Week 12 (Nov 23–27), Scenario simulation: Simulate struggling, average, and advanced students to show the system picks different actions. Produce tables and charts of results, and begin drafting the report.
Week 13 (Nov 30–Dec 4), Presentation video: Create slides and record a demo showing calendar events changing across scenarios. Submit the presentation video.
Week 14 (Dec 7–11), Final deliverables: Finalize the code, the report (network diagram, CPT explanations, query documentation, utility function, results), and the documentation. Submit all project deliverables.
