"""Tests for the full pipeline (src/main.py), using the fake Calendar service."""
from datetime import date

import pytest

from src import main as pipeline
from src.inference import PlannerInference
from tests.fakes import FakeService

DAY = date(2026, 12, 3)
STRUGGLING = {"probability": "hard", "bayes_nets": "hard", "decision_theory": "hard"}


@pytest.fixture(scope="module")
def planner():
    return PlannerInference()


def test_build_evidence_maps_cli_names_to_nodes():
    evidence = pipeline.build_evidence(2, "low", **STRUGGLING)
    assert evidence == {
        "DaysRemaining": "few",
        "CurrentStress": "low",
        "ProbabilityDifficulty": "hard",
        "BayesNetsDifficulty": "hard",
        "DecisionTheoryDifficulty": "hard",
    }


def test_build_evidence_leaves_out_unknowns():
    assert pipeline.build_evidence(10, None, probability=None, bayes_nets="easy") == {
        "DaysRemaining": "many",
        "BayesNetsDifficulty": "easy",
    }


def test_dry_run_does_not_schedule(planner):
    decision, event = pipeline.run(pipeline.build_evidence(2, "low", **STRUGGLING), DAY, planner=planner)
    assert decision.best_action == "intense"
    assert event is None


def test_run_schedules_the_best_action_with_the_eu_table(planner):
    service = FakeService()
    decision, event = pipeline.run(
        pipeline.build_evidence(2, "low", **STRUGGLING), DAY, service=service, calendar_id="cal", planner=planner
    )
    stored = service.store[event["id"]]
    assert stored["extendedProperties"]["private"]["action"] == decision.best_action == "intense"
    assert decision.summary() in stored["description"]


def test_rerunning_replaces_the_days_plan(planner):
    service = FakeService()
    stressed = pipeline.build_evidence(20, "high", probability="easy", bayes_nets="easy", decision_theory="easy")
    pipeline.run(pipeline.build_evidence(2, "low", **STRUGGLING), DAY, service=service, calendar_id="cal", planner=planner)
    pipeline.run(stressed, DAY, service=service, calendar_id="cal", planner=planner)
    actions = [e["extendedProperties"]["private"]["action"] for e in service.store.values()]
    assert actions == ["rest"]


def test_days_are_counted_from_the_planned_date():
    args = pipeline.parse_args(["--exam-date", "2026-12-10", "--date", "2026-12-03"])
    assert args.days == 7


def test_exam_in_the_past_is_an_error():
    with pytest.raises(SystemExit):
        pipeline.parse_args(["--exam-date", "2026-12-01", "--date", "2026-12-03"])


def test_exam_date_or_days_is_required():
    with pytest.raises(SystemExit):
        pipeline.parse_args([])


def test_main_dry_run_prints_the_decision(capsys):
    pipeline.main(["--days", "2", "--probability", "hard", "--bayes-nets", "hard",
                   "--decision-theory", "hard", "--stress", "low", "--dry-run"])
    out = capsys.readouterr().out
    assert "intense study block" in out
    assert "calendar not changed" in out


def test_main_uses_the_calendar_when_not_a_dry_run(monkeypatch, capsys):
    service = FakeService()
    monkeypatch.setattr(pipeline, "get_service", lambda: service)
    monkeypatch.setattr(pipeline, "get_calendar_id", lambda: "cal")
    pipeline.main(["--days", "20", "--stress", "high", "--date", "2026-12-03"])
    assert len(service.store) == 1
    assert "Added to calendar" in capsys.readouterr().out


def test_student_flag_fills_in_difficulties(capsys):
    pipeline.main(["--days", "2", "--student", "advanced", "--stress", "high", "--dry-run"])
    out = capsys.readouterr().out
    assert "BayesNetsDifficulty=easy" in out
    assert "rest day" in out


def test_individual_flags_override_the_student_profile(capsys):
    pipeline.main(["--days", "2", "--student", "advanced", "--bayes-nets", "hard", "--dry-run"])
    out = capsys.readouterr().out
    assert "BayesNetsDifficulty=hard" in out and "ProbabilityDifficulty=easy" in out
