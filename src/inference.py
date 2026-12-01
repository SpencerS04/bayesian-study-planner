"""Inference task: P(ExamSuccess, Stress | student evidence, StudyAction).

See docs/inference_task.md for why these are the query variables and how the
decision layer will use the result.
"""

from pgmpy.inference import VariableElimination

from src.model import CONCEPT_NODES, STATES, build_model

QUERY_VARIABLES = ["ExamSuccess", "Stress"]
ACTION_VARIABLE = "StudyAction"
EVIDENCE_VARIABLES = [*CONCEPT_NODES, "CurrentStress", "DaysRemaining"]


def days_to_state(days):
    """Map a whole number of days until the exam to a DaysRemaining state."""
    if days < 0:
        raise ValueError(f"The exam is already over ({days} days remaining).")
    if days <= 3:
        return "few"
    if days <= 7:
        return "some"
    return "many"


def validate_evidence(evidence):
    """Raise ValueError if evidence names an unknown variable or state.

    Only the observable inputs (concept difficulties, current stress, days
    remaining) are accepted. The action is passed separately, and the hidden
    and query variables are never observed.
    """
    for variable, state in evidence.items():
        if variable not in EVIDENCE_VARIABLES:
            raise ValueError(
                f"{variable!r} is not an evidence variable; expected one of {EVIDENCE_VARIABLES}."
            )
        if state not in STATES[variable]:
            raise ValueError(f"{state!r} is not a state of {variable}; expected one of {STATES[variable]}.")


class PlannerInference:
    """Runs the planner's queries with pgmpy's Variable Elimination."""

    def __init__(self, model=None):
        self.model = model if model is not None else build_model()
        self.engine = VariableElimination(self.model)

    def _evidence_with_action(self, evidence, action):
        validate_evidence(evidence)
        if action not in STATES[ACTION_VARIABLE]:
            raise ValueError(f"{action!r} is not an action; expected one of {STATES[ACTION_VARIABLE]}.")
        return {**evidence, ACTION_VARIABLE: action}

    def outcome_distribution(self, evidence, action):
        """Joint P(ExamSuccess, Stress | evidence, StudyAction = action).

        Returns a dict mapping (exam_success_state, stress_state) to probability.
        This is what the utility function is evaluated against.
        """
        factor = self.engine.query(
            QUERY_VARIABLES,
            evidence=self._evidence_with_action(evidence, action),
            joint=True,
            show_progress=False,
        )
        return {
            (exam, stress): float(factor.get_value(ExamSuccess=exam, Stress=stress))
            for exam in STATES["ExamSuccess"]
            for stress in STATES["Stress"]
        }

    def marginals(self, evidence, action, variables=None):
        """Marginal distribution of each variable (default: the query variables).

        Returns {variable: {state: probability}}. Useful for reporting, e.g.
        "P(pass) = 0.71, P(high stress) = 0.18 if we schedule a light review".
        """
        variables = variables or QUERY_VARIABLES
        factors = self.engine.query(
            variables,
            evidence=self._evidence_with_action(evidence, action),
            joint=False,
            show_progress=False,
        )
        return {
            var: {state: float(factors[var].get_value(**{var: state})) for state in STATES[var]}
            for var in variables
        }

    def outcomes_for_all_actions(self, evidence):
        """outcome_distribution for every action, keyed by action name."""
        return {action: self.outcome_distribution(evidence, action) for action in STATES[ACTION_VARIABLE]}
