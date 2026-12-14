"""Tests for the sensitivity analysis script (scripts/sensitivity.py)."""
import numpy as np
import pytest

from scripts.sensitivity import grid_decisions, lambda_sweep, noisy_model, switch_points
from src.inference import PlannerInference
from src.model import PARENTS, build_model


@pytest.fixture(scope="module")
def planner():
    return PlannerInference()


def test_noisy_model_still_has_valid_cpts():
    model = noisy_model(0.1, np.random.default_rng(0))
    for variable in PARENTS:
        values = model.get_cpds(variable).get_values()
        assert (values > 0).all()
        assert np.allclose(values.sum(axis=0), 1)


def test_noise_actually_changes_the_cpts():
    original = build_model().get_cpds("Preparedness").get_values()
    noisy = noisy_model(0.05, np.random.default_rng(1)).get_cpds("Preparedness").get_values()
    assert not np.allclose(original, noisy)


def test_zero_noise_gives_the_same_decisions(planner):
    model = noisy_model(0.0, np.random.default_rng(2))
    assert grid_decisions(PlannerInference(model)) == grid_decisions(planner)


def test_higher_stress_weight_never_moves_toward_more_studying(planner):
    # as lambda goes up the action should only go intense -> light -> rest, never back
    order = {"intense": 0, "light": 1, "rest": 2}
    sweep = lambda_sweep(planner)
    for student in sweep.student.unique():
        actions = [order[a] for a in sweep[sweep.student == student].best_action]
        assert actions == sorted(actions)


def test_struggling_student_needs_the_biggest_lambda_to_rest(planner):
    points = switch_points(lambda_sweep(planner))
    rest = points[points.action == "rest"].set_index("student").from_lambda
    assert rest["struggling"] > rest["average"] > rest["advanced"]
