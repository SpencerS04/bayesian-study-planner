# CPT Explanations

The numbers are not estimated from data, they are handpicked.
The source of truth is [`src/model.py`](../src/model.py), and
`tests/test_model.py` checks that the tables keep the behaviour described here.

## Root priors

| Variable                   | Distribution       | Reasoning                                                                                              |
| -------------------------- | ------------------ | ------------------------------------------------------------------------------------------------------ |
| `ProbabilityDifficulty`    | easy 0.7, hard 0.3 | Probability basics are the most familiar topic, since most students have seen them in earlier courses. |
| `BayesNetsDifficulty`      | easy 0.5, hard 0.5 | Bayes nets are new material and the hardest topic for most students, so this is a coin flip.           |
| `DecisionTheoryDifficulty` | easy 0.6, hard 0.4 | Utility and expected value are fairly intuitive, but they build on probability.                        |
| `CurrentStress`            | low 0.6, high 0.4  | Most students are not highly stressed on a typical day before an exam.                                 |
| `DaysRemaining`            | uniform            | Always observed (computed from the exam date), so the prior has no effect.                             |
| `StudyAction`              | uniform            | Decision node, always set as evidence, so the prior has no effect.                                     |

The difficulty priors only matter when a concept's difficulty is unknown, for
example a new student who has not taken a quiz on that topic yet.

## P(Mastery | concept difficulties)

| Probability | BayesNets | DecisionTheory | low  | medium | high |
| ----------- | --------- | -------------- | ---- | ------ | ---- |
| easy        | easy      | easy           | 0.05 | 0.20   | 0.75 |
| easy        | easy      | hard           | 0.15 | 0.45   | 0.40 |
| easy        | hard      | easy           | 0.20 | 0.45   | 0.35 |
| hard        | easy      | easy           | 0.25 | 0.45   | 0.30 |
| easy        | hard      | hard           | 0.45 | 0.40   | 0.15 |
| hard        | easy      | hard           | 0.50 | 0.37   | 0.13 |
| hard        | hard      | easy           | 0.55 | 0.35   | 0.10 |
| hard        | hard      | hard           | 0.80 | 0.17   | 0.03 |

- **The number of hard concepts drives the shape.** No hard concepts puts most of
  the mass on high mastery, one makes medium most likely, two makes low most
  likely, and three makes low mastery very likely (0.80).
- **Not all concepts weigh the same.** Struggling with probability hurts most
  because the other two topics build on it. Struggling with decision theory hurts
  least because it is the most self-contained. So for the same number of hard
  concepts, rows where probability is hard have the lowest P(high mastery), and
  rows where decision theory is the only hard topic have the highest.
- **No row is certain.** Even an all-easy student has a 5% chance of low mastery,
  because self-reported or quiz-based difficulty is a noisy signal.

## P(Preparedness = high | Mastery, StudyAction, DaysRemaining)

`P(Preparedness = low)` is the complement.

| Mastery | Action  | few (1–3) | some (4–7) | many (8+) |
| ------- | ------- | --------- | ---------- | --------- |
| low     | intense | 0.55      | 0.58       | 0.60      |
| low     | light   | 0.25      | 0.40       | 0.50      |
| low     | rest    | 0.08      | 0.25       | 0.42      |
| medium  | intense | 0.80      | 0.82       | 0.84      |
| medium  | light   | 0.62      | 0.72       | 0.78      |
| medium  | rest    | 0.35      | 0.58       | 0.72      |
| high    | intense | 0.93      | 0.94       | 0.95      |
| high    | light   | 0.90      | 0.92       | 0.94      |
| high    | rest    | 0.86      | 0.89       | 0.92      |

- **Mastery sets the baseline.** A high-mastery student is likely to be prepared
  whatever they do today. A low-mastery student is not.
- **More study today always helps:** intense > light > rest in every row.
- **The gap between actions shrinks as mastery rises.** Intense vs rest is a
  47-point difference for low mastery with few days left, but only 7 points for
  high mastery. Advanced students have diminishing returns from extra study.
- **The gap also shrinks as days remaining grow.** With 8+ days left, a rest day
  can be made up later, so today's choice matters less (low mastery: 0.60 vs 0.42).
  With 1–3 days left there is no time to recover (0.55 vs 0.08).

