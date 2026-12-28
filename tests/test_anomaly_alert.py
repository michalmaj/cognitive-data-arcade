# tests/test_anomaly_alert.py
from __future__ import annotations

import pygame


def test_scenarios_count():
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    assert len(SCENARIOS) == 6


def test_scenarios_chart_types_unique():
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    types = [s.chart_type for s in SCENARIOS]
    assert len(set(types)) == 6


def test_scenarios_fixed_order():
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    expected = ["timeseries", "barchart", "scatter", "histogram", "boxplot", "heatmap"]
    assert [s.chart_type for s in SCENARIOS] == expected


def test_scenarios_anomaly_count():
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    for s in SCENARIOS:
        assert s.n_anomalies == 2


def test_polish_diacritics_in_scenarios():
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    required = ["ą", "ę", "ś", "ź", "ż", "ó", "ń", "ł", "ć"]
    all_text = " ".join(s.name_pl + s.hint_pl + s.insight_pl for s in SCENARIOS)
    missing = [ch for ch in required if ch not in all_text]
    assert not missing, f"Missing Polish diacritics: {missing}"


def test_element_point_is_anomaly():
    from cognitive_data_arcade.games.anomaly_alert.detector import Element

    el = Element(10.0, 20.0, 0.0, 0.0, True, "spike")
    assert el.is_anomaly
    assert el.w_px == 0.0


def test_compute_round_score_perfect():
    from cognitive_data_arcade.games.anomaly_alert.detector import compute_round_score

    assert compute_round_score(2, 0, 10) == 50  # 2×20 + 10


def test_compute_round_score_no_bonus():
    from cognitive_data_arcade.games.anomaly_alert.detector import compute_round_score

    assert compute_round_score(2, 0, 0) == 40  # 2×20


def test_compute_round_score_with_penalty():
    from cognitive_data_arcade.games.anomaly_alert.detector import compute_round_score

    assert compute_round_score(1, 2, 10) == 20  # 1×20 − 2×5 + 10


def test_compute_round_score_clamped_at_zero():
    from cognitive_data_arcade.games.anomaly_alert.detector import compute_round_score

    assert compute_round_score(0, 10, 0) == 0  # would be −50, clamped


def test_find_clicked_element_point_hit():
    from cognitive_data_arcade.games.anomaly_alert.detector import Element, find_clicked_element

    els = [Element(100.0, 200.0, 0.0, 0.0, True, "A")]
    assert find_clicked_element(els, (107, 206)) == 0  # within 14 px


def test_find_clicked_element_point_miss():
    from cognitive_data_arcade.games.anomaly_alert.detector import Element, find_clicked_element

    els = [Element(100.0, 200.0, 0.0, 0.0, True, "A")]
    assert find_clicked_element(els, (130, 230)) is None  # ~42 px away


def test_find_clicked_element_rect_hit():
    from cognitive_data_arcade.games.anomaly_alert.detector import Element, find_clicked_element

    els = [Element(50.0, 80.0, 30.0, 40.0, False, "bar")]
    assert find_clicked_element(els, (65, 100)) == 0


def test_find_clicked_element_rect_miss():
    from cognitive_data_arcade.games.anomaly_alert.detector import Element, find_clicked_element

    els = [Element(50.0, 80.0, 30.0, 40.0, False, "bar")]
    assert find_clicked_element(els, (200, 300)) is None


def test_find_clicked_element_returns_first_hit():
    from cognitive_data_arcade.games.anomaly_alert.detector import Element, find_clicked_element

    els = [
        Element(100.0, 100.0, 0.0, 0.0, False, "A"),
        Element(100.0, 100.0, 0.0, 0.0, True, "B"),
    ]
    assert find_clicked_element(els, (100, 100)) == 0


import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def _pygame():
    import pygame

    pygame.init()
    return pygame


