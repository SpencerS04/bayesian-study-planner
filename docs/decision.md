# Decision Layer

The decision layer ([`src/decision.py`](../src/decision.py)) turns the inference
results into one action for the day.

## Actions

| Action | What goes on the calendar |
|--------|---------------------------|
| `intense` | A mandatory 5-hour study block (9:00–14:00) |
| `light` | A 1-hour light review session (19:00–20:00) |
| `rest` | Today's study sessions are cleared and an all-day "Rest day" marker is added |

These are the states of the `StudyAction` decision node in the network.

## Utility function

The utility depends on the two query variables, `ExamSuccess` and `Stress`:

```
U(ExamSuccess, Stress) = 100 · [ExamSuccess = pass] − λ · cost(Stress)

cost(low) = 0,  cost(medium) = 10,  cost(high) = 30
```

With the default weight λ = 1:

| | Stress low | Stress medium | Stress high |
|---|---|---|---|
| **pass** | 100 | 90 | 70 |
| **fail** | 0 | −10 | −30 |

- **Passing is worth 100.** It is the main goal, so it sets the scale.
- **Stress is a penalty, not a reward.** Medium stress costs 10, which is normal
  exam pressure and not a big deal. High stress costs 30, three times as much,
  because last-minute cramming stress is what the planner is meant to prevent.
  So passing while highly stressed (70) is clearly worse than passing calmly (100),
  but still far better than failing.
- **The terms are additive.** The stress penalty is the same whether the student
  passes or fails, which keeps the function easy to explain and to change.
- **λ (`stress_weight`) is the stress trade-off.** λ = 1 is the default. A student
  who cares more about their wellbeing than their grade can raise it: at λ = 10,
  even a struggling student a few days before the exam is told to rest.

## Expected utility

For each action `a`, the inference layer gives the joint distribution
`P(ExamSuccess, Stress | evidence, StudyAction = a)`, and

```
EU(a) = Σ_e Σ_s  P(ExamSuccess = e, Stress = s | evidence, StudyAction = a) · U(e, s)
```

The planner takes the action with the highest EU. If two actions tie, it picks
the less demanding one (rest, then light, then intense), so it never adds stress
for no gain.

## Results by student type

Best action (with EU of intense / light / rest) for each profile:

| Student | Current stress | Few days (1–3) | Some days (4–7) | Many days (8+) |
|---------|----------------|----------------|-----------------|----------------|
| Struggling (all hard) | low | intense (44.0 / 38.8 / 30.7) | light (52.0 / 52.1 / 45.1) | light (56.3 / 60.4 / 57.1) |
| Struggling (all hard) | high | **intense** (32.9 / 26.6 / 21.6) | light (38.0 / 41.6 / 38.3) | rest (43.2 / 50.5 / 51.7) |
| Average (Bayes nets hard) | low | light (56.3 / 58.9 / 51.7) | light (63.8 / 68.7 / 64.4) | light (67.9 / 74.6 / 72.9) |
| Average (Bayes nets hard) | high | **light** (45.0 / 46.6 / 42.6) | light (49.7 / 58.1 / 57.5) | rest (54.7 / 64.6 / 67.6) |
| Advanced (all easy) | low | light (62.1 / 69.8 / 67.6) | light (69.2 / 77.0 / 75.7) | light (73.1 / 81.5 / 81.0) |
| Advanced (all easy) | high | **rest** (50.7 / 57.3 / 58.4) | rest (55.0 / 66.3 / 68.8) | rest (59.8 / 71.5 / 75.7) |

What the table shows:

- **Intense blocks are for students who are behind with little time left.** Only
  the struggling student with 1–3 days left gets one. Their chance of passing goes
  up a lot, which outweighs the added stress.
- **Light review is the default.** Most students most of the time get a steady
  hour of review.
- **Rest wins when the student is stressed and either has time or is already
  prepared.** With high current stress and many days left, a rest day lowers stress
  at little cost to preparedness, because there is time to catch up. An advanced
  student who is stressed gets rest even 1–3 days before the exam.
- **Concept difficulty alone changes the action.** In the high current stress rows of the
  "few days" column (in bold), the three students get intense, light and rest. Only the concept
  difficulties differ between them.
- **Some decisions are close.** For a struggling student with 4–7 days left,
  intense and light are only 0.1 apart, so small changes to the CPTs or utility
  could flip the choice. This is worth mentioning in the report as a limitation.
