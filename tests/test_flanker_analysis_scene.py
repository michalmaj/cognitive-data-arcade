from __future__ import annotations

from pathlib import Path

import pygame

from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.flanker_analysis_scene import FlankerAnalysisScene

_CSV = """\
participant_id,session_id,trial_id,task_name,condition,target_direction,correct,reaction_time_ms,timestamp
p1,s1,0,flanker,congruent,left,True,320.5,2026-01-01T10:00:00+00:00
p1,s1,1,flanker,congruent,right,False,2000.0,2026-01-01T10:00:01+00:00
p1,s1,2,flanker,incongruent,left,True,480.3,2026-01-01T10:00:02+00:00
p1,s1,3,flanker,incongruent,right,True,510.1,2026-01-01T10:00:03+00:00
"""


class _DummyScene(Scene):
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


def test_flanker_analysis_scene_draws_without_crash(tmp_path: Path) -> None:
    csv_path = tmp_path / "flanker_session.csv"
    csv_path.write_text(_CSV)

    pygame.init()
    surface = pygame.Surface((1024, 768))
    back_scene = _DummyScene()

    scene = FlankerAnalysisScene(csv_path, EN, back_scene=back_scene)
    scene.draw(surface)


def test_flanker_analysis_scene_space_returns_to_back(tmp_path: Path) -> None:
    csv_path = tmp_path / "flanker_session.csv"
    csv_path.write_text(_CSV)

    pygame.init()
    back_scene = _DummyScene()

    scene = FlankerAnalysisScene(csv_path, EN, back_scene=back_scene)
    assert not scene.is_done()

    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" "))
    assert scene.is_done()
    assert scene.next_scene() is back_scene


def test_flanker_analysis_scene_mouse_click_sets_done(tmp_path: Path) -> None:
    csv_path = tmp_path / "flanker_session.csv"
    csv_path.write_text(_CSV)

    pygame.init()
    scene = FlankerAnalysisScene(csv_path, EN, back_scene=_DummyScene())
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(400, 300)))
    assert scene.is_done()


_CONGRUENT_ONLY = """\
participant_id,session_id,trial_id,task_name,condition,target_direction,correct,reaction_time_ms,timestamp
p1,s1,0,flanker,congruent,left,True,320.5,2026-01-01T10:00:00+00:00
p1,s1,1,flanker,congruent,right,True,340.0,2026-01-01T10:00:01+00:00
"""


def test_analysis_tiles_are_polish(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine.i18n import PL

    csv_path = tmp_path / "flanker_session.csv"
    csv_path.write_text(_CSV)
    pygame.init()
    tiles = FlankerAnalysisScene(csv_path, PL, back_scene=_DummyScene())._tiles()
    assert [t.label for t in tiles] == [
        "Śr. czas — zgodne",
        "Śr. czas — niezgodne",
        "Efekt flankera",
        "Dokładność — zgodne",
        "Dokładność — niezgodne",
        "Dokładność ogółem",
    ]
    assert [t.key for t in tiles] == [False, False, True, False, False, False]
    assert tiles[2].value == "+175 ms" and tiles[5].value == "75%"


def test_analysis_with_one_condition_shows_dashes(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine.i18n import PL

    csv_path = tmp_path / "flanker_session.csv"
    csv_path.write_text(_CONGRUENT_ONLY)
    pygame.init()
    scene = FlankerAnalysisScene(csv_path, PL, back_scene=_DummyScene())
    values = [t.value for t in scene._tiles()]
    assert values[1] == values[2] == values[4] == "—"
    assert values[0] == "330 ms" and values[3] == "100%"
    scene.draw(pygame.Surface((1024, 768)))
