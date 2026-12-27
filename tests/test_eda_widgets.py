# tests/test_eda_widgets.py
from __future__ import annotations

import pygame
import pytest

from cognitive_data_arcade.games.eda.ui_controls import (
    ControlPanel,
    Slider,
    SliderGroup,
    SliderSpec,
)


@pytest.fixture(scope="session", autouse=True)
def pg():
    pygame.init()
    yield
    pygame.quit()


def _spec(default=50, step=10, min_val=0, max_val=100):
    return SliderSpec("TEST", min_val=min_val, max_val=max_val, default=default, step=step)


# -- Slider ------------------------------------------------------------------


def test_slider_starts_at_default():
    s = Slider(_spec(default=42), x=0, y=0)
    assert s.value == 42


def test_slider_key_left_decrements_by_step():
    s = Slider(_spec(default=50, step=10), x=0, y=0)
    s.handle_keydown(pygame.K_LEFT)
    assert s.value == 40


def test_slider_key_right_increments_by_step():
    s = Slider(_spec(default=50, step=10), x=0, y=0)
    s.handle_keydown(pygame.K_RIGHT)
    assert s.value == 60


def test_slider_clamps_at_min():
    s = Slider(_spec(default=0, step=10, min_val=0), x=0, y=0)
    s.handle_keydown(pygame.K_LEFT)
    assert s.value == 0


def test_slider_clamps_at_max():
    s = Slider(_spec(default=100, step=10, max_val=100), x=0, y=0)
    s.handle_keydown(pygame.K_RIGHT)
    assert s.value == 100


def test_slider_nav_keys_return_true():
    s = Slider(_spec(default=50), x=0, y=0)
    assert s.handle_keydown(pygame.K_LEFT) is True
    assert s.handle_keydown(pygame.K_RIGHT) is True


def test_slider_other_key_returns_false():
    s = Slider(_spec(), x=0, y=0)
    assert s.handle_keydown(pygame.K_SPACE) is False


def test_slider_draw_does_not_raise():
    surface = pygame.Surface((800, 600))
    s = Slider(_spec(default=50), x=30, y=80, w=280)
    s.draw(surface)


# -- SliderGroup -------------------------------------------------------------


def test_slider_group_params_has_all_keys():
    sg = SliderGroup()
    assert set(sg.params.keys()) == {"n", "baseline_ms", "effect_ms", "noise_sd", "outlier_pct"}


def test_slider_group_outlier_pct_is_float_fraction():
    sg = SliderGroup()
    p = sg.params["outlier_pct"]
    assert isinstance(p, float)
    assert 0.0 <= p <= 1.0


def test_slider_group_n_within_range():
    sg = SliderGroup()
    assert 5 <= sg.params["n"] <= 100


# -- ControlPanel ------------------------------------------------------------


def test_control_panel_empty_hypothesis_returns_none():
    cp = ControlPanel()
    assert cp.get_hypothesis_threshold() is None


def test_control_panel_hypothesis_text_parsed():
    cp = ControlPanel()
    cp._hyp_text = "50"
    assert cp.get_hypothesis_threshold() == 50


def test_control_panel_enter_returns_generate():
    cp = ControlPanel()
    ev = pygame.event.Event(
        pygame.KEYDOWN,
        key=pygame.K_RETURN,
        unicode="\r",
        mod=0,
        scancode=0,
    )
    assert cp.handle_event(ev) == "generate"


def test_control_panel_button_click_returns_generate():
    cp = ControlPanel()
    pos = cp._btn_rect.center
    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)
    assert cp.handle_event(ev) == "generate"


def test_control_panel_get_params_keys():
    cp = ControlPanel()
    assert set(cp.get_params().keys()) == {
        "n",
        "baseline_ms",
        "effect_ms",
        "noise_sd",
        "outlier_pct",
    }


def test_control_panel_draw_does_not_raise():
    surface = pygame.Surface((800, 600))
    ControlPanel().draw(surface)


# -- ChartPanel + ResultsPanel ────────────────────────────────────────────────────

from cognitive_data_arcade.games.eda.simulator import simulate
from cognitive_data_arcade.games.eda.ui_results import ChartPanel, ResultsPanel


def _sim():
    return simulate(n=20, baseline_ms=400, effect_ms=50, noise_sd=80, outlier_pct=0.05, rng_seed=42)


def test_chart_panel_draw_empty_does_not_raise():
    surface = pygame.Surface((800, 600))
    ChartPanel().draw(surface, x=360, y=30)


def test_chart_panel_update_and_draw_does_not_raise():
    surface = pygame.Surface((800, 600))
    cp = ChartPanel()
    cp.update(_sim())
    cp.draw(surface, x=360, y=30)


