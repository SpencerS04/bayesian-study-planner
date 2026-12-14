"""Sensitivity analysis for the report's discussion section.

Checks how robust the planner's decisions are to:
  1. the stress weight lambda in the utility function, and
  2. random noise on every handcrafted CPT entry.

Run from the project root:

    python -m scripts.sensitivity_analysis

Writes results/sensitivity_lambda.csv and results/sensitivity_cpt_noise.csv and
prints a summary. The noise is seeded, so the numbers are reproducible.
"""

import copy
import random
from pathlib import Path

import pandas as pd

import src.model as model_module
from src.decision import decide
from src.inference import PlannerInference
from src.scenarios import COMPARISON_SITUATION, EXAMPLE_DAYS, STUDENTS, student_evidence

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
SITUATIONS = [(stress, days) for stress in ("low", "high") for days in EXAMPLE_DAYS.values()]
NOISE_LEVELS = (0.02, 0.05, 0.10)
TRIALS = 150
SEED = 0


def decision_grid(planner, stress_weight=1.0):
    """Best action for every student in every (current stress, days left) situation."""
    return {
        (student, stress, days): decide(student_evidence(student, stress, days), planner, stress_weight).best_action
        for student in STUDENTS
        for stress, days in SITUATIONS
    }


def comparison_actions(planner, stress_weight=1.0):
    """Best action for each student in the head-to-head comparison situation."""
    stress, days = COMPARISON_SITUATION["current_stress"], COMPARISON_SITUATION["days_left"]
    return {s: decide(student_evidence(s, stress, days), planner, stress_weight).best_action for s in STUDENTS}


def lambda_thresholds(planner, max_weight=10.0, step=0.01):
    """For each student in the comparison situation, the lambda values where the action changes."""
    rows = []
    for student in STUDENTS:
        previous = None
        for i in range(int(max_weight / step) + 1):
            weight = round(i * step, 2)
            action = comparison_actions(planner, weight)[student]
            if action != previous:
                rows.append({"student": student, "from_lambda": weight, "action": action})
                previous = action
    return pd.DataFrame(rows)


def perturbed_tables(tables, noise, rng):
    """Copy of the CPTs with uniform noise on every entry, rows re-normalised."""
    new_tables = {}
    for variable, table in tables.items():
        new_tables[variable] = {}
        for parents, row in table.items():
            noisy = [max(0.01, p + rng.uniform(-noise, noise)) for p in row]
            total = sum(noisy)
            new_tables[variable][parents] = [p / total for p in noisy]
    return new_tables


def cpt_noise_study(baseline_grid):
    """Re-run the decision grid under random CPT noise and count changed decisions."""
    original = copy.deepcopy(model_module.TABLES)
    rng = random.Random(SEED)
    rows = []
    try:
        for noise in NOISE_LEVELS:
            for trial in range(TRIALS):
                model_module.TABLES.update(perturbed_tables(original, noise, rng))
                planner = PlannerInference(model_module.build_model())
                grid = decision_grid(planner)
                changed = [key for key in grid if grid[key] != baseline_grid[key]]
                rows.append({
                    "noise": noise,
                    "trial": trial,
                    "decisions_changed": len(changed),
                    "students_still_differ": len(set(comparison_actions(planner).values())) == 3,
                    "changed_cells": ";".join(f"{s}/{st}/{d}d" for s, st, d in changed),
                })
    finally:
        model_module.TABLES.update(original)
    return pd.DataFrame(rows)


def main():
    planner = PlannerInference()

    thresholds = lambda_thresholds(planner)
    thresholds.to_csv(RESULTS_DIR / "sensitivity_lambda.csv", index=False)
    print("Stress weight (lambda) where each student's action changes")
    print(f"(comparison situation: {COMPARISON_SITUATION})")
    print(thresholds.to_string(index=False))

    noise = cpt_noise_study(decision_grid(planner))
    noise.to_csv(RESULTS_DIR / "sensitivity_cpt_noise.csv", index=False)
    summary = noise.groupby("noise").agg(
        mean_decisions_changed=("decisions_changed", "mean"),
        students_still_differ=("students_still_differ", "mean"),
    )
    print(f"\nCPT noise ({TRIALS} trials per level, {len(SITUATIONS) * len(STUDENTS)} decisions per trial)")
    print(summary.round(2).to_string())
    print(f"\nWrote sensitivity_lambda.csv and sensitivity_cpt_noise.csv to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
