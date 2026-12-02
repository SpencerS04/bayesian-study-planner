"""Decision layer: actions, the utility function, and expected utility.

See docs/decision.md for the reasoning behind the utility values.
"""

from dataclasses import dataclass

from src.inference import PlannerInference
from src.model import STATES

ACTIONS = {
    "intense": "Schedule a mandatory 5-hour intense study block today",
    "light": "Schedule a light 1-hour review session today",
    "rest": "Clear today's study sessions for a rest day",
}
assert list(ACTIONS) == STATES["StudyAction"], "ACTIONS must match the StudyAction states"

# U(ExamSuccess, Stress) = SUCCESS_REWARD * [ExamSuccess = pass] - stress_weight * STRESS_COST[Stress]
SUCCESS_REWARD = 100
STRESS_COST = {"low": 0, "medium": 10, "high": 30}


def utility(exam_success, stress, stress_weight=1.0):
    """Utility of one outcome: reward for passing minus a penalty for stress.

    stress_weight scales how much the student cares about stress compared with
    passing (1.0 is the default trade-off; higher values favour rest).
    """
    reward = SUCCESS_REWARD if exam_success == "pass" else 0
    return reward - stress_weight * STRESS_COST[stress]


def expected_utility(outcome_distribution, stress_weight=1.0):
    """EU = sum over (exam, stress) of P(exam, stress) * U(exam, stress).

    outcome_distribution is the joint from PlannerInference.outcome_distribution.
    """
    return sum(
        p * utility(exam, stress, stress_weight) for (exam, stress), p in outcome_distribution.items()
    )


# Ties go to the less demanding action, so the planner never adds stress for nothing.
_TIE_BREAK_ORDER = ["rest", "light", "intense"]


@dataclass
class Decision:
    """The planner's choice for one day, with the numbers behind it."""

    best_action: str
    expected_utilities: dict  # action -> EU
    p_pass: dict  # action -> P(ExamSuccess = pass)
    p_high_stress: dict  # action -> P(Stress = high)

    def summary(self):
        """Multi-line text table of every action, best action marked with *."""
        lines = [f"{'action':<8} {'EU':>6} {'P(pass)':>8} {'P(high stress)':>15}"]
        for action in ACTIONS:
            mark = " *" if action == self.best_action else ""
            lines.append(
                f"{action:<8} {self.expected_utilities[action]:>6.1f} "
                f"{self.p_pass[action]:>8.2f} {self.p_high_stress[action]:>15.2f}{mark}"
            )
        return "\n".join(lines)


def decide(evidence, planner=None, stress_weight=1.0):
    """Compute the expected utility of every action and pick the best one.

    evidence holds the observed variables (concept difficulties, CurrentStress,
    DaysRemaining). Any subset is fine; unobserved ones use their priors.
    """
    planner = planner or PlannerInference()
    outcomes = planner.outcomes_for_all_actions(evidence)

    eus = {a: expected_utility(outcomes[a], stress_weight) for a in ACTIONS}
    p_pass = {a: sum(p for (exam, _), p in outcomes[a].items() if exam == "pass") for a in ACTIONS}
    p_high = {a: sum(p for (_, stress), p in outcomes[a].items() if stress == "high") for a in ACTIONS}

    best = max(_TIE_BREAK_ORDER, key=lambda a: eus[a])  # max keeps the first of equal values
    return Decision(best, eus, p_pass, p_high)
