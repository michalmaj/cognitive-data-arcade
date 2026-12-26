from __future__ import annotations

from pathlib import Path

import pygame

from cognitive_data_arcade.engine.i18n import EN, PL
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.visual_search_analysis_scene import VisualSearchAnalysisScene

_HEADER = (
    "participant_id,session_id,trial_id,mode,condition,set_size,target_present,response,"
    "correct,rt_ms,timestamp\n"
)
_CSV = _HEADER + (
    "p1,s1,1,letters,feature,8,True,present,True,320.0,2026-01-01T10:00:00\n"
    "p1,s1,2,letters,feature,8,False,absent,True,300.0,2026-01-01T10:00:01\n"
    "p1,s1,3,letters,conjunction,8,True,present,True,520.0,2026-01-01T10:00:02\n"
    "p1,s1,4,letters,conjunction,8,False,present,False,480.0,2026-01-01T10:00:03\n"
)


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


def _scene(tmp_path: Path, text: str = _CSV, strings=PL) -> VisualSearchAnalysisScene:
    csv_path = tmp_path / "vs.csv"
    csv_path.write_text(text)
    pygame.init()
    return VisualSearchAnalysisScene(csv_path, strings, back_scene=_DummyScene())


def test_draws_without_crash(tmp_path: Path) -> None:
    _scene(tmp_path, strings=EN).draw(pygame.Surface((1024, 768)))


def test_click_returns_to_the_back_scene(tmp_path: Path) -> None:
    scene = _scene(tmp_path)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(500, 400)))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), _DummyScene)


def test_analysis_tiles_are_polish(tmp_path: Path) -> None:
    tiles = _scene(tmp_path)._tiles()
    assert [t.label for t in tiles] == [
        "Śr. czas — cecha",
        "Śr. czas — koniunkcja",
        "Koszt koniunkcji",
        "Dokładność — cecha",
        "Dokładność — koniunkcja",
        "Dokładność ogółem",
    ]
    assert [t.key for t in tiles] == [False, False, True, False, False, False]
    assert tiles[0].value == "310 ms"
    assert tiles[2].value == "+210 ms"
    assert tiles[4].value == "50%"
    assert tiles[5].value == "75%"


def test_analysis_with_one_condition_shows_dashes(tmp_path: Path) -> None:
    only_feature = _HEADER + "p1,s1,1,letters,feature,8,True,present,True,300.0,2026-01-01\n"
    scene = _scene(tmp_path, only_feature)
    values = [t.value for t in scene._tiles()]
    assert values == ["300 ms", "—", "—", "100%", "—", "100%"]
    scene.draw(pygame.Surface((1024, 768)))
