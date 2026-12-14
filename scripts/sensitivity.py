"""Sensitivity analysis for the report discussion.

Two experiments:
1. Change the stress weight (lambda) in the utility function and see at what
   point each student's chosen action changes.
2. Add random noise to the handcrafted CPTs and see how many of the decisions
   in the decision grid change.

Run from the project root (takes about 10-20 seconds):

    python -m scripts.sensitivity

Writes results/sensitivity_lambda.csv, results/sensitivity_lambda.png and
results/sensitivity_noise.csv.
"""

import warnings

warnings.filterwarnings("ignore", category=FutureWarning, module="pgmpy")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import PROJECT_ROOT
from src.decision import decide
from src.inference import PlannerInference
from src.model import PARENTS, build_model
from src.scenarios import COMPARISON_SITUATION, EXAMPLE_DAYS, STUDENTS, student_evidence

RESULTS_DIR = PROJECT_ROOT / "results"

# lambda values to try: 0, 0.05, 0.1, ... 4.0
LAMBDAS = [round(x * 0.05, 2) for x in range(0, 81)]

NOISE_LEVELS = [0.02, 0.05, 0.10]
TRIALS = 50


def lambda_sweep(planner, current_stress="high", days_left=2):
    """Best action for each student for every lambda in LAMBDAS."""
    rows = []
    for key in STUDENTS:
        evidence = student_evidence(key, current_stress, days_left)
        for lam in LAMBDAS:
            decision = decide(evidence, planner, stress_weight=lam)
            rows.append({"student": key, "stress_weight": lam, "best_action": decision.best_action})
    return pd.DataFrame(rows)


def switch_points(sweep):
    """The lambda values where each student's action changes."""
    points = []
    for student in sweep.student.unique():
        sub = sweep[sweep.student == student]
        previous = None
        for row in sub.itertuples():
            if row.best_action != previous:
                points.append({"student": student, "from_lambda": row.stress_weight, "action": row.best_action})
                previous = row.best_action
    return pd.DataFrame(points)


def noisy_model(noise, rng):
    """Copy of the network where every conditional CPT gets uniform noise in [-noise, +noise].

    Each column is clipped so nothing is negative and then normalized so it
    still sums to 1. The root priors are left alone (they are either evidence
    or the decision node, so they don't really matter for the decisions).
    """
    model = build_model()
    for variable in PARENTS:
        cpd = model.get_cpds(variable)
        values = cpd.get_values()  # 2D: rows = child states, columns = parent combos
        values = values + rng.uniform(-noise, noise, size=values.shape)
        values = np.clip(values, 0.001, None)
        values = values / values.sum(axis=0)
        cpd.values = values.reshape(cpd.cardinality)
    model.check_model()
    return model


def grid_decisions(planner):
    """Best action for each student / current stress / days left (the same 18 cases as the decision grid)."""
    decisions = {}
    for key in STUDENTS:
        for stress in ["low", "high"]:
            for days_state, days in EXAMPLE_DAYS.items():
                d = decide(student_evidence(key, stress, days), planner)
                decisions[(key, stress, days_state)] = d.best_action
    return decisions


def noise_experiment(seed=329):
    rng = np.random.default_rng(seed)
    original = grid_decisions(PlannerInference())
    rows = []
    for noise in NOISE_LEVELS:
        for trial in range(TRIALS):
            planner = PlannerInference(noisy_model(noise, rng))
            new = grid_decisions(planner)
            changed = [k for k in original if new[k] != original[k]]

            # in the head to head comparison do the 3 students still get 3 different actions?
            stress, days = COMPARISON_SITUATION["current_stress"], COMPARISON_SITUATION["days_left"]
            days_state = [s for s, d in EXAMPLE_DAYS.items() if d == days][0]
            comparison_actions = {new[(key, stress, days_state)] for key in STUDENTS}

            rows.append({
                "noise": noise,
                "trial": trial,
                "decisions_changed": len(changed),
                "students_still_differ": len(comparison_actions) == 3,
                "changed_cases": ";".join("/".join(k) for k in changed),
            })
    return pd.DataFrame(rows)


def plot_sweep(sweep, path):
    action_y = {"rest": 0, "light": 1, "intense": 2}
    fig, ax = plt.subplots(figsize=(7, 3.5))
    for student in sweep.student.unique():
        sub = sweep[sweep.student == student]
        ax.step(sub.stress_weight, [action_y[a] for a in sub.best_action], where="post", label=student, linewidth=2)
    ax.axvline(1.0, color="gray", linestyle="--", linewidth=1)
    ax.text(1.02, 2.15, "default (1.0)", color="gray", fontsize=8)
    ax.set_yticks([0, 1, 2], ["rest", "light", "intense"])
    ax.set_ylim(-0.3, 2.4)
    ax.set_xlabel("stress weight (lambda)")
    ax.set_ylabel("chosen action")
    ax.set_title("Chosen action vs stress weight (high stress, exam in 2 days)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    planner = PlannerInference()

    sweep = lambda_sweep(planner, **COMPARISON_SITUATION)
    points = switch_points(sweep)
    points.to_csv(RESULTS_DIR / "sensitivity_lambda.csv", index=False)
    plot_sweep(sweep, RESULTS_DIR / "sensitivity_lambda.png")
    print("Where each student's action changes (high stress, 2 days left):")
    print(points.to_string(index=False))

    noise = noise_experiment()
    noise.to_csv(RESULTS_DIR / "sensitivity_noise.csv", index=False)
    print("\nCPT noise (18 decisions per trial, %d trials each):" % TRIALS)
    summary = noise.groupby("noise").agg(
        avg_changed=("decisions_changed", "mean"),
        max_changed=("decisions_changed", "max"),
        trials_no_change=("decisions_changed", lambda x: (x == 0).mean()),
        students_still_differ=("students_still_differ", "mean"),
    )
    print(summary.round(2).to_string())

    # which cases flip the most often
    counts = {}
    for cases in noise.changed_cases:
        if cases:
            for case in cases.split(";"):
                counts[case] = counts.get(case, 0) + 1
    print("\nCases that flipped most often:")
    for case, n in sorted(counts.items(), key=lambda x: -x[1])[:6]:
        print(f"  {case}: {n} of {len(noise)} trials")


if __name__ == "__main__":
    main()