def _yellow_pixels(surface: pygame.Surface) -> int:
    """Pixels close to the PUZZLE token (the outlier bars), after alpha blending."""
    w, h = surface.get_size()
    count = 0
    for x in range(w):
        for y in range(h):
            r, g, b, *_ = surface.get_at((x, y))
            if r > 200 and g > 150 and b < 90:
                count += 1
    return count


def test_outlier_bars_are_visible_on_the_chart():
    # Outliers get the same bins as the rest of the data, so their bars are as wide
    # as the others; with their own bins over a 1 ms range they were sub-pixel.
    cp = ChartPanel()
    cp.update(_sim())
    assert cp._surface is not None
    assert _yellow_pixels(cp._surface) > 50


def test_results_panel_draw_empty_does_not_raise():
    surface = pygame.Surface((800, 600))
    ResultsPanel().draw(surface, x=360, y=270)


def test_results_panel_verdict_confirmed():
    rp = ResultsPanel()
    r = _sim()
    threshold = int(r.observed_diff) - 10
    rp.update(r, threshold)
    surface = pygame.Surface((800, 600))
    rp.draw(surface, x=360, y=270)


def test_results_panel_verdict_rejected():
    rp = ResultsPanel()
    r = _sim()
    threshold = int(r.observed_diff) + 100
    rp.update(r, threshold)
    surface = pygame.Surface((800, 600))
    rp.draw(surface, x=360, y=270)


def test_results_panel_no_threshold_no_raise():
    rp = ResultsPanel()
    rp.update(_sim(), threshold=None)
    surface = pygame.Surface((800, 600))
    rp.draw(surface, x=360, y=270)


# ── EDAScene ─────────────────────────────────────────────────────────────────────

from cognitive_data_arcade.games.eda.scene import EDAScene


def test_eda_scene_is_done_always_false():
    scene = EDAScene()
    assert scene.is_done() is False


def test_eda_scene_next_scene_is_none():
    scene = EDAScene()
    assert scene.next_scene() is None


def test_eda_scene_generate_via_enter_does_not_raise():
    scene = EDAScene()
    ev = pygame.event.Event(
        pygame.KEYDOWN,
        key=pygame.K_RETURN,
        unicode="\r",
        mod=0,
        scancode=0,
    )
    scene.handle_event(ev)  # triggers simulate() + updates panels


def test_eda_scene_draw_after_generate_does_not_raise():
    scene = EDAScene()
    ev = pygame.event.Event(
        pygame.KEYDOWN,
        key=pygame.K_RETURN,
        unicode="\r",
        mod=0,
        scancode=0,
    )
    scene.handle_event(ev)
    surface = pygame.Surface((800, 600))
    scene.draw(surface)


def test_eda_scene_draw_before_generate_does_not_raise():
    scene = EDAScene()
    surface = pygame.Surface((800, 600))
    scene.draw(surface)


# -- EDAScene session summary --------------------------------------------------


def test_eda_q_key_shows_summary(tmp_path) -> None:
    """Q key in EDA shows summary overlay, game not immediately done."""
    from cognitive_data_arcade.profile.manager import ProfileManager

    pm = ProfileManager(tmp_path / "profile.json")
    scene = EDAScene(pm=pm)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q, mod=0, unicode="q"))
    assert scene._show_summary is True
    assert not scene.is_done()  # not done yet


def test_eda_summary_auto_exit(tmp_path) -> None:
    """EDA summary becomes done after 10s."""
    from cognitive_data_arcade.profile.manager import ProfileManager

    pm = ProfileManager(tmp_path / "profile.json")
    scene = EDAScene(pm=pm)
    scene._show_summary = True
    scene._summary_timer = 0.0
    scene.update(10001)
    assert scene.is_done()


def test_eda_summary_click_fast_forwards(tmp_path) -> None:
    """Click during EDA summary fast-forwards to done."""
    from cognitive_data_arcade.profile.manager import ProfileManager

    pm = ProfileManager(tmp_path / "profile.json")
    scene = EDAScene(pm=pm)
    scene._show_summary = True
    scene._summary_timer = 0.0
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(512, 400)))
    assert scene.is_done()


def test_eda_summary_draw_does_not_crash(tmp_path) -> None:
    """Drawing the EDA summary overlay should not raise."""
    from cognitive_data_arcade.profile.manager import ProfileManager

    pm = ProfileManager(tmp_path / "profile.json")
    scene = EDAScene(pm=pm)
    scene._show_summary = True
    surface = pygame.Surface((800, 600))
    scene.draw(surface)


def test_slider_labels_sit_above_their_tracks():
    from cognitive_data_arcade.games.eda.ui_controls import _THUMB_R

    cp = ControlPanel()
    for slider in cp._sliders._sliders:
        assert slider.label_rect().bottom <= slider._track_y() - _THUMB_R - 2


