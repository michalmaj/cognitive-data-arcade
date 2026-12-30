"""The round bar, screen geometry and results table shared by the round games.

A 48 px bar across the top: the round and scenario on the left, one dot per round in the
middle and the running score on the right. The scenes keep their own state; this module
only draws, and gives the geometry their round and result screens share.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, NamedTuple

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.ui.phase_bar import BAR_H
from cognitive_data_arcade.ui.widgets import button_size, draw_mark, wrap_text

__all__ = [
    "BAR_H",
    "CARD",
    "COLUMN",
    "FOOTER_Y",
    "TABLE_ROW_H",
    "Column",
    "button_row",
    "draw_paragraph",
    "column_edges",
    "dot_centers",
    "draw_column_marks",
    "draw_option",
    "draw_round_bar",
    "draw_table",
    "percent_chart",
]

CARD = pygame.Rect(24, 64, 632, 648)  # the plot or chart card of a round screen
COLUMN = pygame.Rect(672, 64, 328, 648)  # the side column of a round screen
FOOTER_Y = 740  # the centre of the footer hint row

TABLE_ROW_H = 28

_W = 1024
_SIDE = 24
_TITLE_PX = 16
_SCORE_PX = 15
_DOT_R = 5
_DOT_STEP = 16
_TITLE_GAP = 16  # the least room between the title and the first dot
_SCORE_GAP = 6
_HEADER_PX = 13
_CELL_PX = 14
_COL_GAP = 16
_BUTTON_GAP = 10
_PARAGRAPH_PX = 14
_MARK = 14
_OPTION_PX = 15
_OPTION_RADIUS = 8
_CHART_DPI = 100


def dot_centers(total: int) -> list[tuple[int, int]]:
    """The centres of the bar's round dots, centred on the screen."""
    x0 = _W // 2 - (total - 1) * _DOT_STEP // 2
    return [(x0 + i * _DOT_STEP, BAR_H // 2) for i in range(total)]


def draw_round_bar(
    surface: pygame.Surface,
    title: str,
    round_idx: int,
    total: int,
    score: int | None,
    *,
    finished: bool = False,
) -> None:
    """Draw the bar for round *round_idx* (0-based) of *total*, or a finished session.

    A *score* of None draws no "Wynik" at all, for a game without a points total.
    """
    pygame.draw.rect(surface, colors.CANVAS, (0, 0, _W, BAR_H))
    pygame.draw.line(surface, colors.LINE, (0, BAR_H - 1), (_W - 1, BAR_H - 1))

    centers = dot_centers(total)
    for i, center in enumerate(centers):
        if finished or i < round_idx:
            color = colors.ACCENT
        elif i == round_idx:
            color = colors.ACCENT_LIGHT
        else:
            color = colors.SURFACE_2
        pygame.draw.circle(surface, color, center, _DOT_R)

    title_font = get_font_px(_TITLE_PX, "semibold")
    max_w = centers[0][0] - _DOT_R - _TITLE_GAP - _SIDE
    rendered = title_font.render(fit_text(title_font, title, max_w), True, colors.TEXT)
    surface.blit(rendered, (_SIDE, (BAR_H - rendered.get_height()) // 2))

    if score is None:
        return
    font = get_font_px(_SCORE_PX)
    value = get_font_px(_SCORE_PX, "medium").render(f"{score} pkt", True, colors.TEXT)
    label = font.render("Wynik", True, colors.TEXT_2)
    x = _W - _SIDE - value.get_width()
    surface.blit(value, (x, (BAR_H - value.get_height()) // 2))
    surface.blit(label, (x - _SCORE_GAP - label.get_width(), (BAR_H - label.get_height()) // 2))


class Column(NamedTuple):
    header: str
    width: int
    align: Literal["left", "right"]


def column_edges(x: int, columns: Sequence[Column]) -> list[tuple[int, int]]:
    """Each column's (left, right), laid out from *x* with a 16 px gap."""
    edges = []
    for col in columns:
        edges.append((x, x + col.width))
        x += col.width + _COL_GAP
    return edges


def _blit_cell(
    surface: pygame.Surface, rendered: pygame.Surface, edge: tuple[int, int], align: str, y: int
) -> None:
    left, right = edge
    x = left if align == "left" else right - rendered.get_width()
    surface.blit(rendered, (x, y))


def draw_table(
    surface: pygame.Surface,
    pos: tuple[int, int],
    columns: Sequence[Column],
    rows: Sequence[Sequence[str]],
    *,
    key_col: int | None = None,
) -> pygame.Rect:
    """Draw a results table at *pos*; an empty cell draws nothing. Returns its rect."""
    x, y = pos
    edges = column_edges(x, columns)
    right = edges[-1][1] if edges else x
    header_font = get_font_px(_HEADER_PX, "medium")
    for col, edge in zip(columns, edges, strict=True):
        _blit_cell(surface, header_font.render(col.header, True, colors.TEXT_3), edge, col.align, y)
    y += TABLE_ROW_H - 6
    pygame.draw.line(surface, colors.LINE, (x, y), (right, y))
    y += 6

    cell_font = get_font_px(_CELL_PX)
    for row in rows:
        for i, (col, edge, cell) in enumerate(zip(columns, edges, row, strict=True)):
            if not cell:
                continue
            color = colors.TEXT if i == key_col else colors.TEXT_2
            _blit_cell(surface, cell_font.render(cell, True, color), edge, col.align, y)
        y += TABLE_ROW_H
    return pygame.Rect(x, pos[1], right - x, y - pos[1])


def button_row(buttons: Sequence[tuple[str, str | None]], right: int, y: int) -> list[pygame.Rect]:
    """Rects for (label, keycap) buttons in one row ending at *right*, 10 px apart."""
    rects: list[pygame.Rect] = []
    x = right
    for label, keycap in reversed(buttons):
        w, h = button_size(label, keycap)
        x -= w
        rects.append(pygame.Rect(x, y, w, h))
        x -= _BUTTON_GAP
    return rects[::-1]


def draw_paragraph(
    surface: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    width: int,
    *,
    px: int = _PARAGRAPH_PX,
    color: colors.RGB = colors.TEXT_2,
) -> int:
    """Draw *text* wrapped to *width* from *pos*; returns the y under its last line."""
    font = get_font_px(px)
    x, y = pos
    for line in wrap_text(text, font, width):
        surface.blit(font.render(line, True, color), (x, y))
        y += font.get_linesize()
    return y


def draw_column_marks(
    surface: pygame.Surface,
    pos: tuple[int, int],
    columns: Sequence[Column],
    col: int,
    marks: Sequence[bool | None],
) -> list[pygame.Rect]:
    """Draw a check or cross in column *col* of a ``draw_table`` drawn at *pos*.

    One mark per row, on the row's text line, at the column's aligned edge; ``None``
    draws nothing. Returns the drawn rects.
    """
    left, right = column_edges(pos[0], columns)[col]
    text_h = get_font_px(_CELL_PX).get_height()
    x = left if columns[col].align == "left" else right - _MARK
    y = pos[1] + TABLE_ROW_H + (text_h - _MARK) // 2
    rects: list[pygame.Rect] = []
    for i, ok in enumerate(marks):
        if ok is None:
            continue
        rect = pygame.Rect(x, y + i * TABLE_ROW_H, _MARK, _MARK)
        draw_mark(surface, rect, ok)
        rects.append(rect)
    return rects


def percent_chart(
    labels: Sequence[str], percents: Sequence[float | None], size: tuple[int, int]
) -> pygame.Surface:
    """A bar chart of *percents* (0–100) per label; a ``None`` bar is labelled "—"."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes

    fig, ax = plt.subplots(figsize=(size[0] / _CHART_DPI, size[1] / _CHART_DPI), dpi=_CHART_DPI)
    xs = list(range(len(labels)))
    heights = [p if p is not None else 0.0 for p in percents]
    ax.bar(xs, heights, width=0.6, color=mpl_color(colors.ACCENT_LIGHT), edgecolor="none")
    text = mpl_color(colors.TEXT)
    for x, p in zip(xs, percents, strict=True):
        label = "—" if p is None else f"{round(p)}%"
        ax.text(x, (p or 0.0) + 3, label, ha="center", va="bottom", color=text, fontsize=10)
    ax.set_xticks(xs)
    ax.set_xticklabels(list(labels))
    ax.set_ylim(0, 118)  # room for the value labels above a full bar
    ax.set_yticks([0, 50, 100])
    ax.set_yticklabels(["0%", "50%", "100%"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    style_axes(ax)
    # The category names are the content of the chart, so they read in TEXT_2.
    ax.tick_params(axis="x", labelcolor=mpl_color(colors.TEXT_2), length=0)
    fig.set_layout_engine("tight", pad=0.4)
    return figure_to_surface(fig, size)


def draw_option(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    *,
    selected: bool = False,
    mark: bool | None = None,
) -> pygame.Rect | None:
    """One answer to choose: SURFACE_2, or ACCENT_BG with an ACCENT_LIGHT border when
    *selected*; a check or cross at its right when *mark* is set. Returns the mark rect.
    """
    fill = colors.ACCENT_BG if selected else colors.SURFACE_2
    border = colors.ACCENT_LIGHT if selected else colors.LINE
    pygame.draw.rect(surface, fill, rect, border_radius=_OPTION_RADIUS)
    pygame.draw.rect(surface, border, rect, 2 if selected else 1, border_radius=_OPTION_RADIUS)
    font = get_font_px(_OPTION_PX, "medium" if selected else "regular")
    text = font.render(fit_text(font, label, rect.w - 2 * _OPTION_PX - _MARK), True, colors.TEXT)
    surface.blit(text, (rect.x + 14, rect.centery - text.get_height() // 2))
    if mark is None:
        return None
    mark_rect = pygame.Rect(rect.right - 12 - _MARK, rect.centery - _MARK // 2, _MARK, _MARK)
    draw_mark(surface, mark_rect, mark)
    return mark_rect
