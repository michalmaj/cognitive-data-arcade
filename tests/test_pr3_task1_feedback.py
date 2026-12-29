"""Tests for PR3 Task 1: per-decision visual feedback (Semantic Space, in place since batch 6)."""

from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame


def _submitted():
    from cognitive_data_arcade.games.semantic_space.missions import build_session
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

    pygame.init()
    missions = build_session()
    scene = PhaseMissionScene(missions, round_idx=0, session_score=0, round_results=[])
    scene._selected = set(missions[0].answers)
    scene._submit()
    return scene


def test_submit_shows_feedback_in_place() -> None:
    """After submit, the same scene shows the result: it is revealed, not done."""
    scene = _submitted()
    assert scene._revealed
    assert not scene.is_done()
    assert scene._round_result == {"type": "neighbors", "correct": True, "score": 30}


def test_feedback_waits_for_dalej() -> None:
    """No timer: the reveal stays until the student moves on."""
    scene = _submitted()
    scene.update(60_000)
    assert not scene.is_done()
    scene._advance()
    assert scene.is_done()
    assert scene.next_scene() is not None
