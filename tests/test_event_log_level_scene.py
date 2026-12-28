from __future__ import annotations

import pygame

from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.ui.event_log_level_scene import (
    _ROW1_Y,
    _ROW2_Y,
    EventLogLevelScene,
    _tile_rect,
)


class _FakePM:
    class _Profile:
        device_uuid = "test-uuid"
        completed_lessons: list = []
        seen_intro: bool = False
        last_lesson_num = None
        menu_expanded_modules = None

    def load(self):
        return self._Profile()

    def complete_lesson(self, lesson_num: int) -> None:
        pass


def _make_scene():
    pygame.init()
    return EventLogLevelScene(_FakePM(), EN)


def test_default_exp_idx():
    assert _make_scene()._exp_idx == 0


def test_default_diff_idx():
    assert _make_scene()._diff_idx == 1


def test_default_active_row_is_exp():
    assert _make_scene()._active_row == 0


def test_up_sets_active_row_exp():
    scene = _make_scene()
    scene._active_row = 1
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP, mod=0, unicode=""))
    assert scene._active_row == 0


def test_down_sets_active_row_diff():
    scene = _make_scene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN, mod=0, unicode=""))
    assert scene._active_row == 1


def test_left_decrements_exp_row():
    scene = _make_scene()
    scene._exp_idx = 2
    scene._active_row = 0
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT, mod=0, unicode=""))
    assert scene._exp_idx == 1


def test_right_increments_diff_row():
    scene = _make_scene()
    scene._active_row = 1
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode=""))
    assert scene._diff_idx == 2


def test_left_clamps_exp():
    scene = _make_scene()
    scene._exp_idx = 0
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT, mod=0, unicode=""))
    assert scene._exp_idx == 0


def test_right_clamps_diff():
    scene = _make_scene()
    scene._diff_idx = 2
    scene._active_row = 1
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode=""))
    assert scene._diff_idx == 2


def test_mouse_click_exp_tile0():
    scene = _make_scene()
    rect = _tile_rect(0, _ROW1_Y)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert scene._exp_idx == 0
    assert not scene.is_done()


def test_mouse_click_diff_tile2():
    scene = _make_scene()
    rect = _tile_rect(2, _ROW2_Y)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert scene._diff_idx == 2
    assert not scene.is_done()


def test_enter_sets_done():
    scene = _make_scene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
    assert scene.is_done()
    assert scene.next_scene() is not None


def test_esc_returns_to_menu():
    from cognitive_data_arcade.ui.reflection_scene import ReflectionScene

    scene = _make_scene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), ReflectionScene)


def test_esc_goes_through_reflection_scene() -> None:
    from cognitive_data_arcade.ui.reflection_scene import ReflectionScene

    scene = _make_scene()
    esc = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode="")
    scene.handle_event(esc)
    assert scene.is_done()
    next_s = scene.next_scene()
    assert isinstance(next_s, ReflectionScene), f"Expected ReflectionScene, got {type(next_s)}"


def test_not_done_initially():
    scene = _make_scene()
    assert not scene.is_done()
    assert scene.next_scene() is None


def test_all_experiment_tiles_fit_on_the_canvas():
    from cognitive_data_arcade.games.event_log_detective.scenarios import SCENARIOS

    for i in range(len(SCENARIOS)):
        assert _tile_rect(i, _ROW1_Y).right <= 1024 - 16


def test_long_subtitles_fit_inside_their_tile():
    from cognitive_data_arcade.ui.event_log_level_scene import _TILE_W, _fit_subtitle

    pygame.init()
    for text in ("Wieloośrodkowe Badanie Kliniczne", "Eksperyment Online", "RT Lab"):
        font, shown = _fit_subtitle(text, _TILE_W - 12)
        assert font.size(shown)[0] <= _TILE_W - 12
        assert font.get_height() >= 13 + 2  # never below an effective 13 px
    font, shown = _fit_subtitle("RT Lab", _TILE_W - 12)
    assert shown == "RT Lab"


def test_truncated_subtitle_ends_on_a_whole_word():
    from cognitive_data_arcade.ui.event_log_level_scene import _fit_subtitle

    pygame.init()
    _font, shown = _fit_subtitle("Wieloośrodkowe Badanie Kliniczne", 178)
    assert shown.endswith("…")
    assert shown[:-1].rstrip() in ("Wieloośrodkowe", "Wieloośrodkowe Badanie")


def test_fourth_experiment_tile_is_reachable():
    right = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode="")
    scene = _make_scene()
    for _ in range(3):
        scene.handle_event(right)
    assert scene._exp_idx == 3
    scene = _make_scene()
    rect = _tile_rect(3, _ROW1_Y)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert scene._exp_idx == 3


def test_play_button_click_starts_the_game() -> None:
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene
    from cognitive_data_arcade.ui.level_picker import play_button_rect

    scene = _make_scene()
    rect = play_button_rect(_ROW2_Y, EN.level_play)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), HowToPlayScene)


def test_click_beside_the_play_button_does_nothing() -> None:
    from cognitive_data_arcade.ui.level_picker import play_button_rect

    scene = _make_scene()
    rect = play_button_rect(_ROW2_Y, EN.level_play)
    scene.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(rect.right + 5, rect.centery))
    )
    assert not scene.is_done()


def test_play_skips_how_to_play_when_intros_are_off(tmp_path) -> None:
    from cognitive_data_arcade.profile.manager import ProfileManager
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene
    from cognitive_data_arcade.ui.level_picker import play_button_rect

    pygame.init()
    pm = ProfileManager(tmp_path / "profile.json")
    pm.set_seen_intro(True)  # what the Options switch does
    scene = EventLogLevelScene(pm, EN)
    rect = play_button_rect(_ROW2_Y, EN.level_play)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert scene.is_done()
    assert not isinstance(scene.next_scene(), HowToPlayScene)
