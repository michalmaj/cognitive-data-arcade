# tests/test_dashboard_scene.py
from __future__ import annotations

import pygame
import pytest

from cognitive_data_arcade.engine import fonts as _fonts_module
from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.games.cognitive_dashboard.dashboard_scene import CognitiveDashboardScene
from cognitive_data_arcade.games.cognitive_dashboard.session import DashboardSession, TaskResult
from cognitive_data_arcade.profile.manager import ProfileManager


@pytest.fixture(autouse=True)
def pg() -> None:
    pygame.init()
    _fonts_module._cache.clear()
    _fonts_module._found_name = None
    yield
    pygame.quit()


def _make_result() -> TaskResult:
    return TaskResult(rt_ms=[300.0] * 8, correct=[True] * 8, condition=["simple"] * 8)


def _make_scene(tmp_path, session=None) -> CognitiveDashboardScene:
    pm = ProfileManager(tmp_path / "profile.json")
    s = session or DashboardSession()
    return CognitiveDashboardScene(s, PL, pm)


def test_not_done_initially(tmp_path) -> None:
    assert not _make_scene(tmp_path).is_done()


def test_draw_empty_session_no_crash(tmp_path) -> None:
    scene = _make_scene(tmp_path)
    scene.draw(pygame.Surface((1024, 768)))


def test_draw_complete_session_no_crash(tmp_path) -> None:
    r = _make_result()
    s = DashboardSession(rt=r, stroop=r, flanker=r, gonogo=r)
    scene = _make_scene(tmp_path, s)
    scene.draw(pygame.Surface((1024, 768)))


def test_esc_does_not_exit_scene(tmp_path) -> None:
    # ESC is intercepted by PausableGame wrapper; the scene itself stays alive
    scene = _make_scene(tmp_path)
    event = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE, "mod": 0, "unicode": ""})
    scene.handle_event(event)
    assert not scene.is_done()


def test_synthetic_button_visible_when_empty(tmp_path) -> None:
    scene = _make_scene(tmp_path)
    assert scene.show_synthetic_button()


def test_synthetic_button_hidden_when_rt_played(tmp_path) -> None:
    r = _make_result()
    s = DashboardSession(rt=r)
    scene = _make_scene(tmp_path, s)
    assert not scene.show_synthetic_button()


def test_profile_hidden_when_incomplete(tmp_path) -> None:
    r = _make_result()
    s = DashboardSession(rt=r, stroop=r)
    _make_scene(tmp_path, s)
    assert not s.is_complete()


def test_profile_visible_when_complete(tmp_path) -> None:
    r = _make_result()
    s = DashboardSession(rt=r, stroop=r, flanker=r, gonogo=r)
    assert s.is_complete()


# ── Restyle (batch 3) ────────────────────────────────────────────────────────


def _complete_session() -> DashboardSession:
    from cognitive_data_arcade.games.cognitive_dashboard.config import generate_synthetic

    return generate_synthetic()


def _traced(scene: CognitiveDashboardScene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas

    canvas = TracingCanvas(CANVAS_SIZE)
    scene.draw(canvas)
    return canvas


def _click_text(scene: CognitiveDashboardScene, canvas, text: str) -> None:
    rect = next(b.rect for b in canvas.blits if b.text == text)
    centre = (rect[0] + rect[2] // 2, rect[1] + rect[3] // 2)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=centre))


def test_completed_task_card_shows_a_mark_not_a_fill(tmp_path) -> None:
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.cognitive_dashboard.dashboard_scene import (
        _card_mark_rect,
        _tile_rect,
    )

    scene = _make_scene(tmp_path, DashboardSession(rt=_make_result()))
    surface = pygame.Surface((1024, 768))
    scene.draw(surface)
    card = _tile_rect(0)
    assert tuple(surface.get_at((card.x + card.w * 3 // 4, card.centery)))[:3] == colors.SURFACE
    mark = _card_mark_rect(card)
    pixels = {
        tuple(surface.get_at((x, y)))[:3]
        for x in range(mark.left, mark.right)
        for y in range(mark.top, mark.bottom)
    }
    assert colors.DONE in pixels


def test_finish_button_click_where_drawn(tmp_path) -> None:
    from tools.gallery import _patched

    with _patched():
        scene = _make_scene(tmp_path, _complete_session())
        _click_text(scene, _traced(scene), "Zakończ")
    assert scene.is_done()


def test_what_if_button_click_where_drawn(tmp_path) -> None:
    from tools.gallery import _patched

    with _patched():
        scene = _make_scene(tmp_path, _complete_session())
        _click_text(scene, _traced(scene), "Co by było gdyby?")
    assert scene._show_what_if


def test_synthetic_button_click_where_drawn(tmp_path) -> None:
    from tools.gallery import _patched

    with _patched():
        scene = _make_scene(tmp_path)
        _click_text(scene, _traced(scene), "Wygeneruj dane losowe")
    assert scene._session.is_complete()
    assert scene._session.synthetic


def test_tile_metrics_are_polish(tmp_path) -> None:
    from tools.gallery import _patched

    with _patched():
        texts = [b.text for b in _traced(_make_scene(tmp_path, _complete_session())).blits]
    joined = " | ".join(texts)
    assert "avg RT" not in joined and "false alarms" not in joined
    assert "śr. czas:" in texts and "fałszywe alarmy:" in texts
    assert "efekt flankera:" in texts and "dokładność:" in texts


def test_hints_are_key_hints(tmp_path) -> None:
    from tools.gallery import _patched

    with _patched():
        texts = {b.text for b in _traced(_make_scene(tmp_path)).blits}
    assert {"Esc", "pauza", "Enter", "zagraj / szczegóły", "wybierz"} <= texts
    assert not any("=" in t for t in texts)


def test_detail_overlay_footer_says_how_to_close(tmp_path) -> None:
    from tools.gallery import _patched

    with _patched():
        scene = _make_scene(tmp_path, _complete_session())
        scene._detail_idx = 1
        texts = {b.text for b in _traced(scene).blits}
    assert {"zamknij", "lub kliknij poza panelem"} <= texts
    assert "klik poza = zamknij" not in texts
