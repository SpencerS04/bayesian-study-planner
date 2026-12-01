"""Bayes net structure and handcrafted CPTs for the study planner.

See docs/model_design.md for the variables and structure, and
docs/cpt_explanations.md for the reasoning behind every number below.
"""

from itertools import product

from pgmpy.factors.discrete import TabularCPD
from pgmpy.models import DiscreteBayesianNetwork

# ---------------------------------------------------------------------------
# Variables and states
# ---------------------------------------------------------------------------

CONCEPTS = ["Probability", "BayesNets", "DecisionTheory"]
CONCEPT_NODES = [f"{concept}Difficulty" for concept in CONCEPTS]

STATES = {
    **{node: ["easy", "hard"] for node in CONCEPT_NODES},
    "Mastery": ["low", "medium", "high"],
    "CurrentStress": ["low", "high"],
    "DaysRemaining": ["few", "some", "many"],
    "StudyAction": ["intense", "light", "rest"],
    "Preparedness": ["low", "high"],
    "Stress": ["low", "medium", "high"],
    "ExamSuccess": ["fail", "pass"],
}

# Parents of each non-root node, in the order used by its table's keys.
PARENTS = {
    "Mastery": CONCEPT_NODES,
    "Preparedness": ["Mastery", "StudyAction", "DaysRemaining"],
    "Stress": ["CurrentStress", "StudyAction", "DaysRemaining"],
    "ExamSuccess": ["Preparedness", "Stress"],
}

# ---------------------------------------------------------------------------
# Root priors: P(variable), in the same order as STATES[variable]
# ---------------------------------------------------------------------------

PRIORS = {
    # Probability is the most familiar topic, Bayes nets the least.
    "ProbabilityDifficulty": [0.7, 0.3],
    "BayesNetsDifficulty": [0.5, 0.5],
    "DecisionTheoryDifficulty": [0.6, 0.4],
    "CurrentStress": [0.6, 0.4],
    # Always observed in practice (computed from the exam date).
    "DaysRemaining": [1 / 3, 1 / 3, 1 / 3],
    # Decision node: always set as evidence, so this prior never matters.
    "StudyAction": [1 / 3, 1 / 3, 1 / 3],
}

# ---------------------------------------------------------------------------
# Conditional tables: tuple of parent states -> P(child states)
# ---------------------------------------------------------------------------

# P(Mastery | ProbabilityDifficulty, BayesNetsDifficulty, DecisionTheoryDifficulty)
#                               low   medium high
MASTERY_TABLE = {
    ("easy", "easy", "easy"): [0.05, 0.20, 0.75],
    ("easy", "easy", "hard"): [0.15, 0.45, 0.40],
    ("easy", "hard", "easy"): [0.20, 0.45, 0.35],
    ("hard", "easy", "easy"): [0.25, 0.45, 0.30],
    ("easy", "hard", "hard"): [0.45, 0.40, 0.15],
    ("hard", "easy", "hard"): [0.50, 0.37, 0.13],
    ("hard", "hard", "easy"): [0.55, 0.35, 0.10],
    ("hard", "hard", "hard"): [0.80, 0.17, 0.03],
}

# P(Preparedness = high | Mastery, StudyAction, DaysRemaining).
# P(Preparedness = low) is the complement.
#   Mastery     Action       few   some  many
_PREPAREDNESS_HIGH = {
    ("low",    "intense"): (0.55, 0.58, 0.60),
    ("low",    "light"):   (0.25, 0.40, 0.50),
    ("low",    "rest"):    (0.08, 0.25, 0.42),
    ("medium", "intense"): (0.80, 0.82, 0.84),
    ("medium", "light"):   (0.62, 0.72, 0.78),
    ("medium", "rest"):    (0.35, 0.58, 0.72),
    ("high",   "intense"): (0.93, 0.94, 0.95),
    ("high",   "light"):   (0.90, 0.92, 0.94),
    ("high",   "rest"):    (0.82, 0.88, 0.92),
}
PREPAREDNESS_TABLE = {
    (mastery, action, days): [1 - p_high, p_high]
    for (mastery, action), row in _PREPAREDNESS_HIGH.items()
    for days, p_high in zip(STATES["DaysRemaining"], row)
}

