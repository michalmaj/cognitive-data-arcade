"""How Recommendation Bubble shows its five categories: a colour, a name, profile bars.

The colours say only "which category" (the Semantic Space five-category palette); every
bar, tile and slot also shows the category's name, so colour is never the only label.
"""

from __future__ import annotations

import math

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.games.recommendation_bubble.game_state import CATEGORIES
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button, draw_eyebrow, draw_mini_bar

CATEGORY_COLORS: dict[str, colors.RGB] = {
    "SPORT": colors.mix(colors.ACCENT_LIGHT, colors.ERROR, 0.5),
    "POLITYKA": colors.DONE,
    "NAUKA": colors.LAB,
    "MUZYKA": colors.PUZZLE,
    "MODA": colors.ACCENT_LIGHT,
}
CATEGORY_LABELS: dict[str, str] = {
    "SPORT": "Sport",
    "POLITYKA": "Polityka",
    "NAUKA": "Nauka",
    "MUZYKA": "Muzyka",
    "MODA": "Moda",
}

SWATCH = 10
_SWATCH_GAP = 8
_NAME_W = 84
_PCT_W = 52
_ROW_PX = 14
_BAR_MAX_H = 14


def percent(frac: float) -> str:
    return f"{round(frac * 100)}%"


def draw_swatch(surface: pygame.Surface, pos: tuple[int, int], cat: str) -> None:
    """The category's colour as a small rounded square with its top-left at *pos*."""
    rect = pygame.Rect(pos[0], pos[1], SWATCH, SWATCH)
    pygame.draw.rect(surface, CATEGORY_COLORS[cat], rect, border_radius=3)


