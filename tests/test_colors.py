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
