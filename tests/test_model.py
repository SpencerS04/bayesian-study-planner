"""Checks that the network is well formed and its CPTs behave as documented."""
import pytest
from pgmpy.inference import VariableElimination

from src.model import CONCEPT_NODES, PARENTS, STATES, TABLES, build_model


@pytest.fixture(scope="module")
def model():
    return build_model()


def test_network_has_ten_variables(model):
    assert set(model.nodes()) == set(STATES)
    assert len(model.nodes()) == 10


def test_every_table_covers_all_parent_combinations():
    for variable, parents in PARENTS.items():
        expected = 1
        for parent in parents:
            expected *= len(STATES[parent])
        assert len(TABLES[variable]) == expected, variable


def test_every_table_row_sums_to_one():
    for variable, table in TABLES.items():
        for combo, dist in table.items():
            assert len(dist) == len(STATES[variable])
            assert sum(dist) == pytest.approx(1.0), (variable, combo)


def test_cpd_columns_match_table_entries(model):
    """Guard against the column ordering in _conditional_cpd being wrong."""
    cpd = model.get_cpds("Stress")
    value = cpd.get_value(Stress="high", CurrentStress="high", StudyAction="intense", DaysRemaining="few")
    assert value == pytest.approx(TABLES["Stress"][("high", "intense", "few")][2])


def test_more_hard_concepts_means_lower_mastery(model):
    ve = VariableElimination(model)

    def p_low_mastery(n_hard):
        evidence = {node: ("hard" if i < n_hard else "easy") for i, node in enumerate(CONCEPT_NODES)}
        return ve.query(["Mastery"], evidence=evidence, show_progress=False).get_value(Mastery="low")

    probs = [p_low_mastery(n) for n in range(4)]
    assert probs == sorted(probs)


@pytest.mark.parametrize("days", STATES["DaysRemaining"])
@pytest.mark.parametrize("mastery", STATES["Mastery"])
def test_more_study_means_better_preparedness(model, mastery, days):
    cpd = model.get_cpds("Preparedness")
    p = {a: cpd.get_value(Preparedness="high", Mastery=mastery, StudyAction=a, DaysRemaining=days)
         for a in STATES["StudyAction"]}
    assert p["intense"] > p["light"] > p["rest"]


@pytest.mark.parametrize("days", STATES["DaysRemaining"])
@pytest.mark.parametrize("current", STATES["CurrentStress"])
def test_more_study_means_more_stress(model, current, days):
    cpd = model.get_cpds("Stress")
    p = {a: cpd.get_value(Stress="high", CurrentStress=current, StudyAction=a, DaysRemaining=days)
         for a in STATES["StudyAction"]}
    assert p["intense"] > p["light"] >= p["rest"]
