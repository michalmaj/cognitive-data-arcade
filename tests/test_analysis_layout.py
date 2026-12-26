"""The shared analysis-screen layout: tile geometry, the key tile and number formats."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.ui.analysis_layout import (
    CHART_CARD,
    CHART_SIZE,
    STATS_W,
    STATS_X,
    TILE_GAP,
    StatTile,
    draw_analysis_screen,
    fmt_ms,
    fmt_num,
    fmt_pct,
    fmt_signed_ms,
    tile_rects,
)


def test_six_tiles_fit_the_stats_column() -> None:
    rects = tile_rects(6)
    column = pygame.Rect(STATS_X, CHART_CARD.top, STATS_W, CHART_CARD.h)
    assert all(column.contains(r) for r in rects)
    assert all(a.bottom + TILE_GAP == b.top for a, b in zip(rects, rects[1:], strict=False))


def test_chart_fits_inside_its_card() -> None:
    inner = pygame.Rect(CHART_CARD.x + 8, CHART_CARD.y + 8, *CHART_SIZE)
    assert CHART_CARD.contains(inner)
    assert CHART_CARD.right < STATS_X


def test_key_tile_is_accent_bg() -> None:
    pygame.init()
    surf = pygame.Surface((1024, 768))
    chart = pygame.Surface(CHART_SIZE)
    tiles = [StatTile("Efekt", "+96 ms", key=True)]
    draw_analysis_screen(surf, "LEKCJA 06", "Analiza sesji", chart, tiles, [("Esc", "wróć")])
    r = tile_rects(1)[0]
    assert tuple(surf.get_at((r.x + 8, r.y + 8)))[:3] == colors.ACCENT_BG


def test_plain_tile_is_surface() -> None:
    pygame.init()
    surf = pygame.Surface((1024, 768))
    chart = pygame.Surface(CHART_SIZE)
    draw_analysis_screen(surf, "E", "T", chart, [StatTile("A", "1")], [])
    r = tile_rects(1)[0]
    assert tuple(surf.get_at((r.x + 8, r.y + 8)))[:3] == colors.SURFACE


def test_number_formats() -> None:
    nan = float("nan")
    assert fmt_ms(nan) == "—" and fmt_ms(412.4) == "412 ms"
    assert fmt_signed_ms(96.0) == "+96 ms" and fmt_signed_ms(-17.0) == "−17 ms"
    assert fmt_signed_ms(nan) == "—"
    assert fmt_pct(0.9) == "90%" and fmt_pct(nan) == "—"
    assert fmt_num(0.876) == "0.88" and fmt_num(nan) == "—"


def test_render_chart_lays_the_figure_out_at_the_chart_size() -> None:
    """Margins are computed for the final size, not the builder's figsize."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    from cognitive_data_arcade.ui.analysis_layout import render_chart

    pygame.init()
    fig = Figure(figsize=(7.0, 4.5))
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.bar(["a", "b"], [1, 2])
    ax.set_xlabel("x")
    ax.set_title("t")
    fig.tight_layout()
    chart = render_chart(fig)
    assert chart.get_size() == CHART_SIZE
    assert ax.get_position().y0 * CHART_SIZE[1] < 66
