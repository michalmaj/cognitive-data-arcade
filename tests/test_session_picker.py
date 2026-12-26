import csv
import time
from pathlib import Path

import pygame

from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.analysis_scene import AnalysisScene
from cognitive_data_arcade.ui.session_picker import SessionPickerScene

_ROWS = [
    {
        "participant_id": "p1",
        "session_id": "s1",
        "trial_id": 1,
        "task_name": "reaction_time",
        "condition": "simple",
        "stimulus": "circle",
        "expected_response": "space",
        "actual_response": "space",
        "correct": "True",
        "reaction_time_ms": "200.0",
        "timestamp": "2026-05-26T10:00:00+00:00",
        "distractor_count": "3",
    },
    {
        "participant_id": "p1",
        "session_id": "s1",
        "trial_id": 2,
        "task_name": "reaction_time",
        "condition": "simple",
        "stimulus": "circle",
        "expected_response": "space",
        "actual_response": "space",
        "correct": "True",
        "reaction_time_ms": "300.0",
        "timestamp": "2026-05-26T10:00:01+00:00",
        "distractor_count": "3",
    },
]


def _write_session_csv(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(_ROWS[0].keys()))
        writer.writeheader()
        writer.writerows(_ROWS)


def _make_picker(sessions_dir: Path, tmp_path: Path) -> SessionPickerScene:
    pm = ProfileManager(tmp_path / "profile.json")
    pm.load()
    return SessionPickerScene(
        sessions_dir=sessions_dir,
        strings=EN,
        profile_manager=pm,
    )


def test_picker_lists_sessions(tmp_path: Path) -> None:
    sessions_dir = tmp_path / "rt"
    for name in ("s1.csv", "s2.csv", "s3.csv"):
        _write_session_csv(sessions_dir / name)
        time.sleep(0.01)  # ensure distinct mtimes
    picker = _make_picker(sessions_dir, tmp_path)
    assert len(picker._sessions) == 3


def test_picker_empty_dir(tmp_path: Path) -> None:
    sessions_dir = tmp_path / "rt"
    sessions_dir.mkdir()
    picker = _make_picker(sessions_dir, tmp_path)
    assert picker._sessions == []
    assert not picker.is_done()


def test_enter_on_session_sets_done(tmp_path: Path) -> None:
    sessions_dir = tmp_path / "rt"
    _write_session_csv(sessions_dir / "s1.csv")
    picker = _make_picker(sessions_dir, tmp_path)
    enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode="\r")
    picker.handle_event(enter)
    assert picker.is_done()
    assert isinstance(picker.next_scene(), AnalysisScene)


_DOWN = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN, mod=0, unicode="")


def _many_sessions(tmp_path: Path, n: int = 13) -> SessionPickerScene:
    sd = tmp_path / "rt"
    for i in range(n):
        _write_session_csv(sd / f"s{i:02d}.csv")
    return _make_picker(sd, tmp_path)


def test_selected_row_stays_visible_with_many_sessions(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.session_list import LIST_BOTTOM, LIST_TOP, row_rect

    pygame.init()
    picker = _many_sessions(tmp_path)
    for _ in range(12):
        picker.handle_event(_DOWN)
    picker.draw(pygame.Surface((1024, 768)))
    assert picker._selected == 12
    r = row_rect(picker._selected - picker._first)
    assert r.top >= LIST_TOP and r.bottom <= LIST_BOTTOM


def test_click_hits_the_drawn_row_after_scrolling(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.session_list import capacity, row_rect

    pygame.init()
    picker = _many_sessions(tmp_path)
    for _ in range(12):
        picker.handle_event(_DOWN)
    picker.draw(pygame.Surface((1024, 768)))
    picker.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=row_rect(0).center)
    )
    assert picker._selected == 13 - capacity()
    assert isinstance(picker.next_scene(), AnalysisScene)


def test_picker_columns_and_title_are_polish(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine.i18n import PL
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        pm = ProfileManager(tmp_path / "profile.json")
        sd = tmp_path / "rt"
        _write_session_csv(sd / "s00.csv")
        picker = SessionPickerScene(sessions_dir=sd, strings=PL, profile_manager=pm)
        canvas = TracingCanvas(CANVAS_SIZE)
        picker.draw(canvas)
    texts = {b.text for b in canvas.blits}
    assert {"Wybierz sesję", "DATA", "ŚR. CZAS", "DOKŁADNOŚĆ", "ROZKŁAD", "250 ms"} <= texts


_ESC = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode="\x1b")


def test_closing_the_analysis_returns_to_a_live_picker(tmp_path: Path) -> None:
    sessions_dir = tmp_path / "rt"
    _write_session_csv(sessions_dir / "s1.csv")
    picker = _make_picker(sessions_dir, tmp_path)
    enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode="\r")
    picker.handle_event(enter)
    analysis = picker.next_scene()
    analysis.handle_event(_ESC)
    assert analysis.next_scene() is picker
    # The game loop would bounce straight back to the analysis if the picker stayed done.
    assert not picker.is_done()
    picker.handle_event(enter)
    assert isinstance(picker.next_scene(), AnalysisScene)
