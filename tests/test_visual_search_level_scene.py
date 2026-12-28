from __future__ import annotations

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.visual_search_level_scene import VisualSearchLevelScene


@pytest.fixture(autouse=True)
def pg() -> None:
    pygame.init()
    yield
    pygame.quit()
    # Clear the font cache so stale Font objects don't cause segfaults
    # when pygame is re-initialised in subsequent tests.
    import cognitive_data_arcade.engine.fonts as _fonts

    _fonts._cache.clear()
    _fonts._found_name = None


def _make_scene(tmp_path) -> VisualSearchLevelScene:
    pm = ProfileManager(tmp_path / "profile.json")
    return VisualSearchLevelScene(pm, PL)


def test_initial_not_done(tmp_path) -> None:
    assert not _make_scene(tmp_path).is_done()


def test_draw_no_crash(tmp_path) -> None:
    scene = _make_scene(tmp_path)
    surf = pygame.Surface((1024, 768))
    scene.draw(surf)


def test_esc_goes_to_menu(tmp_path) -> None:
    scene = _make_scene(tmp_path)
    esc = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE, "mod": 0, "unicode": ""})
    scene.handle_event(esc)
    assert scene.is_done()
    assert scene.next_scene() is not None


def test_right_key_changes_mode_idx(tmp_path) -> None:
    scene = _make_scene(tmp_path)
    before = scene._mode_idx
    right = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RIGHT, "mod": 0, "unicode": ""})
    scene.handle_event(right)
    # active_row starts at 0 (mode row), so RIGHT increments mode
    assert scene._mode_idx == min(1, before + 1)


def test_down_key_switches_active_row(tmp_path) -> None:
    scene = _make_scene(tmp_path)
    assert scene._active_row == 0
    down = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_DOWN, "mod": 0, "unicode": ""})
    scene.handle_event(down)
    assert scene._active_row == 1


def test_enter_launches_game(tmp_path) -> None:
    scene = _make_scene(tmp_path)
    enter = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN, "mod": 0, "unicode": ""})
    scene.handle_event(enter)
    assert scene.is_done()
    next_s = scene.next_scene()
    assert next_s is not None


def test_mouse_click_mode_tile(tmp_path) -> None:
    scene = _make_scene(tmp_path)
    # Click on mode tile 1 (Shapes).
    from cognitive_data_arcade.ui.visual_search_level_scene import _ROW1_Y, _tile_rect

    pos = _tile_rect(1, _ROW1_Y).center
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos})
    scene.handle_event(click)
    assert scene._mode_idx == 1


def test_play_button_click_starts_the_game(tmp_path) -> None:
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene
    from cognitive_data_arcade.ui.level_picker import play_button_rect
    from cognitive_data_arcade.ui.visual_search_level_scene import _ROW2_Y

    scene = _make_scene(tmp_path)
    scene.draw(pygame.Surface((1024, 768)))
    pos = play_button_rect(_ROW2_Y, PL.level_play).center
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), HowToPlayScene)


def test_picker_is_polish_in_english_mode(tmp_path) -> None:
    from cognitive_data_arcade.engine.i18n import EN
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        scene = VisualSearchLevelScene(ProfileManager(tmp_path / "profile.json"), EN)
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    texts = {b.text for b in canvas.blits}
    assert {"Visual Search Lab", "TRYB BODŹCÓW", "Litery", "Graj"} <= texts


def test_difficulty_descriptions_use_the_polish_plural() -> None:
    from cognitive_data_arcade.ui.visual_search_level_scene import _DIFF_DESCS

    assert _DIFF_DESCS == ("8 elementów", "16 elementów", "24 elementy")


@pytest.mark.parametrize(
    ("n", "text"),
    [
        (1, "1 element"),
        (2, "2 elementy"),
        (4, "4 elementy"),
        (5, "5 elementów"),
        (12, "12 elementów"),
        (14, "14 elementów"),
        (22, "22 elementy"),
        (25, "25 elementów"),
    ],
)
def test_element_count_follows_polish_plural_rules(n: int, text: str) -> None:
    from cognitive_data_arcade.ui.visual_search_level_scene import _elements

    assert _elements(n) == text


def test_play_skips_how_to_play_when_intros_are_off(tmp_path) -> None:
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene
    from cognitive_data_arcade.ui.level_picker import play_button_rect
    from cognitive_data_arcade.ui.visual_search_level_scene import _ROW2_Y

    pm = ProfileManager(tmp_path / "profile.json")
    pm.set_seen_intro(True)  # what the Options switch does
    scene = VisualSearchLevelScene(pm, PL)
    scene.draw(pygame.Surface((1024, 768)))
    pos = play_button_rect(_ROW2_Y, PL.level_play).center
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    assert scene.is_done()
    assert not isinstance(scene.next_scene(), HowToPlayScene)