def test_render_timeseries_returns_surface_and_elements():
    _pygame()
    from cognitive_data_arcade.games.anomaly_alert.renderers import render_timeseries
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    surf, els = render_timeseries(SCENARIOS[0], 42)
    assert isinstance(surf, pygame.Surface)
    assert len(els) > 0
    assert sum(e.is_anomaly for e in els) == 2


def test_render_barchart_returns_surface_and_elements():
    _pygame()
    from cognitive_data_arcade.games.anomaly_alert.renderers import render_barchart
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    surf, els = render_barchart(SCENARIOS[1], 42)
    assert isinstance(surf, pygame.Surface)
    assert sum(e.is_anomaly for e in els) == 2


def test_render_scatter_returns_surface_and_elements():
    _pygame()
    from cognitive_data_arcade.games.anomaly_alert.renderers import render_scatter
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    surf, els = render_scatter(SCENARIOS[2], 42)
    assert isinstance(surf, pygame.Surface)
    assert sum(e.is_anomaly for e in els) == 2


def test_render_histogram_returns_surface_and_elements():
    _pygame()
    from cognitive_data_arcade.games.anomaly_alert.renderers import render_histogram
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    surf, els = render_histogram(SCENARIOS[3], 42)
    assert isinstance(surf, pygame.Surface)
    assert sum(e.is_anomaly for e in els) == 2


def test_render_boxplot_returns_surface_and_elements():
    _pygame()
    from cognitive_data_arcade.games.anomaly_alert.renderers import render_boxplot
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    surf, els = render_boxplot(SCENARIOS[4], 42)
    assert isinstance(surf, pygame.Surface)
    assert sum(e.is_anomaly for e in els) == 2


def test_render_heatmap_returns_surface_and_elements():
    _pygame()
    from cognitive_data_arcade.games.anomaly_alert.renderers import render_heatmap
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    surf, els = render_heatmap(SCENARIOS[5], 42)
    assert isinstance(surf, pygame.Surface)
    assert sum(e.is_anomaly for e in els) == 2


def test_chart_renderer_dict_covers_all_scenarios():
    from cognitive_data_arcade.games.anomaly_alert.renderers import CHART_RENDERER
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    for s in SCENARIOS:
        assert s.chart_type in CHART_RENDERER, f"Missing renderer for {s.chart_type}"


def test_render_surface_size():
    _pygame()
    from cognitive_data_arcade.games.anomaly_alert.renderers import CHART_SIZE, render_timeseries
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS
    from cognitive_data_arcade.ui.round_bar import CARD

    surf, _ = render_timeseries(SCENARIOS[0], 0)
    assert surf.get_size() == CHART_SIZE == (CARD.w - 16, CARD.h - 16)


def test_elements_have_valid_pixel_coords():
    _pygame()
    from cognitive_data_arcade.games.anomaly_alert.renderers import CHART_SIZE, render_timeseries
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    _, els = render_timeseries(SCENARIOS[0], 0)
    for el in els:
        assert 0 <= el.x_px <= CHART_SIZE[0], f"x_px out of range: {el.x_px}"
        assert 0 <= el.y_px <= CHART_SIZE[1], f"y_px out of range: {el.y_px}"


def test_anomaly_alert_scene_instantiates():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.anomaly_alert.game import AnomalyAlertScene

    scene = AnomalyAlertScene()
    assert not scene.is_done()
    assert scene.next_scene() is None


def test_menu_has_lesson_20():
    from cognitive_data_arcade.ui.menu import _LESSONS

    lesson_nums = [n for n, _ in _LESSONS]
    assert 20 in lesson_nums


def test_lesson_20_has_pl_content():
    from cognitive_data_arcade.lessons.lesson_20 import CONTENT

    assert "pl" in CONTENT
    assert len(CONTENT["pl"]["theory"]) >= 3
    assert len(CONTENT["pl"]["tasks"]) >= 2


def test_lesson_20_has_en_content():
    from cognitive_data_arcade.lessons.lesson_20 import CONTENT

    assert "en" in CONTENT
    assert len(CONTENT["en"]["theory"]) >= 3