def test_outlier_value_keeps_its_percent_sign():
    cp = ControlPanel()
    outliers = cp._sliders._sliders[4]
    assert outliers.value_text() == "5%"
    assert cp._sliders._sliders[0].value_text() == "20"


def test_generate_click_on_the_drawn_button():
    scene = EDAScene()
    scene.draw(pygame.Surface((1024, 768)))
    pos = scene._controls._btn_rect.center
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    assert scene._results._result is not None


def test_help_names_the_colour_that_is_drawn():
    from cognitive_data_arcade.games.eda.scene import _HELP_LINES

    texts = [text for text, _ in _HELP_LINES]
    assert [t for t in texts if "Pomarańczow" in t] == []
    assert any("Żółte słupki" in t for t in texts)


def _open_help() -> tuple[EDAScene, pygame.Surface]:
    scene = EDAScene()
    surface = pygame.Surface((1024, 768))
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_h, mod=0, unicode="h"))
    return scene, surface


def _lowest_text_row(surface: pygame.Surface, x0: int, x1: int) -> int:
    """Lowest row holding light text pixels between x0 and x1."""
    for y in range(surface.get_height() - 1, -1, -1):
        for x in range(x0, x1):
            r, g, b, *_ = surface.get_at((x, y))
            if r > 120 and g > 120 and b > 120:
                return y
    return -1


def test_help_text_fills_the_panel():
    from cognitive_data_arcade.games.eda.scene import _OVERLAY_RECT as panel

    scene, surface = _open_help()
    scene.draw(surface)
    # Text runs to within two lines of the panel's bottom, not two thirds of the way.
    lowest = _lowest_text_row(surface, panel.x + 16, panel.right - 24)
    assert lowest >= panel.bottom - 60


def test_help_scrolls_to_its_last_line_and_stops():
    from cognitive_data_arcade.games.eda.scene import _HELP_LINES, _visible_count

    scene, _ = _open_help()
    for _ in range(200):
        scene.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1))
    scroll = scene._help_scroll
    # The last line is on screen, and one step less would not show it.
    assert scroll + _visible_count(_HELP_LINES, scroll) == len(_HELP_LINES)
    assert scroll - 1 + _visible_count(_HELP_LINES, scroll - 1) < len(_HELP_LINES)


@pytest.mark.parametrize("key", [pygame.K_h, pygame.K_l])
def test_overlay_footer_hint_is_readable(key: int) -> None:
    # The footer says how to close the panel, so the dimming overlay must not cover it.
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.ui.widgets import key_hints_size

    scene = EDAScene()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))
    surface = pygame.Surface((1024, 768))
    scene.draw(surface)
    w, h = key_hints_size(scene._footer_items())
    area = pygame.Rect(0, 0, w, h)
    area.center = (512, 768 - 24)
    brightest = max(
        (
            tuple(surface.get_at((x, y)))[:3]
            for x in range(area.left, area.right)
            for y in range(area.top, area.bottom)
        ),
        key=sum,
    )
    assert colors.contrast_ratio(brightest, colors.CANVAS) >= 4.5


def test_eda_slider_pixels_unchanged_by_draw_slider() -> None:
    """Characterisation: the EDA slider looks exactly as before the shared helper."""
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.engine.fonts import get_font_px
    from cognitive_data_arcade.games.eda.ui_controls import _SLIDER_SPECS
    from tests.stimulus_pixels import region_bytes

    spec = _SLIDER_SPECS[0]
    x, y, w = 30, 80, 280
    slider = Slider(spec, x, y, w)
    slider.focused = True
    drawn = pygame.Surface((420, 160))
    drawn.fill(colors.CANVAS)
    slider.draw(drawn)

    ref = pygame.Surface((420, 160))
    ref.fill(colors.CANVAS)
    ref.blit(get_font_px(13, "medium").render(spec.label, True, colors.TEXT_2), (x, y))
    ty = y + 28
    pygame.draw.rect(ref, colors.SURFACE_2, (x, ty - 2, w, 4), border_radius=2)
    ratio = (spec.default - spec.min_val) / max(1, spec.max_val - spec.min_val)
    tx = x + round(ratio * w)
    pygame.draw.rect(ref, colors.ACCENT, (x, ty - 2, tx - x, 4), border_radius=2)
    pygame.draw.circle(ref, colors.ACCENT, (tx, ty), 8)
    value = get_font_px(15).render(str(spec.default), True, colors.TEXT)
    ref.blit(value, (x + w + 12, ty - value.get_height() // 2))

    area = pygame.Rect(0, 0, 420, 160)
    assert region_bytes(drawn, area) == region_bytes(ref, area)
