# Model Design

The planner is a Bayesian network with **10 variables**. Each day it answers one
question: *given how hard each concept is for this student, how stressed they are,
and how many days are left, which study action should go on the calendar today?*

## Variables

| # | Variable | States | Role | Meaning |
|---|----------|--------|------|---------|
| 1 | `ProbabilityDifficulty` | easy, hard | evidence | How hard the student finds probability basics (e.g. from quiz scores or self-report) |
| 2 | `BayesNetsDifficulty` | easy, hard | evidence | How hard the student finds Bayesian networks |
| 3 | `DecisionTheoryDifficulty` | easy, hard | evidence | How hard the student finds utility and decision theory |
| 4 | `Mastery` | low, medium, high | hidden | Overall current mastery of the exam material |
| 5 | `CurrentStress` | low, high | evidence | The student's stress level today |
| 6 | `DaysRemaining` | few, some, many | evidence | Days until the exam: few = 1–3, some = 4–7, many = 8+ |
| 7 | `StudyAction` | intense, light, rest | decision | Today's action: 5-hour intense block, 1-hour light review, or rest day |
| 8 | `Preparedness` | low, high | hidden | How prepared the student will be on exam day |
| 9 | `Stress` | low, medium, high | **query** | Stress leading into the exam (captures last-minute cramming stress) |
| 10 | `ExamSuccess` | fail, pass | **query** | Whether the student passes the exam |

## Structure

![Network diagram](network_diagram.png)

The image is generated from `src/model.py` with `python -m src.diagram`. The same
structure as a Mermaid chart:

```mermaid
graph TD
    P[ProbabilityDifficulty] --> M[Mastery]
    B[BayesNetsDifficulty] --> M
    D[DecisionTheoryDifficulty] --> M
    M --> PR[Preparedness]
    A[StudyAction] --> PR
    DR[DaysRemaining] --> PR
    A --> S[Stress]
    DR --> S
    CS[CurrentStress] --> S
    PR --> E[ExamSuccess]
    S --> E
```

### Why these edges

- **Concept difficulties → Mastery.** Mastery is what the concept difficulties have
  in common: the more concepts a student finds hard, the lower their overall mastery.
  Funnelling the three concepts through one node keeps the downstream CPTs small
  (otherwise `Preparedness` would need 3 × 2 × 2 × 2 × 3 × 3 parent combinations).
- **Mastery, StudyAction, DaysRemaining → Preparedness.** Exam-day preparedness
  starts from current mastery. Today's action moves it up or down, and the effect
  is larger when the exam is close, because there is less time to make up for a
  rest day or to spread out work.
- **StudyAction, DaysRemaining, CurrentStress → Stress.** Stress builds on how
  stressed the student already is. A long intense block raises it, rest lowers it,
  and an intense block with only a few days left is the cramming situation the
  planner should avoid when it can.
- **Preparedness, Stress → ExamSuccess.** Being prepared is the main driver of
  passing, while high stress hurts performance even for a prepared student.

### StudyAction as a decision node

`StudyAction` is the system's choice, not something we observe. It is modelled as a
root node with a uniform prior so the whole thing stays a plain Bayesian network
that pgmpy can run inference on. To evaluate an action we set it as evidence,
`StudyAction = a`. Because the node has no parents, conditioning on it is the same
as intervening on it, so `P(outcome | evidence, StudyAction = a)` is the outcome
distribution we would get *by taking* action `a`. The decision layer repeats this
for each action and picks the one with the highest expected utility.

### Why binary concept difficulties

Two states (easy, hard) per concept give 2³ = 8 combinations, which is few enough
that the `Mastery` CPT can be written out row by row and explained. It still gives
a clear range from struggling (all hard) through average (mixed) to advanced
(all easy).