## P(Stress | CurrentStress, StudyAction, DaysRemaining)

| CurrentStress | Action  | Days | low  | medium | high |
| ------------- | ------- | ---- | ---- | ------ | ---- |
| low           | intense | few  | 0.15 | 0.45   | 0.40 |
| low           | intense | some | 0.25 | 0.50   | 0.25 |
| low           | intense | many | 0.35 | 0.45   | 0.20 |
| low           | light   | few  | 0.45 | 0.40   | 0.15 |
| low           | light   | some | 0.60 | 0.32   | 0.08 |
| low           | light   | many | 0.70 | 0.25   | 0.05 |
| low           | rest    | few  | 0.60 | 0.30   | 0.10 |
| low           | rest    | some | 0.70 | 0.25   | 0.05 |
| low           | rest    | many | 0.78 | 0.18   | 0.04 |
| high          | intense | few  | 0.03 | 0.27   | 0.70 |
| high          | intense | some | 0.05 | 0.35   | 0.60 |
| high          | intense | many | 0.10 | 0.40   | 0.50 |
| high          | light   | few  | 0.15 | 0.45   | 0.40 |
| high          | light   | some | 0.25 | 0.50   | 0.25 |
| high          | light   | many | 0.35 | 0.45   | 0.20 |
| high          | rest    | few  | 0.30 | 0.45   | 0.25 |
| high          | rest    | some | 0.45 | 0.40   | 0.15 |
| high          | rest    | many | 0.55 | 0.35   | 0.10 |

- **Current stress carries forward.** Every high-current-stress row is shifted
  toward high stress compared with the matching low row.
- **Intense blocks add stress, rest removes it:** P(high stress) is ordered
  intense > light ≥ rest in every row.
- **Few days left adds pressure.** Each column shifts toward high stress as the
  exam gets closer. The worst case, an already stressed student doing a 5-hour
  block with 1–3 days left (P(high) = 0.70), is the last-minute cramming
  scenario the utility function penalises.
- **Rest is not stress-free near the exam.** Resting with few days left still
  carries some high-stress probability (0.10 or 0.25) because the exam itself is
  close.

## P(ExamSuccess | Preparedness, Stress)

| Preparedness | Stress | fail | pass |
| ------------ | ------ | ---- | ---- |
| low          | low    | 0.70 | 0.30 |
| low          | medium | 0.75 | 0.25 |
| low          | high   | 0.85 | 0.15 |
| high         | low    | 0.05 | 0.95 |
| high         | medium | 0.10 | 0.90 |
| high         | high   | 0.22 | 0.78 |

- **Preparedness dominates.** Moving from low to high preparedness raises the pass
  probability by 63–65 points at every stress level.
- **Stress hurts at every preparedness level.** High stress costs a prepared
  student 17 points (0.95 → 0.78) through test anxiety and fatigue. This is why
  studying harder is not automatically better.
- **An unprepared student can still pass** (0.30 at best), reflecting partial
  knowledge and lenient questions.

## How the parameters were tuned

The tables were first written from the reasoning above, then adjusted so that,
under a plausible utility function, the three student profiles lead to different
actions. An all-hard student with few days left should get an intense block, a
mixed student a light review, and an all-easy or highly stressed student with
time to spare a rest day. In the first draft the preparedness gains from intense
study were too small to outweigh the stress they caused, so intense was never the
best choice. Raising the low- and medium-mastery intense rows and making
`ExamSuccess` more sensitive to preparedness fixed that, without breaking any of
the orderings listed above.

A second, smaller change came when building the scenarios. The rubric asks for
concept difficulty on its own to change the action, so the scenarios keep current
stress and days remaining fixed and vary only the difficulties. Under the first
values, an all-easy student who was stressed with 1–3 days left was still told
to do a light review, because a rest day dropped their preparedness from 0.90 to
0.82. That is a large loss for a student who already knows the material, and it
contradicts the diminishing-returns idea above. The high-mastery rest row was
raised from (0.82, 0.88, 0.92) to (0.86, 0.89, 0.92). Now the three students
get intense, light and rest in the same situation.
