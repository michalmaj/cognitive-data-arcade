"""Menu text that must fit next to other elements after the typography change."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine.fonts import get_font


def test_fit_text_keeps_short_text() -> None:
    from cognitive_data_arcade.ui.menu import _fit_text

    pygame.init()
    font = get_font(18)
    assert _fit_text(font, "MODUŁ 3 · STATYSTYKA", 400) == "MODUŁ 3 · STATYSTYKA"


def test_fit_text_cuts_long_text_with_ellipsis() -> None:
    from cognitive_data_arcade.ui.menu import _fit_text

    pygame.init()
    font = get_font(18)
    out = _fit_text(font, "MODUŁ 2 · EKSPERYMENTY KOGNITYWNE", 200)
    assert out.endswith("…")
    assert font.size(out)[0] <= 200
