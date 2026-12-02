"""Decision layer: actions, the utility function, and expected utility.

See docs/decision.md for the reasoning behind the utility values.
"""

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
