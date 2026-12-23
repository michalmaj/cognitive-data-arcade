"""Every path into the how-to-play screen tells it which lesson launched the game."""

from __future__ import annotations

import importlib

import pygame
import pytest

from cognitive_data_arcade.data.lesson_catalogue import LESSONS
from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.game_launcher import game_factory_for, game_factory_for_with_back
from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene


class _Dummy(Scene):
    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt_ms: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return False

    def next_scene(self) -> Scene | None:
        return None


@pytest.fixture(autouse=True)
def _pygame() -> None:
    pygame.init()


@pytest.mark.parametrize("num", [lesson.num for lesson in LESSONS])
def test_launcher_passes_the_lesson(num: int, tmp_path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    factory = game_factory_for(num, pm, PL)
    scenes = [
        factory() if factory else None,
        game_factory_for_with_back(num, pm, PL, back_scene=_Dummy()),
    ]
    for scene in scenes:
        if isinstance(scene, HowToPlayScene):
            assert scene._lesson == num


def test_most_lessons_open_with_how_to_play(tmp_path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    shown = [
        lesson.num
        for lesson in LESSONS
        if isinstance(
            game_factory_for_with_back(lesson.num, pm, PL, back_scene=_Dummy()), HowToPlayScene
        )
    ]
    assert len(shown) >= 15  # sanity: the parametrized test above is not vacuous


@pytest.mark.parametrize(
    "module, cls, lesson",
    [
        ("event_log_level_scene", "EventLogLevelScene", 3),
        ("stroop_level_scene", "StroopLevelScene", 7),
        ("flanker_level_scene", "FlankerLevelScene", 8),
        ("gono_level_scene", "GoNoGoLevelScene", 9),
        ("nback_level_scene", "NBackLevelScene", 10),
        ("visual_search_level_scene", "VisualSearchLevelScene", 11),
    ],
)
def test_level_scenes_pass_their_lesson(module: str, cls: str, lesson: int, tmp_path) -> None:
    scene_cls = getattr(importlib.import_module(f"cognitive_data_arcade.ui.{module}"), cls)
    scene = scene_cls(ProfileManager(tmp_path / "p.json"), PL)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode="\r"))
    nxt = scene.next_scene()
    assert isinstance(nxt, HowToPlayScene) and nxt._lesson == lesson
