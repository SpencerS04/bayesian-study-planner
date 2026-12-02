"""Draw the Bayesian network as an image for the report and slides.

Run from the project root:

    python -m src.diagram

The edges and states are read from src/model.py, so the picture always matches
the model.
"""

import warnings

warnings.filterwarnings("ignore", category=FutureWarning, module="pgmpy")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from src.config import PROJECT_ROOT  # noqa: E402
from src.inference import ACTION_VARIABLE, EVIDENCE_VARIABLES, QUERY_VARIABLES  # noqa: E402
from src.model import PARENTS, STATES  # noqa: E402

OUTPUT_PATH = PROJECT_ROOT / "docs" / "network_diagram.png"

# Hand-placed (x, y) positions, laid out top to bottom in the order evidence flows.
POSITIONS = {
    "ProbabilityDifficulty": (0.0, 4.0),
    "BayesNetsDifficulty": (3.0, 4.0),
    "DecisionTheoryDifficulty": (6.0, 4.0),
    "Mastery": (3.0, 2.8),
    "StudyAction": (6.4, 2.8),
    "DaysRemaining": (9.2, 2.8),
    "CurrentStress": (12.0, 2.8),
    "Preparedness": (4.2, 1.5),
    "Stress": (10.0, 1.5),
    "ExamSuccess": (7.1, 0.3),
}

ROLE_STYLE = {
    "evidence": ("Evidence (observed)", "#257de0", "white"),
    "hidden": ("Hidden (summed out)", "#f47230", "white"),
    "decision": ("Decision (set to each action)", "#00b894", "white"),
    "query": ("Query", "#f2a600", "#0b0b0b"),
}
INK_SECONDARY, EDGE_COLOR = "#666666", "#8a8a8a"


def role_of(variable):
    if variable in EVIDENCE_VARIABLES:
        return "evidence"
    if variable == ACTION_VARIABLE:
        return "decision"
    if variable in QUERY_VARIABLES:
        return "query"
    return "hidden"


def draw(path=OUTPUT_PATH):
    assert set(POSITIONS) == set(STATES), "every variable needs a position"
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]

    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=150)
    ax.set_xlim(-1.6, 13.6)
    ax.set_ylim(-0.4, 4.9)
    ax.axis("off")

    boxes = {}
    for variable, (x, y) in POSITIONS.items():
        _, fill, ink = ROLE_STYLE[role_of(variable)]
        boxstyle = "square,pad=0.55" if role_of(variable) == "decision" else "round,pad=0.55,rounding_size=0.6"
        label = f"$\\bf{{{variable}}}$\n" + " / ".join(STATES[variable])
        boxes[variable] = ax.text(x, y, label, ha="center", va="center", fontsize=9.5, color=ink,
                                  linespacing=1.5, bbox=dict(boxstyle=boxstyle, fc=fill, ec="white", lw=2))

    fig.canvas.draw()  # box sizes are needed so arrows stop at the box edges
    for child, parents in PARENTS.items():
        for parent in parents:
            ax.annotate("", xy=POSITIONS[child], xytext=POSITIONS[parent],
                        arrowprops=dict(arrowstyle="-|>,head_length=0.6,head_width=0.3", color=EDGE_COLOR,
                                        lw=1.5, shrinkA=2, shrinkB=2,
                                        patchA=boxes[parent].get_bbox_patch(),
                                        patchB=boxes[child].get_bbox_patch()))

    handles = [Patch(color=fill, label=name) for name, fill, _ in ROLE_STYLE.values()]
    ax.legend(handles=handles, loc="lower left", frameon=False, fontsize=9.5, labelcolor=INK_SECONDARY)
    fig.text(0.02, 0.97, "Bayesian study planner network", fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 0.925, "10 variables. Each box lists the variable's states.",
             fontsize=10, color=INK_SECONDARY, va="top")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.01)
    fig.savefig(path)
    plt.close(fig)
    return path


if __name__ == "__main__":
    print(f"Wrote {draw()}")