# ── Batch 5: round bar, finishing, Enter, hidden hits (module 4 polish) ──

import pytest  # noqa: E402

from cognitive_data_arcade.engine.i18n import PL  # noqa: E402
from cognitive_data_arcade.profile.manager import ProfileManager  # noqa: E402


@pytest.fixture
def pm(tmp_path):
    _pygame()
    return ProfileManager(tmp_path / "profile.json")


def _key(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")


def _click(pos: tuple[int, int], button: int = 1) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos)


def _round(chart_type: str = "timeseries"):
    from cognitive_data_arcade.games.anomaly_alert.phase_round import PhaseRoundScene
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    _pygame()
    idx = next(i for i, sc in enumerate(SCENARIOS) if sc.chart_type == chart_type)
    return PhaseRoundScene(SCENARIOS[idx], idx, [], 7)


def _play_to_session(pm):
    from cognitive_data_arcade.games.anomaly_alert.phase_round import start_session

    _pygame()
    scene = start_session()
    for _ in range(6):
        scene._confirm()
        result = scene.next_scene()
        result._advance()
        scene = result.next_scene()
    scene._pm, scene._strings = pm, PL
    return scene


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    return canvas


def _texts(scene) -> list[str]:
    return [b.text for b in _traced(scene).blits]


def _element_center(scene, idx: int) -> tuple[int, int]:
    from cognitive_data_arcade.games.anomaly_alert.phase_round import CHART_POS

    el = scene._elements[idx]
    return (
        round(CHART_POS[0] + el.x_px + el.w_px / 2),
        round(CHART_POS[1] + el.y_px + el.h_px / 2),
    )


def test_game_starts_in_round_one(pm):
    from cognitive_data_arcade.games.anomaly_alert.game import AnomalyAlertScene
    from cognitive_data_arcade.games.anomaly_alert.phase_round import PhaseRoundScene

    game = AnomalyAlertScene(pm, PL)
    assert isinstance(game._current, PhaseRoundScene)
    assert game._current._round_idx == 0


def test_replay_starts_round_one(pm):
    from cognitive_data_arcade.games.anomaly_alert.phase_round import PhaseRoundScene

    session = _play_to_session(pm)
    session.draw(pygame.Surface((1024, 768)))
    session.handle_event(_click(session.replay_rect().center))
    nxt = session.next_scene()
    assert isinstance(nxt, PhaseRoundScene)
    assert nxt._round_idx == 0 and nxt._round_results == []


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    session = _play_to_session(pm)
    session.draw(pygame.Surface((1024, 768)))
    if how == "click":
        session.handle_event(_click(session.finish_rect().center))
    else:
        session.handle_event(_key(pygame.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_one_enter_moves_one_screen(pm):
    from cognitive_data_arcade.games.anomaly_alert.game import AnomalyAlertScene
    from cognitive_data_arcade.games.anomaly_alert.phase_round_result import (
        PhaseRoundResultScene,
    )

    game = AnomalyAlertScene(pm, PL)
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert isinstance(game._current, PhaseRoundResultScene)
    assert not game._current.is_done()


def test_round_does_not_reveal_anomalies():
    from cognitive_data_arcade.ui.round_bar import BAR_H, COLUMN
    from tests.stimulus_pixels import region_bytes

    with_hit, with_miss = _round(), _round()
    with_hit._selected = {next(i for i, e in enumerate(with_hit._elements) if e.is_anomaly)}
    with_miss._selected = {next(i for i, e in enumerate(with_miss._elements) if not e.is_anomaly)}
    a, b = pygame.Surface((1024, 768)), pygame.Surface((1024, 768))
    with_hit.draw(a)
    with_miss.draw(b)
    bar = pygame.Rect(0, 0, 1024, BAR_H)
    assert region_bytes(a, COLUMN) == region_bytes(b, COLUMN)
    assert region_bytes(a, bar) == region_bytes(b, bar)


def test_scatter_draws_anomalies_like_other_points(monkeypatch):
    from matplotlib.axes import Axes

    from cognitive_data_arcade.games.anomaly_alert.renderers import render_scatter
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    _pygame()
    calls: list[dict] = []
    original = Axes.scatter

    def record(self, *args, **kwargs):
        calls.append(kwargs)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Axes, "scatter", record)
    scenario = next(sc for sc in SCENARIOS if sc.chart_type == "scatter")
    render_scatter(scenario, 7)
    looks = {(str(c.get("color")), c.get("s"), c.get("alpha")) for c in calls}
    assert calls and len(looks) == 1


def test_boxplot_outliers_use_the_series_colour(monkeypatch):
    from matplotlib.axes import Axes

    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.engine.chart import mpl_color
    from cognitive_data_arcade.games.anomaly_alert.renderers import render_boxplot
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    _pygame()
    calls: list[dict] = []
    original = Axes.boxplot

    def record(self, *args, **kwargs):
        calls.append(kwargs)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Axes, "boxplot", record)
    scenario = next(sc for sc in SCENARIOS if sc.chart_type == "boxplot")
    render_boxplot(scenario, 7)
    assert calls[0]["flierprops"]["markerfacecolor"] == mpl_color(colors.ACCENT_LIGHT)


