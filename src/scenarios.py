"""Simulated students, used to show that the planner adapts its schedule.

Each student is defined only by how hard they find the three concepts. The
functions below put those students into different situations (current stress,
days until the exam) and record what the planner decides.
"""

from dataclasses import dataclass

import pandas as pd

from src.decision import ACTIONS, decide
from src.inference import PlannerInference, days_to_state
from src.model import CONCEPT_NODES


@dataclass(frozen=True)
class Student:
    name: str
    description: str
    difficulties: dict  # concept node -> "easy" / "hard"


def _difficulties(probability, bayes_nets, decision_theory):
    return dict(zip(CONCEPT_NODES, (probability, bayes_nets, decision_theory)))


STUDENTS = {
    "struggling": Student(
        "Struggling", "Finds all three concepts hard", _difficulties("hard", "hard", "hard")
    ),
    "average": Student(
        "Average", "Comfortable with probability and decision theory, finds Bayes nets hard",
        _difficulties("easy", "hard", "easy"),
    ),
    "advanced": Student(
        "Advanced", "Finds all three concepts easy", _difficulties("easy", "easy", "easy")
    ),
}

# The situation used for the head-to-head comparison: every student is stressed
# with 2 days left, so the only difference between them is concept difficulty.
COMPARISON_SITUATION = {"current_stress": "high", "days_left": 2}

# One representative day count for each DaysRemaining state.
EXAMPLE_DAYS = {"few": 2, "some": 5, "many": 10}


def student_evidence(student_key, current_stress, days_left):
    """Evidence for the network: the student's difficulties plus their situation."""
    return {
        **STUDENTS[student_key].difficulties,
        "CurrentStress": current_stress,
        "DaysRemaining": days_to_state(days_left),
    }


def compare_students(current_stress="high", days_left=2, planner=None):
    """Every student in the same situation. One row per (student, action)."""
    planner = planner or PlannerInference()
    rows = []
    for key, student in STUDENTS.items():
        decision = decide(student_evidence(key, current_stress, days_left), planner)
        for action in ACTIONS:
            rows.append({
                "student": student.name,
                "action": action,
                "expected_utility": decision.expected_utilities[action],
                "p_pass": decision.p_pass[action],
                "p_high_stress": decision.p_high_stress[action],
                "chosen": action == decision.best_action,
            })
    return pd.DataFrame(rows)


def decision_grid(planner=None):
    """Best action for every student, current stress level, and days-remaining state."""
    planner = planner or PlannerInference()
    rows = []
    for key, student in STUDENTS.items():
        for current_stress in ("low", "high"):
            for days_state, days_left in EXAMPLE_DAYS.items():
                decision = decide(student_evidence(key, current_stress, days_left), planner)
                rows.append({
                    "student": student.name,
                    "current_stress": current_stress,
                    "days_remaining": days_state,
                    "best_action": decision.best_action,
                    **{f"eu_{a}": decision.expected_utilities[a] for a in ACTIONS},
                })
    return pd.DataFrame(rows)

