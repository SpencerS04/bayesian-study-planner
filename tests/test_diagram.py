"""Smoke test for the network diagram script."""
from src.diagram import POSITIONS, draw, role_of
from src.model import STATES


def test_every_variable_has_a_position():
    assert set(POSITIONS) == set(STATES)


def test_roles_match_the_inference_task():
    assert role_of("StudyAction") == "decision"
    assert role_of("ExamSuccess") == role_of("Stress") == "query"
    assert role_of("Mastery") == role_of("Preparedness") == "hidden"
    assert role_of("DaysRemaining") == "evidence"


def test_draw_writes_a_png(tmp_path):
    path = draw(tmp_path / "diagram.png")
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
