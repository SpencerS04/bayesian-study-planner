"""Tests for the decision layer (src/decision.py)."""
import pytest

from src.decision import ACTIONS, decide, expected_utility, utility
from src.inference import PlannerInference
from src.model import CONCEPT_NODES


@pytest.fixture(scope="module")
def planner():
    return PlannerInference()


def student(difficulties, current_stress, days):
    return {**dict(zip(CONCEPT_NODES, difficulties)), "CurrentStress": current_stress, "DaysRemaining": days}


STRUGGLING = ["hard", "hard", "hard"]
AVERAGE = ["easy", "hard", "easy"]
ADVANCED = ["easy", "easy", "easy"]


@pytest.mark.parametrize(
    "exam, stress, expected",
    [("pass", "low", 100), ("pass", "medium", 90), ("pass", "high", 70),
     ("fail", "low", 0), ("fail", "medium", -10), ("fail", "high", -30)],
)
def test_utility_table(exam, stress, expected):
    assert utility(exam, stress) == expected


def test_stress_weight_scales_only_the_stress_penalty():
    assert utility("pass", "high", stress_weight=2) == 100 - 60
    assert utility("pass", "low", stress_weight=2) == 100


def test_expected_utility_is_probability_weighted_sum():
    dist = {("pass", "low"): 0.5, ("fail", "high"): 0.5}
    assert expected_utility(dist) == pytest.approx(0.5 * 100 + 0.5 * -30)


def test_decision_matches_highest_expected_utility(planner):
    result = decide(student(AVERAGE, "low", "some"), planner)
    assert result.best_action == max(result.expected_utilities, key=result.expected_utilities.get)
    assert set(result.expected_utilities) == set(ACTIONS)


@pytest.mark.parametrize(
    "difficulties, current_stress, days, expected",
    [
        (STRUGGLING, "low", "few", "intense"),   # exam is close and the student is behind
        (STRUGGLING, "high", "few", "intense"),  # still worth the stress this close to the exam
        (AVERAGE, "low", "some", "light"),       # steady review is enough
        (AVERAGE, "low", "few", "light"),
        (ADVANCED, "high", "few", "rest"),       # already prepared, so reduce stress
        (ADVANCED, "high", "some", "rest"),
        (ADVANCED, "high", "many", "rest"),
    ],
)
def test_different_students_get_different_actions(planner, difficulties, current_stress, days, expected):
    assert decide(student(difficulties, current_stress, days), planner).best_action == expected


def test_caring_more_about_stress_leads_to_rest(planner):
    evidence = student(STRUGGLING, "low", "few")
    assert decide(evidence, planner).best_action == "intense"
    assert decide(evidence, planner, stress_weight=10).best_action == "rest"


def test_ties_go_to_the_less_demanding_action(planner, monkeypatch):
    flat = {("pass", "low"): 1.0}
    monkeypatch.setattr(planner, "outcomes_for_all_actions", lambda evidence: {a: flat for a in ACTIONS})
    assert decide({}, planner).best_action == "rest"


def test_summary_marks_the_best_action(planner):
    result = decide(student(STRUGGLING, "low", "few"), planner)
    marked = [line for line in result.summary().splitlines() if line.endswith("*")]
    assert len(marked) == 1 and marked[0].startswith("intense")


def test_concept_difficulty_alone_changes_the_action(planner):
    """Same stress and days left, only the concept difficulties differ."""
    actions = [decide(student(d, "high", "few"), planner).best_action for d in (STRUGGLING, AVERAGE, ADVANCED)]
    assert actions == ["intense", "light", "rest"]