@pytest.mark.parametrize(
    ("ms", "expected"),
    [(32_000, ("0:32", "bonus +10 pkt do 0:45")), (50_000, ("0:50", "bonus czasu minął"))],
)
def test_clock_is_shown(ms, expected):
    scene = _round()
    scene.update(ms)
    texts = _texts(scene)
    for text in expected:
        assert text in texts


def test_clock_text():
    from cognitive_data_arcade.games.anomaly_alert.phase_round import clock_text

    assert clock_text(0.0) == "0:00"
    assert clock_text(44.9) == "0:44"
    assert clock_text(125.0) == "2:05"


def test_click_that_closes_the_hint_does_nothing_else():
    scene = _round()
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click((300, 300), button=3))
    assert scene._popup_visible
    scene.handle_event(_click(_element_center(scene, 0)))
    assert not scene._popup_visible
    assert scene._selected == set()


def test_click_on_an_element_selects_it():
    scene = _round()
    scene.handle_event(_click(_element_center(scene, 5)))
    assert scene._selected == {5}


def test_session_table_uses_polish_chart_names(pm):
    texts = _texts(_play_to_session(pm))
    assert "Szereg czasowy" in texts
    assert not any("timeseries" in t for t in texts)


def test_no_minus_zero():
    scene = _round()
    scene._confirm()
    texts = _texts(scene.next_scene())
    assert "-0" not in texts and "−0" not in texts


def test_round_result_insight_fits_the_column():
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS
    from cognitive_data_arcade.ui.round_bar import COLUMN

    for sc in SCENARIOS:
        scene = _round(sc.chart_type)
        scene._confirm()
        words = " ".join(sc.insight_pl.split())
        blits = _traced(scene.next_scene()).blits
        lines = [b for b in blits if b.rect[0] >= COLUMN.x and b.text and b.text in words]
        assert " ".join(b.text for b in lines) == words
        for b in lines:
            assert COLUMN.contains(pygame.Rect(b.rect)), b.text
            assert b.px >= 14


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(20, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(20, pm, PL)(), HowToPlayScene)


def test_how_to_play_uses_typographic_minus_and_dash():
    from cognitive_data_arcade.engine.i18n import EN
    from cognitive_data_arcade.games.anomaly_alert.info import get_game_info

    for strings in (PL, EN):
        info = get_game_info(strings)
        text = " ".join(info.description_lines)
        assert "--" not in text and "-5" not in text and "−5" in text
    pl = get_game_info(PL)
    assert any("45" in line for line in pl.description_lines)
    assert ("Enter", "zatwierdź / dalej") in pl.key_bindings


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.anomaly_alert.game import AnomalyAlertScene
    from cognitive_data_arcade.games.anomaly_alert.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = AnomalyAlertScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    game._current = _play_to_session(pm)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)
