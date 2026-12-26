import pygame

from cognitive_data_arcade.engine.app_paths import AppPaths
from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene
from cognitive_data_arcade.ui.menu import LessonMenuScene
from cognitive_data_arcade.ui.stroop_level_scene import StroopLevelScene


class _FakePM:
    class _Profile:
        device_uuid = "test-uuid"
        completed_lessons: list = []
        seen_intro: bool = False
        last_lesson_num = None
        menu_expanded_modules = None

    paths = AppPaths(
        profile_dir=__import__("pathlib").Path.home(),
        generated_data_dir=__import__("pathlib").Path.home()
        / ".cognitive_data_arcade"
        / "data"
        / "generated",
        export_dir=__import__("pathlib").Path.home() / ".cognitive_data_arcade" / "exports",
        asset_dir=__import__("pathlib").Path.home(),
    )

    def load(self):
        return self._Profile()


def _make_scene():
    pygame.init()
    return StroopLevelScene(_FakePM(), EN)


def test_default_diff_idx():
    scene = _make_scene()
    assert scene._diff_idx == 1


def test_left_decrements():
    scene = _make_scene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT, mod=0, unicode=""))
    assert scene._diff_idx == 0


def test_left_clamps_at_zero():
    scene = _make_scene()
    scene._diff_idx = 0
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT, mod=0, unicode=""))
    assert scene._diff_idx == 0


def test_right_increments():
    scene = _make_scene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode=""))
    assert scene._diff_idx == 2


def test_right_clamps_at_two():
    scene = _make_scene()
    scene._diff_idx = 2
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode=""))
    assert scene._diff_idx == 2


def test_mouse_click_tile0():
    scene = _make_scene()
    from cognitive_data_arcade.ui.stroop_level_scene import _ROW_Y, _tile_rect

    rect = _tile_rect(0, _ROW_Y)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert scene._diff_idx == 0


def test_mouse_click_tile2():
    scene = _make_scene()
    from cognitive_data_arcade.ui.stroop_level_scene import _ROW_Y, _tile_rect

    rect = _tile_rect(2, _ROW_Y)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert scene._diff_idx == 2


def test_enter_sets_done_and_next_is_how_to_play():
    scene = _make_scene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), HowToPlayScene)


def test_esc_sets_done_and_next_is_menu():
    scene = _make_scene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), LessonMenuScene)


def test_draw_without_crash():
    scene = _make_scene()
    surface = pygame.Surface((1024, 768))
    scene.draw(surface)


def _click(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_play_button_click_starts_the_game():
    from cognitive_data_arcade.ui.level_picker import play_button_rect
    from cognitive_data_arcade.ui.stroop_level_scene import _ROW_Y

    scene = _make_scene()
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click(play_button_rect(_ROW_Y, EN.level_play).center))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), HowToPlayScene)


def test_chosen_level_reaches_the_game():
    from cognitive_data_arcade.games.stroop.config import EASY

    scene = _make_scene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT, mod=0, unicode=""))
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
    game = scene.next_scene()._back_scene._inner
    assert game._config == EASY


def test_click_on_a_tile_only_selects_it():
    from cognitive_data_arcade.ui.stroop_level_scene import _ROW_Y, _tile_rect

    scene = _make_scene()
    scene.handle_event(_click(_tile_rect(2, _ROW_Y).center))
    assert scene._diff_idx == 2 and not scene.is_done()
