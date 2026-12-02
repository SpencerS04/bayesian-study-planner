"""Generate the scenario tables (CSV) and charts (PNG) in results/.

Run from the project root:

    python -m src.results
"""

import warnings

warnings.filterwarnings("ignore", category=FutureWarning, module="pgmpy")

import matplotlib
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from src.config import PROJECT_ROOT  # noqa: E402
from src.decision import ACTIONS  # noqa: E402
from src.inference import PlannerInference  # noqa: E402
from src.scenarios import (  # noqa: E402
    COMPARISON_SITUATION,
    STUDENTS,
    compare_students,
    decision_grid,
    simulate_countdown,
)

RESULTS_DIR = PROJECT_ROOT / "results"

# One fixed color per action, used in every chart (checked for colour-blind
# separation; the two lighter ones always come with a text label).
ACTION_COLORS = {"intense": "#257de0", "light": "#f47230", "rest": "#00b894"}
ACTION_LABELS = {"intense": "Intense (5h)", "light": "Light review (1h)", "rest": "Rest day"}
INK, INK_SECONDARY, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 10,
    "text.color": INK,
    "axes.labelcolor": INK_SECONDARY,
    "axes.edgecolor": AXIS,
    "xtick.color": INK_SECONDARY,
    "ytick.color": INK_SECONDARY,
    "figure.dpi": 150,
})


def _from_top(fig, inches):
    """Figure y-coordinate a fixed distance from the top, whatever the figure height."""
    return 1 - inches / fig.get_figheight()


def _header(fig, title, subtitle):
    """Title, subtitle and action legend stacked above the plot (1.3 inches tall)."""
    fig.text(0.03, _from_top(fig, 0.15), title, fontsize=13, fontweight="bold", va="top")
    fig.text(0.03, _from_top(fig, 0.45), subtitle, fontsize=10, color=INK_SECONDARY, va="top")
    handles = [Patch(color=ACTION_COLORS[a], label=ACTION_LABELS[a]) for a in ACTIONS]
    fig.legend(handles=handles, loc="upper center", ncol=len(ACTIONS), frameon=False,
               bbox_to_anchor=(0.5, _from_top(fig, 0.7)), labelcolor=INK_SECONDARY)
    return _from_top(fig, 1.3)  # top of the plot area


def _difficulty_summary(student_name):
    """Short description of a student's difficulties, e.g. 'hard: Bayes nets'."""
    difficulties = STUDENTS[student_name.lower()].difficulties
    hard = [node.removesuffix("Difficulty") for node, level in difficulties.items() if level == "hard"]
    names = {"Probability": "probability", "BayesNets": "Bayes nets", "DecisionTheory": "decision theory"}
    if not hard:
        return "all concepts easy"
    if len(hard) == len(difficulties):
        return "all concepts hard"
    return "hard: " + ", ".join(names[h] for h in hard)


def _finish(fig, path):
    """Save and close the figure if a path is given, otherwise return it (e.g. for a notebook)."""
    if path is None:
        return fig
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_comparison(table, path=None):
    """Grouped bars: expected utility of each action for each student."""
    fig, ax = plt.subplots(figsize=(8, 4.8))
    students = list(dict.fromkeys(table.student))
    width = 0.26
    for i, action in enumerate(ACTIONS):
        rows = table[table.action == action].set_index("student").loc[students]
        xs = [s + (i - 1) * width for s in range(len(students))]
        ax.bar(xs, rows.expected_utility, width=width - 0.03, color=ACTION_COLORS[action], zorder=2)
        for x, (_, row) in zip(xs, rows.iterrows()):
            if row.chosen:
                ax.annotate(f"{row.expected_utility:.1f}\nchosen", (x, row.expected_utility),
                            xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
                            fontsize=9, fontweight="bold")

    ax.set_xticks(range(len(students)), [f"{s}\n({_difficulty_summary(s)})" for s in students])
    ax.set_ylabel("Expected utility")
    ax.set_ylim(0, table.expected_utility.max() * 1.25)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)

    situation = COMPARISON_SITUATION
    top = _header(fig, "Each student gets a different action",
                  f"Same situation for everyone: {situation['current_stress']} current stress, "
                  f"{situation['days_left']} days until the exam. Only concept difficulty differs.")
    fig.subplots_adjust(top=top, bottom=0.16, left=0.1, right=0.97)
    return _finish(fig, path)


