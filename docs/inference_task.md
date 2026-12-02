# Inference Task

## The query

For each candidate action `a ∈ {intense, light, rest}` the system computes

```
P(ExamSuccess, Stress | ProbabilityDifficulty, BayesNetsDifficulty,
                        DecisionTheoryDifficulty, CurrentStress,
                        DaysRemaining, StudyAction = a)
```

| Role | Variables |
|------|-----------|
| **Query** | `ExamSuccess`, `Stress` (joint) |
| **Evidence** | the three concept difficulties, `CurrentStress`, `DaysRemaining` |
| **Decision (set as evidence)** | `StudyAction` |
| **Hidden (summed out)** | `Mastery`, `Preparedness` |

### Why ExamSuccess and Stress

The project asks for a utility that balances **exam success** against **stress**,
so the utility function is `U(ExamSuccess, Stress)` and these are exactly the
variables it needs. They are queried *jointly* rather than as two separate
marginals because they are not independent given the evidence. Both depend on
`StudyAction` and `DaysRemaining`, and `Stress` is a parent of `ExamSuccess`.
Expected utility needs the probability of each (success, stress) combination:

```
EU(a) = Σ_e Σ_s  P(ExamSuccess = e, Stress = s | evidence, StudyAction = a) · U(e, s)
```

Multiplying the two marginals would give the wrong numbers.

### Why Mastery and Preparedness are hidden

Neither can be observed directly. Mastery is inferred from the concept
difficulties, and preparedness is a prediction about exam day. Both are summed
out during elimination. `marginals(..., variables=["Mastery"])` can still
report them, which is useful for explaining a decision.

### Partial evidence

Any subset of the evidence variables may be given. If a concept's difficulty is
unknown (e.g. no quiz on it yet), its prior is used.

## Algorithm

pgmpy's built-in **Variable Elimination** (`pgmpy.inference.VariableElimination`).
The network has 10 discrete variables with at most 3 states each, so exact
inference is instant and an approximate method is not needed.
`tests/test_inference.py` checks the results against a brute-force sum over the
full joint distribution.

## API (`src/inference.py`)

```python
from src.inference import PlannerInference, days_to_state

planner = PlannerInference()
evidence = {
    "ProbabilityDifficulty": "hard",
    "BayesNetsDifficulty": "hard",
    "DecisionTheoryDifficulty": "hard",
    "CurrentStress": "low",
    "DaysRemaining": days_to_state(2),   # "few"
}

planner.outcome_distribution(evidence, "light")   # {(exam, stress): p, ...}
planner.marginals(evidence, "light")              # {"ExamSuccess": {...}, "Stress": {...}}
planner.outcomes_for_all_actions(evidence)        # {action: joint distribution}
```

Invalid variable names, states, or actions raise `ValueError`.

## Example results

Low current stress, exam in 1–3 days:

| Student | Action | P(pass) | P(high stress) |
|---------|--------|---------|----------------|
| Struggling (all hard) | intense | 0.605 | 0.40 |
| | light | 0.473 | 0.15 |
| | rest | 0.367 | 0.10 |
| Average (Bayes nets hard) | intense | 0.728 | 0.40 |
| | light | 0.674 | 0.15 |
| | rest | 0.577 | 0.10 |
| Advanced (all easy) | intense | 0.786 | 0.40 |
| | light | 0.783 | 0.15 |
| | rest | 0.736 | 0.10 |

This shows the trade-off the decision layer has to resolve. An intense block
raises a struggling student's pass probability by 24 points over a rest day, but
an advanced student gains only 5 points for the same increase in stress.
P(high stress) does not depend on the concept difficulties: in this network,
stress depends only on current stress, the action, and days remaining.
