# Scenario Simulation

To show that the planner adapts, [`src/scenarios.py`](../src/scenarios.py) defines
three simulated students and records what the planner decides for each of them.
Regenerate every table and chart in [`results/`](../results) with:

```bash
python -m src.results
```

## The students

Each student is defined only by how hard they find the three concepts:

| Student | Probability | Bayes nets | Decision theory |
|---------|-------------|------------|-----------------|
| Struggling | hard | hard | hard |
| Average | easy | hard | easy |
| Advanced | easy | easy | easy |

The average student finds Bayes nets hard because it is the newest and most
technical topic. Current stress and days until the exam are part of the
situation, not the student, so the same student can be put into different
situations.

## 1. Head-to-head comparison

All three students are put in the same situation: high current stress and an
exam in 2 days. Only concept difficulty differs, and each student gets a
different action.

![Expected utility of each action per student](../results/student_comparison.png)

| Student | Chosen action | EU (intense / light / rest) |
|---------|---------------|-----------------------------|
| Struggling | intense | **32.9** / 26.6 / 21.6 |
| Average | light | 45.0 / **46.6** / 42.6 |
| Advanced | rest | 50.7 / 57.3 / **58.4** |

- **The struggling student** is unlikely to be prepared, so the large jump in
  pass probability from an intense block is worth the extra stress.
- **The average student** gains a little from an intense block, but not enough
  to pay for the stress. A light review is the best balance.
- **The advanced student** is already likely to pass. Studying adds almost
  nothing, so lowering stress with a rest day wins.

Table: [`results/student_comparison.csv`](../results/student_comparison.csv),
which also has P(pass) and P(high stress) for every action.

## 2. Decisions across situations

Each student in all six combinations of current stress (low, high) and days left
(2, 5 and 10 days, one for each `DaysRemaining` state):

![Chosen action by student and situation](../results/decision_grid.png)

- Intense blocks only appear for the struggling student with 1–3 days left.
- High current stress pushes decisions toward rest. With 8+ days left every
  stressed student rests, and the advanced student rests even 1–3 days out.
- With low stress and time to spare, everyone gets a light review.

Table: [`results/decision_grid.csv`](../results/decision_grid.csv).

## 3. Two-week countdown

This is the dynamic part of the planner. Each student is planned day by day from
14 days out until the day before the exam. The planner is re-run every day with
one day fewer, and the student's current stress follows from the day before:

| Yesterday's action | Today's current stress |
|--------------------|------------------------|
| intense | high (a 5-hour block is draining) |
| light | unchanged |
| rest | low |

Every student starts highly stressed.

![Two-week schedule for each student](../results/countdown.png)

- All three students start with a rest day, because they are stressed and have
  plenty of time. After that their stress is low, so they get steady light
  reviews.
- The struggling student switches to intense blocks for the last 3 days. This
  is the only point where extra stress is worth it for them.
- The average and advanced students never need an intense block, so they never
  cram.

Tables: `results/countdown_<student>.csv`.

## Demo on the calendar

The `--student` flag runs the full pipeline with a simulated student, so the
calendar demo can show the same comparison. Running a command again on the same
day replaces the previous plan, so these can be run one after another while the
calendar is on screen:

```bash
python -m src.main --days 2 --student struggling --stress high
python -m src.main --days 2 --student average --stress high
python -m src.main --days 2 --student advanced --stress high
```

The calendar shows an intense block, then a light review, then a rest day.

## Limitations

- **The CPTs and the utility are handcrafted.** The decisions follow from those
  assumptions, not from data about real students. One CPT row was adjusted while
  building these scenarios (see the tuning section of
  [cpt_explanations.md](cpt_explanations.md)).
- **Some decisions are close.** For example, intense and light differ by 0.1 EU
  for a struggling student with low stress and 4–7 days left.
- **The countdown's stress update is a fixed rule.** It is not inferred from the
  network.
