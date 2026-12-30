"""The shared round bar and session table of the module-4 round games."""

from __future__ import annotations

import pygame
import pytest

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.ui.round_bar import (
    BAR_H,
    TABLE_ROW_H,
    Column,
    column_edges,
    dot_centers,
    draw_column_marks,
    draw_option,
    draw_round_bar,
    draw_table,
    percent_chart,
)


@pytest.fixture(autouse=True)
def _pg():
    from tools.gallery import _patched

    pygame.init()
    with _patched():  # fonts that record what is drawn on a TracingCanvas
        yield


def _traced():
    from tools.gallery import CANVAS_SIZE, TracingCanvas

    return TracingCanvas(CANVAS_SIZE)


def test_dots_mark_done_current_and_later() -> None:
    surf = pygame.Surface((1024, 768))
    draw_round_bar(surf, "Runda 3 / 5 · Kółko w kółku", 2, 5, 120)
    got = [tuple(surf.get_at(c))[:3] for c in dot_centers(5)]
    assert got == [
        colors.ACCENT,
        colors.ACCENT,
        colors.ACCENT_LIGHT,
        colors.SURFACE_2,
        colors.SURFACE_2,
    ]


def test_finished_bar_fills_every_dot() -> None:
    surf = pygame.Surface((1024, 768))
    draw_round_bar(surf, "Classifier Battle — wyniki sesji", 4, 5, 336, finished=True)
    assert {tuple(surf.get_at(c))[:3] for c in dot_centers(5)} == {colors.ACCENT}


def test_bar_shows_title_and_score() -> None:
    canvas = _traced()
    draw_round_bar(canvas, "Runda 2 / 5 · Półksiężyce", 1, 5, 98)
    texts = [b.text for b in canvas.blits]
    assert "Runda 2 / 5 · Półksiężyce" in texts
    assert "Wynik" in texts and "98 pkt" in texts
    assert all(b.rect[1] + b.rect[3] <= BAR_H for b in canvas.blits)


def test_round_bar_title_never_reaches_the_dots() -> None:
    canvas = _traced()
    title = "Runda 6 / 6 · Czas reakcji vs dokładność — wynik"
    draw_round_bar(canvas, title, 5, 6, 1000)
    first_dot_x = dot_centers(6)[0][0]
    title_blit = next(b for b in canvas.blits if b.text.startswith("Runda"))
    assert title_blit.rect[0] + title_blit.rect[2] <= first_dot_x - 5 - 16


_COLS = (
    Column("Runda", 60, "left"),
    Column("Scenariusz", 200, "left"),
    Column("Ty", 60, "right"),
    Column("Pkt", 60, "right"),
)
_ROWS = (
    ("1", "Oddzielone chmury", "98%", "98"),
    ("2", "Zaszumione półksiężyce", "64%", "64"),
    ("3", "Kółko w kółku", "100%", "103"),
)


def test_table_puts_each_cell_at_its_column() -> None:
    canvas = _traced()
    draw_table(canvas, (40, 300), _COLS, _ROWS)
    edges = column_edges(40, _COLS)
    by_text = {b.text: b for b in canvas.blits}
    for row in _ROWS:
        for col, (left, right), cell in zip(_COLS, edges, row, strict=True):
            b = next(
                b
                for b in canvas.blits
                if b.text == cell and (b.rect[0] == left or b.rect[0] + b.rect[2] == right)
            )
            if col.align == "left":
                assert b.rect[0] == left
            else:
                assert b.rect[0] + b.rect[2] == right
    assert "Runda" in by_text and "Pkt" in by_text


def test_empty_cell_draws_nothing() -> None:
    canvas = _traced()
    draw_table(canvas, (40, 300), _COLS, [("1", "", "98%", "98")])
    assert "" not in [b.text for b in canvas.blits]
    assert len(canvas.blits) == len(_COLS) + 3


def test_button_row_ends_at_the_right_edge() -> None:
    from cognitive_data_arcade.ui.round_bar import button_row
    from cognitive_data_arcade.ui.widgets import button_size

    rects = button_row([("Wyczyść", None), ("Zatwierdź", "Enter")], 984, 600)
    assert rects[1].right == 984 and rects[1].size == button_size("Zatwierdź", "Enter")
    assert rects[0].right == rects[1].left - 10 and rects[0].y == rects[1].y == 600


def test_paragraph_wraps_inside_its_width() -> None:
    from cognitive_data_arcade.ui.round_bar import draw_paragraph

    canvas = _traced()
    text = "Oddzielone chmury to idealne dane dla klasyfikatora liniowego — prosta linia wystarczy."
    bottom = draw_paragraph(canvas, text, (700, 100), 280)
    assert len(canvas.blits) >= 2
    assert all(b.rect[0] == 700 and b.rect[0] + b.rect[2] <= 980 for b in canvas.blits)
    from cognitive_data_arcade.engine.fonts import get_font_px

    assert bottom == 100 + len(canvas.blits) * get_font_px(14).get_linesize()


def test_column_marks_sit_in_their_rows() -> None:
    surf = pygame.Surface((1024, 768))
    columns = [Column("Runda", 60, "left"), Column("Ty", 40, "right")]
    rows = [["1", ""], ["2", ""], ["3", ""]]
    table = draw_table(surf, (40, 100), columns, rows)
    rects = draw_column_marks(surf, (40, 100), columns, 1, [True, None, False])
    assert len(rects) == 2
    right = column_edges(40, columns)[1][1]
    body_top = 100 + TABLE_ROW_H  # under the header row and its rule
    for rect, row in zip(rects, (0, 2), strict=True):
        assert rect.right == right
        band_top = body_top + row * TABLE_ROW_H
        assert band_top <= rect.centery < band_top + TABLE_ROW_H
        assert table.contains(rect)


def test_percent_chart_has_the_requested_size() -> None:
    chart = percent_chart(["Łatwe", "Negacja", "Ironia"], [50.0, None, 100.0], (400, 200))
    assert chart.get_size() == (400, 200)


def test_option_draws_its_label_and_mark_inside() -> None:
    canvas = _traced()
    rect = pygame.Rect(100, 100, 280, 40)
    mark = draw_option(canvas, rect, "Sport", selected=True, mark=True)
    assert mark is not None and rect.contains(mark) and mark.right <= rect.right - 8
    blit = next(b for b in canvas.blits if b.text == "Sport")
    assert rect.contains(pygame.Rect(blit.rect))
    assert draw_option(canvas, rect, "Nauka") is None


def test_round_bar_without_a_score_draws_no_points() -> None:
    canvas = _traced()
    draw_round_bar(canvas, "Akt 2 / 5 · Model", 1, 5, None)
    texts = [b.text for b in canvas.blits]
    assert "Akt 2 / 5 · Model" in texts
    assert not any("pkt" in t or "Wynik" in t for t in texts)


def test_round_bar_with_a_score_is_unchanged() -> None:
    canvas = _traced()
    draw_round_bar(canvas, "Akt 1 / 3 · Kurator", 0, 3, 12)
    assert "12 pkt" in [b.text for b in canvas.blits]