def draw_label(
    surface: pygame.Surface,
    pos: tuple[int, int],
    cat: str,
    *,
    px: int = 15,
    color: colors.RGB = colors.TEXT,
) -> pygame.Rect:
    """A swatch and the category's name, vertically centred on *pos*'s y; the text's rect."""
    text = get_font_px(px, "medium").render(CATEGORY_LABELS[cat], True, color)
    x, cy = pos
    draw_swatch(surface, (x, cy - SWATCH // 2), cat)
    return surface.blit(text, (x + SWATCH + _SWATCH_GAP, cy - text.get_height() // 2))


def draw_profile_bars(
    surface: pygame.Surface, rect: pygame.Rect, profile: dict[str, float]
) -> None:
    """Five rows in *rect*: the name, a bar in the category colour, the share in TEXT."""
    row_h = rect.h // len(CATEGORIES)
    bar_h = min(_BAR_MAX_H, row_h - 8)
    name_font = get_font_px(_ROW_PX)
    pct_font = get_font_px(_ROW_PX, "medium")
    track_x = rect.x + _NAME_W
    track_w = rect.w - _NAME_W - _PCT_W
    for i, cat in enumerate(CATEGORIES):
        cy = rect.y + i * row_h + row_h // 2
        name = name_font.render(CATEGORY_LABELS[cat], True, colors.TEXT_2)
        surface.blit(name, (rect.x, cy - name.get_height() // 2))
        track = pygame.Rect(track_x, cy - bar_h // 2, track_w, bar_h)
        pygame.draw.rect(surface, colors.SURFACE_2, track, border_radius=bar_h // 2)
        share = min(1.0, max(0.0, profile.get(cat, 0.0)))
        fill_w = round(track_w * share)
        if fill_w > 0:
            fill = pygame.Rect(track_x, track.y, max(fill_w, bar_h), bar_h)
            pygame.draw.rect(surface, CATEGORY_COLORS[cat], fill, border_radius=bar_h // 2)
        value = pct_font.render(percent(share), True, colors.TEXT)
        surface.blit(value, (rect.right - value.get_width(), cy - value.get_height() // 2))


def diversity_text(d: float) -> str:
    """Diversity as shown: whole percent, cut down as the curator points are."""
    return f"{int(d * 100)}%"


# --- the act screens ----------------------------------------------------------------------

TOTAL_ACTS = 3
ROLE_NAMES = {1: "Użytkownik", 2: "Kurator", 3: "Algorytm"}
DIVERSITY_NOTE = "1 − udział największej kategorii"

PAD = 16
X = COLUMN.x + PAD
RIGHT = COLUMN.right - PAD
TOP = CARD.y + PAD + EYEBROW_GAP  # the first row under the card's eyebrow
SECTION_GAP = 20
_ROLE_PX = 20
_STAT_PX = 15
_NOTE_PX = 13
_CLOCK_BAR_H = 6
_TILE_RADIUS = 10


def bar_title(act: int, suffix: str = "") -> str:
    return f"Akt {act} / {TOTAL_ACTS} · {ROLE_NAMES[act]}{suffix}"


def draw_act_bar(surface: pygame.Surface, act: int, score: int, suffix: str = "") -> None:
    draw_round_bar(surface, bar_title(act, suffix), act - 1, TOTAL_ACTS, score)


def draw_role(surface: pygame.Surface, act: int, instruction: str) -> int:
    """The column card, eyebrow "Rola", the role and its instruction; the y under them."""
    y = draw_card(surface, COLUMN, "Rola")
    role = get_font_px(_ROLE_PX, "semibold").render(ROLE_NAMES[act], True, colors.TEXT)
    y = surface.blit(role, (X, y)).bottom + 6
    return draw_paragraph(surface, instruction, (X, y), RIGHT - X) + SECTION_GAP


def clock_text(ms_left: float) -> str:
    seconds = max(0, math.ceil(ms_left / 1000))
    return f"{seconds // 60}:{seconds % 60:02d}"


def draw_clock(surface: pygame.Surface, y: int, left_ms: float, total_ms: float) -> int:
    """Eyebrow "Czas", "0:42" and a thin bar; the y under them plus the section gap."""
    draw_eyebrow(surface, (X, y), "Czas")
    clock = draw_key_value(surface, (X, y + EYEBROW_GAP), clock_text(left_ms))
    bar = pygame.Rect(X, clock.bottom + 6, RIGHT - X, _CLOCK_BAR_H)
    frac = left_ms / total_ms if total_ms > 0 else 0.0
    draw_mini_bar(surface, bar, frac, colors.ACCENT_LIGHT)
    return bar.bottom + SECTION_GAP


def draw_stat(surface: pygame.Surface, y: int, eyebrow: str, value: str) -> int:
    """An eyebrow and a 15 px TEXT value; the y under them plus the section gap."""
    draw_eyebrow(surface, (X, y), eyebrow)
    text = get_font_px(_STAT_PX, "medium").render(value, True, colors.TEXT)
    return surface.blit(text, (X, y + EYEBROW_GAP)).bottom + SECTION_GAP


def draw_key_stat(surface: pygame.Surface, y: int, eyebrow: str, value: str, note: str) -> int:
    """An eyebrow, a 28 px key value and a 13 px note; the y under them plus the gap."""
    draw_eyebrow(surface, (X, y), eyebrow)
    value_rect = draw_key_value(surface, (X, y + EYEBROW_GAP), value)
    y = value_rect.bottom + 4
    if note:
        y = draw_paragraph(surface, note, (X, y), RIGHT - X, px=_NOTE_PX, color=colors.TEXT_3)
    return y + SECTION_GAP


def draw_note(surface: pygame.Surface, y: int, text: str) -> int:
    return draw_paragraph(surface, text, (X, y), RIGHT - X, px=_NOTE_PX) + SECTION_GAP


def done_rect() -> pygame.Rect:
    """ "Gotowe" at the bottom of the column."""
    return button_row([("Gotowe", None)], RIGHT, COLUMN.bottom - PAD - BUTTON_H)[0]


def draw_done(surface: pygame.Surface) -> None:
    draw_button(surface, done_rect().topleft, "Gotowe", "secondary")


def draw_tile(
    surface: pygame.Surface, rect: pygame.Rect, *, hover: bool = False, selected: bool = False
) -> None:
    """A clickable tile: SURFACE_2 with a LINE border, ACCENT when hovered or selected."""
    pygame.draw.rect(surface, colors.SURFACE_2, rect, border_radius=_TILE_RADIUS)
    if selected:
        border, width = colors.ACCENT_LIGHT, 2
    elif hover:
        border, width = colors.ACCENT_BORDER, 1
    else:
        border, width = colors.LINE, 1
    pygame.draw.rect(surface, border, rect, width, border_radius=_TILE_RADIUS)


def grid_rect(
    idx: int, *, top: int = TOP, cols: int = 2, h: int = 80, gap: int = 12
) -> pygame.Rect:
    """Tile *idx* of a grid filling the card's inner width from *top*."""
    inner = CARD.w - 2 * PAD
    w = (inner - (cols - 1) * gap) // cols
    col, row = idx % cols, idx // cols
    return pygame.Rect(CARD.x + PAD + col * (w + gap), top + row * (h + gap), w, h)
