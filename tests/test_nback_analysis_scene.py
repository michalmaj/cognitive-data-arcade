from __future__ import annotations

import csv
from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.engine.scene import Scene

_COLS = [
    "task_name",
    "participant_id",
    "session_id",
    "trial_id",
    "block_id",
    "n_level",
    "position",
    "letter",
    "pos_match",
    "let_match",
    "key_a_pressed",
    "key_l_pressed",
    "pos_correct",
    "let_correct",
    "rt_a_ms",
    "rt_l_ms",
]


@pytest.fixture
def fixture_csv(tmp_path: Path) -> Path:
    path = tmp_path / "nback" / "test.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=_COLS)
        writer.writeheader()
        for i in range(20):
            writer.writerow(
                {
                    "task_name": "nback",
                    "participant_id": "p1",
                    "session_id": "s1",
                    "trial_id": i + 1,
                    "block_id": 1,
                    "n_level": 1,
                    "position": 0,
                    "letter": "B",
                    "pos_match": False,
                    "let_match": False,
                    "key_a_pressed": False,
                    "key_l_pressed": False,
                    "pos_correct": True,
                    "let_correct": True,
                    "rt_a_ms": 0.0,
                    "rt_l_ms": 0.0,
                }
            )
    return path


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


def test_draws_without_crash(fixture_csv: Path) -> None:
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene

    pygame.init()
    surface = pygame.Surface((1024, 768))
    scene = NBackAnalysisScene(fixture_csv, EN, _DummyScene())
    scene.draw(surface)


def test_esc_sets_done(fixture_csv: Path) -> None:
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene

    pygame.init()
    scene = NBackAnalysisScene(fixture_csv, EN, _DummyScene())
    assert not scene.is_done()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    assert scene.is_done()


def test_space_sets_done(fixture_csv: Path) -> None:
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene

    pygame.init()
    scene = NBackAnalysisScene(fixture_csv, EN, _DummyScene())
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" "))
    assert scene.is_done()


def test_next_scene_returns_back_scene(fixture_csv: Path) -> None:
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene

    pygame.init()
    back = _DummyScene()
    scene = NBackAnalysisScene(fixture_csv, EN, back)
    assert scene.next_scene() is None
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    assert scene.next_scene() is back


def test_mouse_click_sets_done(fixture_csv: Path) -> None:
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene

    pygame.init()
    scene = NBackAnalysisScene(fixture_csv, EN, _DummyScene())
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(400, 300)))
    assert scene.is_done()


def _scene_from_rows(tmp_path: Path, rows: list[dict]):
    from cognitive_data_arcade.engine.i18n import PL
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene

    path = tmp_path / "rows.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=_COLS)
        writer.writeheader()
        writer.writerows(rows)
    pygame.init()
    return NBackAnalysisScene(path, PL, _DummyScene())


def test_analysis_tiles_are_polish(fixture_csv: Path) -> None:
    from cognitive_data_arcade.engine.i18n import PL
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene

    pygame.init()
    tiles = NBackAnalysisScene(fixture_csv, PL, _DummyScene())._tiles()
    assert [t.label for t in tiles] == [
        "Dokładność — pozycja",
        "Dokładność — litera",
        "d' — pozycja",
        "d' — litera",
        "Poziom N",
        "Liczba prób",
    ]
    assert [t.key for t in tiles] == [False, False, True, False, False, False]
    assert tiles[4].value == "1" and tiles[5].value == "20"


def test_analysis_without_matches_draws(fixture_csv: Path) -> None:
    from cognitive_data_arcade.engine.i18n import PL
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene

    pygame.init()
    scene = NBackAnalysisScene(fixture_csv, PL, _DummyScene())
    values = [t.value for t in scene._tiles()]
    assert values[0] == values[1] == "100%"
    assert values[2] == values[3] == "—"
    scene.draw(pygame.Surface((1024, 768)))


def test_adaptive_session_shows_the_n_range(tmp_path: Path) -> None:
    base = {
        "task_name": "nback",
        "participant_id": "p1",
        "session_id": "s1",
        "position": 0,
        "letter": "B",
        "pos_match": False,
        "let_match": False,
        "key_a_pressed": False,
        "key_l_pressed": False,
        "pos_correct": True,
        "let_correct": True,
        "rt_a_ms": 0.0,
        "rt_l_ms": 0.0,
    }
    rows = [
        {**base, "trial_id": i + 1, "block_id": 1 + i // 2, "n_level": 1 + i // 2} for i in range(6)
    ]
    scene = _scene_from_rows(tmp_path, rows)
    assert scene._tiles()[4].value == "1 → 3"


def test_adaptive_chart_stacks_the_n_panel_under_the_bars(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cognitive_data_arcade.analytics import nback_analysis

    built = []
    real_build = nback_analysis.build_chart

    def keep_figure(*args, **kwargs):
        fig = real_build(*args, **kwargs)
        built.append(fig)
        return fig

    monkeypatch.setattr(nback_analysis, "build_chart", keep_figure)
    base = {
        "task_name": "nback",
        "participant_id": "p1",
        "session_id": "s1",
        "position": 0,
        "letter": "B",
        "pos_match": False,
        "let_match": False,
        "key_a_pressed": False,
        "key_l_pressed": False,
        "pos_correct": True,
        "let_correct": True,
        "rt_a_ms": 0.0,
        "rt_l_ms": 0.0,
    }
    rows = [
        {**base, "trial_id": i + 1, "block_id": 1 + i // 2, "n_level": 1 + i // 2} for i in range(6)
    ]
    _scene_from_rows(tmp_path, rows)
    bars, progression = built[0].axes
    assert progression.get_position().y1 < bars.get_position().y0
