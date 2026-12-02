"""Tests for the simulated student scenarios (src/scenarios.py)."""
import pytest

from src.decision import ACTIONS
from src.inference import PlannerInference
from src.scenarios import (
    COMPARISON_SITUATION,
    EXAMPLE_DAYS,
    STUDENTS,
    compare_students,
    decision_grid,
    simulate_countdown,
    student_evidence,
)


@pytest.fixture(scope="module")
def planner():
    return PlannerInference()


def test_students_differ_only_in_concept_difficulty():
    evidences = [student_evidence(key, "high", 2) for key in STUDENTS]
    for evidence in evidences:
        assert evidence["CurrentStress"] == "high" and evidence["DaysRemaining"] == "few"
    assert len({tuple(sorted(e.items())) for e in evidences}) == len(STUDENTS)


def test_each_student_gets_a_different_action_in_the_comparison(planner):
    table = compare_students(**COMPARISON_SITUATION, planner=planner)
    chosen = table[table.chosen].set_index("student")["action"].to_dict()
    assert chosen == {"Struggling": "intense", "Average": "light", "Advanced": "rest"}


def test_comparison_has_one_row_per_student_and_action(planner):
    table = compare_students(planner=planner)
    assert len(table) == len(STUDENTS) * len(ACTIONS)
    assert table.groupby("student")["chosen"].sum().eq(1).all()


def test_decision_grid_covers_every_situation(planner):
    grid = decision_grid(planner)
    assert len(grid) == len(STUDENTS) * 2 * len(EXAMPLE_DAYS)
    assert set(grid.best_action) == set(ACTIONS)


def test_countdown_plans_every_day_until_the_exam(planner):
    plan = simulate_countdown("average", days_before_exam=10, planner=planner)
    assert list(plan.days_left) == list(range(10, 0, -1))


def test_countdown_stress_follows_yesterdays_action(planner):
    plan = simulate_countdown("struggling", days_before_exam=14, initial_stress="high", planner=planner)
    for yesterday, today in zip(plan.itertuples(), list(plan.itertuples())[1:]):
        if yesterday.action == "intense":
            assert today.current_stress == "high"
        elif yesterday.action == "rest":
            assert today.current_stress == "low"
        else:
            assert today.current_stress == yesterday.current_stress


def test_struggling_student_crams_only_at_the_end(planner):
    plan = simulate_countdown("struggling", days_before_exam=14, planner=planner)
    intense_days = set(plan[plan.action == "intense"].days_left)
    assert intense_days and max(intense_days) <= 3