def _action_cells(ax, matrix, row_labels, col_labels, text):
    """Draw a grid of cells filled with each action's colour, with a text label."""
    for r, row in enumerate(matrix):
        for c, action in enumerate(row):
            ax.add_patch(plt.Rectangle((c, r), 1, 1, facecolor=ACTION_COLORS[action],
                                       edgecolor="white", linewidth=2))
            ax.text(c + 0.5, r + 0.5, text(action), ha="center", va="center",
                    color="white", fontsize=9, fontweight="bold")
    ax.set_xlim(0, len(col_labels))
    ax.set_ylim(len(row_labels), 0)
    ax.set_xticks([c + 0.5 for c in range(len(col_labels))], col_labels)
    ax.set_yticks([r + 0.5 for r in range(len(row_labels))], row_labels)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)


def plot_decision_grid(grid, path=None):
    """Best action for each student and situation."""
    days = ["few", "some", "many"]
    rows, labels = [], []
    for student in dict.fromkeys(grid.student):
        for stress in ("low", "high"):
            sub = grid[(grid.student == student) & (grid.current_stress == stress)].set_index("days_remaining")
            rows.append([sub.loc[d, "best_action"] for d in days])
            labels.append(f"{student}, {stress} stress")

    fig, ax = plt.subplots(figsize=(7, 4.6))
    _action_cells(ax, rows, labels, ["1–3 days left", "4–7 days left", "8+ days left"],
                  text=lambda a: ACTION_LABELS[a])
    ax.xaxis.set_ticks_position("top")
    top = _header(fig, "Chosen action by student and situation",
                  "The planner only schedules intense blocks for struggling students close to the exam.")
    fig.subplots_adjust(top=top - 0.06, bottom=0.04, left=0.26, right=0.97)  # room for the day labels
    return _finish(fig, path)


def plot_countdown(plans, path=None):
    """Day-by-day plan for each student over the last two weeks before the exam."""
    days = list(plans[0].days_left)
    rows = [list(plan.action) for plan in plans]
    labels = [plan.student.iloc[0] for plan in plans]

    fig, ax = plt.subplots(figsize=(9, 3.6))
    _action_cells(ax, rows, labels, [str(d) for d in days], text=lambda a: a[0].upper())
    ax.set_xlabel("Days until the exam")
    top = _header(fig, "Two-week schedule leading up to the exam",
                  "Every student starts highly stressed. The plan is re-run each day as stress and days left change.")
    fig.subplots_adjust(top=top, bottom=0.16, left=0.12, right=0.98)
    return _finish(fig, path)


def main():
    matplotlib.use("Agg")  # only writing files, no windows
    RESULTS_DIR.mkdir(exist_ok=True)
    planner = PlannerInference()

    comparison = compare_students(**COMPARISON_SITUATION, planner=planner)
    grid = decision_grid(planner)
    plans = [simulate_countdown(key, days_before_exam=14, initial_stress="high", planner=planner)
             for key in STUDENTS]

    comparison.round(4).to_csv(RESULTS_DIR / "student_comparison.csv", index=False)
    grid.round(4).to_csv(RESULTS_DIR / "decision_grid.csv", index=False)
    for plan in plans:
        name = plan.student.iloc[0].lower()
        plan.round(4).to_csv(RESULTS_DIR / f"countdown_{name}.csv", index=False)

    plot_comparison(comparison, RESULTS_DIR / "student_comparison.png")
    plot_decision_grid(grid, RESULTS_DIR / "decision_grid.png")
    plot_countdown(plans, RESULTS_DIR / "countdown.png")

    chosen = comparison[comparison.chosen]
    print("Head-to-head (" + ", ".join(f"{k}={v}" for k, v in COMPARISON_SITUATION.items()) + "):")
    for row in chosen.itertuples():
        print(f"  {row.student:<11} -> {row.action:<8} (EU {row.expected_utility:.1f})")
    print(f"Wrote tables and charts to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
