"""fit_text: cut a label with an ellipsis so it fits a width."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine.fonts import fit_text, get_font


def test_fit_text_keeps_short_text() -> None:
    pygame.init()
    font = get_font(18)
    assert fit_text(font, "MODUŁ 3 · STATYSTYKA", 400) == "MODUŁ 3 · STATYSTYKA"


def test_fit_text_cuts_long_text_with_ellipsis() -> None:
    pygame.init()
    font = get_font(18)
    out = fit_text(font, "MODUŁ 2 · EKSPERYMENTY KOGNITYWNE", 200)
    assert out.endswith("…")
    assert font.size(out)[0] <= 200


def test_menu_uses_the_shared_fit_text() -> None:
    from cognitive_data_arcade.ui import menu

    assert not hasattr(menu, "_fit_text")
