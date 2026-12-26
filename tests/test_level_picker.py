"""The shared level-picker drawing: tile geometry, tile states and the play button."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.ui.level_picker import (
    draw_choice_tile,
    play_button_rect,
    tile_rect,
)
from cognitive_data_arcade.ui.widgets import BUTTON_H


def test_tiles_in_a_row_are_spaced_by_the_gap() -> None:
    a, b = tile_rect(0, 180), tile_rect(1, 180)
    assert a.size == (190, 90)
    assert a.x == 188
    assert b.x == a.right + 14


def test_selected_tile_is_accent_bg_with_light_outline() -> None:
    pygame.init()
    surf = pygame.Surface((400, 200))
    rect = pygame.Rect(10, 10, 190, 90)
    draw_choice_tile(surf, rect, "Łatwy", "2 kolory", selected=True, hovered=False)
    assert tuple(surf.get_at((rect.x + 1, rect.centery)))[:3] == colors.ACCENT_LIGHT
    assert tuple(surf.get_at((rect.x + 8, rect.y + 8)))[:3] == colors.ACCENT_BG


def test_hovered_tile_is_surface_2() -> None:
    pygame.init()
    surf = pygame.Surface((400, 200))
    rect = pygame.Rect(10, 10, 190, 90)
    draw_choice_tile(surf, rect, "Łatwy", "2 kolory", selected=False, hovered=True)
    assert tuple(surf.get_at((rect.x + 8, rect.y + 8)))[:3] == colors.SURFACE_2


def test_disabled_tile_ignores_hover() -> None:
    pygame.init()
    surf = pygame.Surface((400, 200))
    rect = pygame.Rect(10, 10, 190, 90)
    draw_choice_tile(
        surf, rect, "Moje dane", "brak sesji", selected=False, hovered=True, disabled=True
    )
    assert tuple(surf.get_at((rect.x + 8, rect.y + 8)))[:3] == colors.SURFACE


def test_play_button_sits_under_the_last_row() -> None:
    pygame.init()
    rect = play_button_rect(360, "Graj")
    assert rect.topleft == (188, 360 + 90 + 40)
    assert rect.h == BUTTON_H
