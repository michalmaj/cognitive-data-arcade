"""Font loading: Inter weights, the legacy size rule, the explicit px API, fallbacks."""

from __future__ import annotations

import shutil
from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine import fonts
from cognitive_data_arcade.engine.assets import assets_dir
from cognitive_data_arcade.engine.fonts import (
    get_font,
    get_font_medium,
    get_font_px,
    legacy_px,
    reset,
)


@pytest.fixture
def font_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, int]]:
    """Record (file name, px) of every bundled font pygame is asked to load."""
    calls: list[tuple[str, int]] = []
    real = pygame.font.Font

    def _record(path: object, size: int) -> pygame.font.Font:
        calls.append((Path(str(path)).name, size))
        return real(path, size)

    monkeypatch.setattr(pygame.font, "Font", _record)
    return calls


@pytest.mark.parametrize(
    "size,px",
    [
        (10, 13),
        (14, 13),
        (15, 13),
        (16, 14),
        (18, 15),
        (20, 16),
        (26, 21),
        (30, 24),
        (38, 29),
        (52, 39),
    ],
)
def test_legacy_px(size: int, px: int) -> None:
    assert legacy_px(size) == px


def test_weights_and_sizes_loaded(font_calls: list[tuple[str, int]]) -> None:
    get_font(20)
    get_font(26)
    get_font_medium(20)
    get_font_medium(30)
    get_font_px(17)
    get_font_px(16, "semibold")
    assert font_calls == [
        ("Inter-Regular.ttf", 16),
        ("Inter-SemiBold.ttf", 21),
        ("Inter-Medium.ttf", 16),
        ("Inter-SemiBold.ttf", 24),
        ("Inter-Regular.ttf", 17),
        ("Inter-SemiBold.ttf", 16),
    ]


def test_cache_distinguishes_weight() -> None:
    assert get_font(20) is get_font(20)
    assert get_font(20) is not get_font_medium(20)


def test_fallback_when_bundled_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(fonts, "_FONT_DIR", tmp_path)
    assert isinstance(get_font(20), pygame.font.Font)
    assert isinstance(get_font_px(16, "medium"), pygame.font.Font)


def test_missing_weight_falls_back_to_regular(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, font_calls: list[tuple[str, int]]
) -> None:
    shutil.copy(assets_dir() / "fonts" / "Inter-Regular.ttf", tmp_path)
    monkeypatch.setattr(fonts, "_FONT_DIR", tmp_path)
    get_font_px(16, "medium")
    assert font_calls == [("Inter-Regular.ttf", 16)]


def test_reset_clears_cache() -> None:
    first = get_font(20)
    reset()
    assert get_font(20) is not first


def test_space_grotesk_removed() -> None:
    assert not list((assets_dir() / "fonts").glob("SpaceGrotesk*"))
