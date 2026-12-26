"""Shared layout of the per-session analysis screens.

Every analysis screen has the same shape: an eyebrow and a title at the top, the chart
in a card on the left, a column of statistic tiles on the right and key hints at the
bottom. One tile can be the *key* tile, the number the lesson is about (for example
the Stroop effect), drawn with the accent colours.

The formatters turn the analytics floats into tile text and show "—" when a value
could not be computed (NaN), for example the effect of a session with one condition.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import pygame
from matplotlib.figure import Figure

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.ui.widgets import KeyItem, draw_eyebrow, draw_key_hints

CHART_CARD = pygame.Rect(24, 96, 640, 604)
CHART_SIZE = (624, 588)
STATS_X = 688
STATS_W = 312
TILE_H = 88
TILE_GAP = 12

_CHART_INSET = 8
_RADIUS = 12
_TILE_PAD = 16
_FOOTER_CENTER = (512, 740)
_MISSING = "—"
_MINUS = "−"


@dataclass(frozen=True)
class StatTile:
    """One statistic on an analysis screen; *key* marks the number the lesson is about."""

    label: str
    value: str
    key: bool = False


def tile_rects(n: int) -> list[pygame.Rect]:
    """Rects of *n* statistic tiles stacked down the right column from the chart's top."""
    return [
        pygame.Rect(STATS_X, CHART_CARD.top + i * (TILE_H + TILE_GAP), STATS_W, TILE_H)
        for i in range(n)
    ]


def _draw_tile(surface: pygame.Surface, rect: pygame.Rect, tile: StatTile) -> None:
    fill = colors.ACCENT_BG if tile.key else colors.SURFACE
    border = colors.ACCENT_BORDER if tile.key else colors.LINE
    value_color = colors.ACCENT_LIGHT if tile.key else colors.TEXT
    pygame.draw.rect(surface, fill, rect, border_radius=_RADIUS)
    pygame.draw.rect(surface, border, rect, 1, border_radius=_RADIUS)
    inner_w = rect.w - 2 * _TILE_PAD
    label_font = get_font_px(13, "regular")
    value_font = get_font_px(24, "semibold")
    label = label_font.render(fit_text(label_font, tile.label, inner_w), True, colors.TEXT_2)
    value = value_font.render(fit_text(value_font, tile.value, inner_w), True, value_color)
    surface.blit(label, (rect.x + _TILE_PAD, rect.y + 14))
    surface.blit(value, (rect.x + _TILE_PAD, rect.bottom - 14 - value.get_height()))


def draw_analysis_screen(
    surface: pygame.Surface,
    eyebrow: str,
    title: str,
    chart: pygame.Surface,
    tiles: Sequence[StatTile],
    footer: Sequence[KeyItem],
) -> None:
    """Draw a whole analysis screen: header, chart card, statistic tiles and key hints."""
    surface.fill(colors.CANVAS)
    draw_eyebrow(surface, (24, 24), eyebrow)
    title_font = get_font_px(24, "semibold")
    title_w = surface.get_width() - 48
    surface.blit(
        title_font.render(fit_text(title_font, title, title_w), True, colors.TEXT), (24, 44)
    )

    pygame.draw.rect(surface, colors.SURFACE, CHART_CARD, border_radius=_RADIUS)
    pygame.draw.rect(surface, colors.LINE, CHART_CARD, 1, border_radius=_RADIUS)
    surface.blit(chart, (CHART_CARD.x + _CHART_INSET, CHART_CARD.y + _CHART_INSET))

    for rect, tile in zip(tile_rects(len(tiles)), tiles, strict=True):
        _draw_tile(surface, rect, tile)

    if footer:
        draw_key_hints(surface, _FOOTER_CENTER, footer)


def _missing(v: float) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def fmt_ms(v: float) -> str:
    """A time in whole milliseconds, e.g. "412 ms"; "—" when *v* is NaN."""
    return _MISSING if _missing(v) else f"{v:.0f} ms"


def fmt_signed_ms(v: float) -> str:
    """A time difference with its sign, e.g. "+96 ms" or "−17 ms"; "—" when *v* is NaN."""
    if _missing(v):
        return _MISSING
    rounded = round(v)
    sign = "+" if rounded >= 0 else _MINUS
    return f"{sign}{abs(rounded)} ms"


def fmt_pct(v: float) -> str:
    """A proportion 0..1 as a whole percentage, e.g. "90%"; "—" when *v* is NaN."""
    return _MISSING if _missing(v) else f"{v * 100:.0f}%"


def fmt_num(v: float, digits: int = 2) -> str:
    """A plain number with a decimal dot, e.g. "0.88"; "—" when *v* is NaN."""
    return _MISSING if _missing(v) else f"{v:.{digits}f}"


def chart_colors(n: int) -> tuple[str, ...]:
    """Bar colours for *n* conditions: the first condition, (the neutral one), the second."""
    palette = (
        (colors.ACCENT_LIGHT, colors.LAB)
        if n == 2
        else (colors.ACCENT_LIGHT, colors.TEXT_3, colors.LAB)
    )
    return tuple(mpl_color(c) for c in palette)


def render_chart(fig: Figure) -> pygame.Surface:
    """Style every axis of *fig* with the app tokens and render it at CHART_SIZE.

    The builders lay the figure out for their own figsize; it is laid out again at the
    chart size so the margins fit the card.
    """
    for ax in fig.axes:
        style_axes(ax)
    fig.set_size_inches(CHART_SIZE[0] / fig.dpi, CHART_SIZE[1] / fig.dpi)
    fig.tight_layout()
    return figure_to_surface(fig, CHART_SIZE)