# P(Stress | CurrentStress, StudyAction, DaysRemaining)
#                                    low   medium high
STRESS_TABLE = {
    ("low",  "intense", "few"):  [0.15, 0.45, 0.40],
    ("low",  "intense", "some"): [0.25, 0.50, 0.25],
    ("low",  "intense", "many"): [0.35, 0.45, 0.20],
    ("low",  "light",   "few"):  [0.45, 0.40, 0.15],
    ("low",  "light",   "some"): [0.60, 0.32, 0.08],
    ("low",  "light",   "many"): [0.70, 0.25, 0.05],
    ("low",  "rest",    "few"):  [0.60, 0.30, 0.10],
    ("low",  "rest",    "some"): [0.70, 0.25, 0.05],
    ("low",  "rest",    "many"): [0.78, 0.18, 0.04],
    ("high", "intense", "few"):  [0.03, 0.27, 0.70],
    ("high", "intense", "some"): [0.05, 0.35, 0.60],
    ("high", "intense", "many"): [0.10, 0.40, 0.50],
    ("high", "light",   "few"):  [0.15, 0.45, 0.40],
    ("high", "light",   "some"): [0.25, 0.50, 0.25],
    ("high", "light",   "many"): [0.35, 0.45, 0.20],
    ("high", "rest",    "few"):  [0.30, 0.45, 0.25],
    ("high", "rest",    "some"): [0.45, 0.40, 0.15],
    ("high", "rest",    "many"): [0.55, 0.35, 0.10],
}

# P(ExamSuccess | Preparedness, Stress)
#                          fail  pass
EXAM_SUCCESS_TABLE = {
    ("low",  "low"):    [0.70, 0.30],
    ("low",  "medium"): [0.75, 0.25],
    ("low",  "high"):   [0.85, 0.15],
    ("high", "low"):    [0.05, 0.95],
    ("high", "medium"): [0.10, 0.90],
    ("high", "high"):   [0.22, 0.78],
}

TABLES = {
    "Mastery": MASTERY_TABLE,
    "Preparedness": PREPAREDNESS_TABLE,
    "Stress": STRESS_TABLE,
    "ExamSuccess": EXAM_SUCCESS_TABLE,
}

# ---------------------------------------------------------------------------
# Building the network
# ---------------------------------------------------------------------------


def _root_cpd(variable):
    return TabularCPD(
        variable=variable,
        variable_card=len(STATES[variable]),
        values=[[p] for p in PRIORS[variable]],
        state_names={variable: STATES[variable]},
    )


def _conditional_cpd(variable):
    """Turn a {parent states: distribution} table into a pgmpy TabularCPD.

    pgmpy expects one column per parent combination, ordered with the first
    parent changing slowest, which is exactly the order itertools.product gives.
    """
    parents = PARENTS[variable]
    table = TABLES[variable]
    columns = [table[combo] for combo in product(*(STATES[p] for p in parents))]
    values = [list(row) for row in zip(*columns)]  # transpose: rows = child states
    return TabularCPD(
        variable=variable,
        variable_card=len(STATES[variable]),
        values=values,
        evidence=parents,
        evidence_card=[len(STATES[p]) for p in parents],
        state_names={v: STATES[v] for v in [variable, *parents]},
    )


def build_model():
    """Return the validated study-planner Bayesian network."""
    edges = [(parent, child) for child, parents in PARENTS.items() for parent in parents]
    model = DiscreteBayesianNetwork(edges)
    model.add_cpds(*(_root_cpd(v) for v in PRIORS), *(_conditional_cpd(v) for v in PARENTS))
    model.check_model()
    return model
