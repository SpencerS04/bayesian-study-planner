"""Tests for the inference task (src/inference.py)."""
from itertools import product

import pytest

from src.inference import PlannerInference, days_to_state, validate_evidence
from src.model import CONCEPT_NODES, PARENTS, PRIORS, STATES, TABLES

STRUGGLING = {**dict.fromkeys(CONCEPT_NODES, "hard"), "CurrentStress": "low", "DaysRemaining": "few"}
ADVANCED = {**dict.fromkeys(CONCEPT_NODES, "easy"), "CurrentStress": "low", "DaysRemaining": "few"}


@pytest.fixture(scope="module")
def planner():
    return PlannerInference()


def brute_force_joint(evidence):
    """P(ExamSuccess, Stress | evidence) by summing the full joint over every assignment."""
    variables = list(STATES)
    totals = {}
    for values in product(*(STATES[v] for v in variables)):
        world = dict(zip(variables, values))
        if any(world[k] != v for k, v in evidence.items()):
            continue
        p = 1.0
        for v in variables:
            if v in PRIORS:
                p *= PRIORS[v][STATES[v].index(world[v])]
            else:
                parent_states = tuple(world[parent] for parent in PARENTS[v])
                p *= TABLES[v][parent_states][STATES[v].index(world[v])]
        key = (world["ExamSuccess"], world["Stress"])
        totals[key] = totals.get(key, 0.0) + p
    z = sum(totals.values())
    return {k: v / z for k, v in totals.items()}


@pytest.mark.parametrize("action", STATES["StudyAction"])
@pytest.mark.parametrize("evidence", [STRUGGLING, ADVANCED, {"DaysRemaining": "many"}], ids=["struggling", "advanced", "partial"])
def test_variable_elimination_matches_enumeration(planner, evidence, action):
    result = planner.outcome_distribution(evidence, action)
    expected = brute_force_joint({**evidence, "StudyAction": action})
    assert result == pytest.approx(expected)


def test_joint_distribution_sums_to_one(planner):
    dist = planner.outcome_distribution(STRUGGLING, "light")
    assert len(dist) == len(STATES["ExamSuccess"]) * len(STATES["Stress"])
    assert sum(dist.values()) == pytest.approx(1.0)


def test_marginals_agree_with_joint(planner):
    joint = planner.outcome_distribution(STRUGGLING, "intense")
    marginals = planner.marginals(STRUGGLING, "intense")
    p_pass = sum(p for (exam, _), p in joint.items() if exam == "pass")
    p_high = sum(p for (_, stress), p in joint.items() if stress == "high")
    assert marginals["ExamSuccess"]["pass"] == pytest.approx(p_pass)
    assert marginals["Stress"]["high"] == pytest.approx(p_high)


def test_intense_study_helps_a_struggling_student_pass(planner):
    p_pass = {a: planner.marginals(STRUGGLING, a)["ExamSuccess"]["pass"] for a in STATES["StudyAction"]}
    assert p_pass["intense"] > p_pass["light"] > p_pass["rest"]


def test_advanced_student_gains_little_from_intense_study(planner):
    def gain(evidence):
        m = {a: planner.marginals(evidence, a)["ExamSuccess"]["pass"] for a in ("intense", "rest")}
        return m["intense"] - m["rest"]

    assert gain(ADVANCED) < gain(STRUGGLING) / 2


def test_outcomes_for_all_actions_covers_every_action(planner):
    assert set(planner.outcomes_for_all_actions(ADVANCED)) == set(STATES["StudyAction"])


@pytest.mark.parametrize(
    "evidence",
    [{"Mood": "good"}, {"DaysRemaining": "tomorrow"}, {"ExamSuccess": "pass"}, {"StudyAction": "rest"}],
)
def test_invalid_evidence_is_rejected(evidence):
    with pytest.raises(ValueError):
        validate_evidence(evidence)


def test_invalid_action_is_rejected(planner):
    with pytest.raises(ValueError):
        planner.outcome_distribution(ADVANCED, "nap")


@pytest.mark.parametrize("days, state", [(0, "few"), (3, "few"), (4, "some"), (7, "some"), (8, "many"), (30, "many")])
def test_days_to_state(days, state):
    assert days_to_state(days) == state


def test_days_to_state_rejects_past_exams():
    with pytest.raises(ValueError):
        days_to_state(-1)
