import random

import pytest

import src.model as model_module
from scripts.sensitivity_analysis import cpt_noise_study, decision_grid, perturbed_tables
from src.inference import PlannerInference


def test_perturbed_tables_are_valid_distributions():
    tables = perturbed_tables(model_module.TABLES, 0.1, random.Random(0))
    for variable, table in tables.items():
        assert table.keys() == model_module.TABLES[variable].keys()
        for row in table.values():
            assert sum(row) == pytest.approx(1.0)
            assert min(row) > 0


def test_noise_study_restores_the_original_tables(monkeypatch):
    monkeypatch.setattr("scripts.sensitivity_analysis.TRIALS", 1)
    monkeypatch.setattr("scripts.sensitivity_analysis.NOISE_LEVELS", (0.05,))
    before = {v: dict(t) for v, t in model_module.TABLES.items()}
    result = cpt_noise_study(decision_grid(PlannerInference()))
    assert len(result) == 1
    assert model_module.TABLES == before

