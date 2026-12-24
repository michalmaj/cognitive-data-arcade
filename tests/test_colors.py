"""Design tokens and readable secondary text."""

from __future__ import annotations

import pytest

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.colors import (
    BG,
    CANVAS,
    DIM,
    READING,
    SURFACE,
    TEXT,
    TEXT_2,
    TEXT_3,
)
from tools.gallery import contrast_ratio


def test_dim_is_text3() -> None:
    assert DIM == TEXT_3 == (129, 136, 180)


@pytest.mark.parametrize(
    "name,value",
    [
        ("CANVAS", (13, 15, 26)),
        ("SURFACE", (22, 24, 40)),
        ("SURFACE_2", (30, 32, 56)),
        ("LINE", (35, 38, 63)),
        ("ACCENT", (99, 102, 241)),
        ("ACCENT_LIGHT", (129, 140, 248)),
        ("ACCENT_BG", (22, 26, 61)),
        ("ACCENT_BORDER", (59, 63, 143)),
        ("KEYCAP_BORDER", (58, 62, 99)),
        ("TEXT", (240, 241, 255)),
        ("TEXT_2", (163, 169, 209)),
        ("TEXT_3", (129, 136, 180)),
        ("READING", (217, 220, 245)),
        ("DONE", (74, 222, 128)),
        ("LAB", (34, 211, 238)),
        ("PUZZLE", (251, 191, 36)),
    ],
)
def test_token_values(name: str, value: tuple[int, int, int]) -> None:
    assert getattr(colors, name) == value


@pytest.mark.parametrize("fg", [TEXT, TEXT_2, TEXT_3, DIM, READING])
@pytest.mark.parametrize("bg", [BG, CANVAS, SURFACE])
def test_text_tokens_pass_aa(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> None:
    assert contrast_ratio(fg, bg) >= 4.5


@pytest.mark.parametrize("bg", [BG, CANVAS, SURFACE, (18, 18, 42), (22, 30, 50)])
def test_purple_text_passes_aa_on_dark_panels(bg: tuple[int, int, int]) -> None:
    assert contrast_ratio(colors.PURPLE, bg) >= 4.5


def test_emotion_classifier_buttons_keep_white_label_readable() -> None:
    from cognitive_data_arcade.games.emotion_classifier import phase_round, phase_session_result

    for mod in (phase_round, phase_session_result):
        assert contrast_ratio(colors.WHITE, mod._BUTTON_FILL) >= 4.5


def test_engine_contrast_ratio_matches_wcag_extremes() -> None:
    assert colors.contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0)
    assert colors.contrast_ratio((99, 102, 241), (99, 102, 241)) == pytest.approx(1.0)


def test_gallery_uses_the_engine_contrast_ratio() -> None:
    assert contrast_ratio is colors.contrast_ratio


def test_readable_on_keeps_a_colour_that_already_passes() -> None:
    assert colors.readable_on(TEXT_2, BG) == TEXT_2


@pytest.mark.parametrize(
    "fg,bg",
    [
        ((99, 102, 241), BG),  # indigo label on the dark canvas
        ((100, 100, 140), BG),  # old grey hint
        ((240, 240, 240), (46, 204, 113)),  # white number on a bright green fill
        ((231, 76, 60), (44, 62, 80)),  # red label on a slate button
    ],
)
def test_readable_on_returns_a_passing_shade(
    fg: tuple[int, int, int], bg: tuple[int, int, int]
) -> None:
    out = colors.readable_on(fg, bg)
    assert colors.contrast_ratio(out, bg) >= 4.5


def test_readable_on_moves_as_little_as_possible() -> None:
    out = colors.readable_on((99, 102, 241), BG)
    # a lighter indigo, still bluest channel first
    assert out[2] > out[1] and out[2] > out[0]
    assert all(o >= i for o, i in zip(out, (99, 102, 241)))


def test_readable_on_honours_a_lower_minimum_for_large_text() -> None:
    assert colors.readable_on((99, 102, 241), (10, 10, 20), minimum=3.0) == (99, 102, 241)


def test_error_token_reads_on_dark_surfaces() -> None:
    for bg in (colors.CANVAS, colors.SURFACE, colors.SURFACE_2):
        assert colors.contrast_ratio(colors.ERROR, bg) >= 4.5


def test_mix_endpoints_and_midpoint() -> None:
    assert colors.mix(colors.SURFACE, colors.ACCENT, 0) == colors.SURFACE
    assert colors.mix(colors.SURFACE, colors.ACCENT, 1) == colors.ACCENT
    assert colors.mix((0, 0, 0), (100, 200, 50), 0.5) == (50, 100, 25)
