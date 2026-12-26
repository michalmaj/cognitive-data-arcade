"""Shared drawing for the level pickers shown before a game starts.

Every picker draws the same parts: a title, rows of choice tiles with an eyebrow label,
a bar marking the row the arrow keys move in, a primary "Graj" button and key hints.
The scenes keep their own state and event handling; this module only fixes the look
and the geometry, so a click always lands on what is drawn.
"""

from __future__ import annotations

from collections.abc import Sequence

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.ui.widgets import (
    KeyItem,
    button_size,
    draw_button,
    draw_eyebrow,
    draw_key_hints,
)

TILE_W, TILE_H = 190, 90
TILE_GAP = 14  # four tiles fit inside the 1024 px canvas
TILES_X = 188
TITLE_Y = 72
PLAY_GAP = 40  # from the bottom of the last row to the play button

_TILE_RADIUS = 9
_TITLE_PX = 24
_NAME_PX = 16
_DESC_PX = 13
_LABEL_X = 24
_ACTIVE_BAR = (3, 20)
_FOOTER_FROM_BOTTOM = 40

# Easy / medium / hard names keep their semantic colours, as in Feature Hunter.
DIFF_COLORS: tuple[colors.RGB, colors.RGB, colors.RGB] = (
    colors.DONE,
    colors.PUZZLE,
    colors.ERROR,
)


def tile_rect(col: int, row_y: int) -> pygame.Rect:
    """The tile in column *col* of the row whose top is *row_y*."""
    return pygame.Rect(TILES_X + col * (TILE_W + TILE_GAP), row_y, TILE_W, TILE_H)


def draw_title(surface: pygame.Surface, text: str) -> None:
    """The picker title: the game's name, 24 px SemiBold, above the tiles."""
    title = get_font_px(_TITLE_PX, "semibold").render(text, True, colors.TEXT)
    surface.blit(title, (TILES_X, TITLE_Y))


def draw_row_label(surface: pygame.Surface, text: str, row_y: int) -> None:
    """An eyebrow naming the row, left of the tiles and centred on them."""
    draw_eyebrow(surface, (_LABEL_X, row_y + TILE_H // 2 - 7), text)


def draw_active_row(surface: pygame.Surface, row_y: int) -> None:
    """The accent bar left of the row the arrow keys currently move in."""
    w, h = _ACTIVE_BAR
    pygame.draw.rect(surface, colors.ACCENT, (TILES_X - 12, row_y + (TILE_H - h) // 2, w, h))


def draw_tile_frame(
    surface: pygame.Surface,
    rect: pygame.Rect,
    *,
    selected: bool,
    hovered: bool,
    disabled: bool = False,
) -> colors.RGB:
    """Draw a tile's background and outline; returns the colour for its main text.

    Selected: ACCENT_BG with a 2 px ACCENT_LIGHT outline (text TEXT). Hovered: SURFACE_2.
    Otherwise SURFACE with a 1 px LINE outline (text TEXT_2). Disabled tiles ignore
    *selected* and *hovered* and get TEXT_3 text.
    """
    if selected and not disabled:
        pygame.draw.rect(surface, colors.ACCENT_BG, rect, border_radius=_TILE_RADIUS)
        pygame.draw.rect(surface, colors.ACCENT_LIGHT, rect, 2, border_radius=_TILE_RADIUS)
        return colors.TEXT
    fill = colors.SURFACE_2 if hovered and not disabled else colors.SURFACE
    pygame.draw.rect(surface, fill, rect, border_radius=_TILE_RADIUS)
    pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_TILE_RADIUS)
    return colors.TEXT_3 if disabled else colors.TEXT_2


def draw_choice_tile(
    surface: pygame.Surface,
    rect: pygame.Rect,
    name: str,
    desc: str,
    *,
    selected: bool,
    hovered: bool,
    name_color: colors.RGB | None = None,
    disabled: bool = False,
) -> None:
    """One choice: a name over a one-line description.

    The frame follows `draw_tile_frame`. *name_color* (e.g. a difficulty colour)
    overrides the name colour of an enabled tile; a disabled tile draws all its text
    in TEXT_3.
    """
    text_color = draw_tile_frame(
        surface, rect, selected=selected, hovered=hovered, disabled=disabled
    )
    if disabled:
        desc_color = colors.TEXT_3
    else:
        desc_color = colors.TEXT_2
        if name_color is not None:
            text_color = name_color

    max_w = rect.w - 12
    name_font = get_font_px(_NAME_PX, "semibold")
    desc_font = get_font_px(_DESC_PX)
    name_s = name_font.render(fit_text(name_font, name, max_w), True, text_color)
    desc_s = desc_font.render(fit_text(desc_font, desc, max_w), True, desc_color)
    gap = 8
    top = rect.centery - (name_s.get_height() + gap + desc_s.get_height()) // 2
    surface.blit(name_s, name_s.get_rect(midtop=(rect.centerx, top)))
    surface.blit(desc_s, desc_s.get_rect(midtop=(rect.centerx, top + name_s.get_height() + gap)))


def play_button_rect(last_row_y: int, label: str) -> pygame.Rect:
    """Where the primary play button sits: under the last row, aligned with the tiles."""
    return pygame.Rect((TILES_X, last_row_y + TILE_H + PLAY_GAP), button_size(label, "Enter"))


def draw_play_button(surface: pygame.Surface, last_row_y: int, label: str) -> pygame.Rect:
    """Draw the primary play button with its Enter keycap; returns its rect."""
    return draw_button(
        surface, play_button_rect(last_row_y, label).topleft, label, "primary", "Enter"
    )


def draw_footer(surface: pygame.Surface, items: Sequence[KeyItem]) -> None:
    """Key hints centred near the bottom edge."""
    w, h = surface.get_size()
    draw_key_hints(surface, (w // 2, h - _FOOTER_FROM_BOTTOM), items)
