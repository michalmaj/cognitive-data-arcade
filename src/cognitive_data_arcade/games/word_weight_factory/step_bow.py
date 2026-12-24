# src/cognitive_data_arcade/games/word_weight_factory/step_bow.py
from __future__ import annotations

from collections.abc import Callable, Sequence

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.word_weight_factory.corpus import CorpusState
from cognitive_data_arcade.games.word_weight_factory.engine import WeightMatrix
from cognitive_data_arcade.ui.widgets import draw_callout, draw_tooltip

_STEP_H = 720  # the scene's step area: 768 - 48 pipeline bar
_W = 804
_LABEL_W = 120
_COL_W = 56
_ROW_H = 30
_HDR_H = 28
_MAX_COLS = (_W - _LABEL_W - 8) // _COL_W
_CELL_PX = 13
_TITLE_PX = 16
_BODY_PX = 14
_HINT_PX = 13
_CALLOUT_H = 46


def heat_color(value: float, max_val: float) -> colors.RGB:
    """Cell fill: SURFACE for zero, then deeper ACCENT as *value* nears *max_val*."""
    if value <= 0 or max_val <= 0:
        return colors.SURFACE
    return colors.mix(colors.SURFACE, colors.ACCENT, 0.15 + 0.65 * min(1.0, value / max_val))


def draw_title(surface: pygame.Surface, text: str, formula: str | None = None) -> None:
    """Step title (16 SemiBold) and, below it, an optional formula line (14 TEXT_2)."""
    surface.blit(get_font_px(_TITLE_PX, "semibold").render(text, True, colors.TEXT), (8, 6))
    if formula is not None:
        surface.blit(get_font_px(_BODY_PX).render(formula, True, colors.TEXT_2), (8, 28))


def draw_scroll_hint(surface: pygame.Surface, start: int, end: int, total: int) -> None:
    """Right-aligned "Kolumny a–b z V" hint, shown only when columns are hidden."""
    if total <= _MAX_COLS:
        return
    hint = get_font_px(_HINT_PX).render(
        f"Kolumny {start + 1}–{end} z {total} · kółko myszy przewija", True, colors.TEXT_3
    )
    surface.blit(hint, (_W - hint.get_width() - 8, 9))


def draw_detail(surface: pygame.Surface, y: int, text: str) -> None:
    """The selected cell's explanation line (14 ACCENT_LIGHT)."""
    font = get_font_px(_BODY_PX)
    surface.blit(font.render(fit_text(font, text, _W - 16), True, colors.ACCENT_LIGHT), (8, y))


def draw_insight(surface: pygame.Surface, text: str) -> None:
    """The step's insight banner along the bottom edge."""
    draw_callout(surface, pygame.Rect(0, _STEP_H - _CALLOUT_H, _W, _CALLOUT_H), text)


def draw_empty(surface: pygame.Surface, text: str) -> None:
    surface.blit(get_font_px(_BODY_PX).render(text, True, colors.TEXT_3), (8, 8))


def clamp_col_offset(offset: int, total: int) -> int:
    """Keep a horizontal scroll offset between 0 and the start of the last full page."""
    return max(0, min(offset, total - _MAX_COLS))


def draw_matrix(
    surface: pygame.Surface,
    matrix: WeightMatrix,
    values: Sequence[Sequence[float]],
    fmt: Callable[[float], str],
    top: int,
    visible_cols: Sequence[int],
    *,
    selected_row: int,
    selected_cell: tuple[int, int] | None,
    selected_col: int | None = None,
) -> None:
    """Draw the header row and a row of heat cells per document, starting at *top*."""
    n_rows = len(matrix.doc_titles)
    n_cols = len(matrix.vocab)
    max_val = max((values[i][j] for i in range(n_rows) for j in range(n_cols)), default=1) or 1
    font = get_font_px(_CELL_PX)
    right = _LABEL_W + len(visible_cols) * _COL_W

    for ci, j in enumerate(visible_cols):
        x0 = _LABEL_W + ci * _COL_W
        on = j == selected_col
        head = pygame.Rect(x0, top, _COL_W, _HDR_H)
        pygame.draw.rect(surface, colors.ACCENT_BG if on else colors.SURFACE, head)
        pygame.draw.line(surface, colors.LINE, head.topleft, head.bottomleft)
        label = fit_text(font, matrix.vocab[j], _COL_W - 6)
        ls = font.render(label, True, colors.ACCENT_LIGHT if on else colors.TEXT_2)
        surface.blit(ls, ls.get_rect(center=head.center))

    for ri in range(n_rows):
        y0 = top + _HDR_H + ri * _ROW_H
        active_row = ri == selected_row
        row_bg = colors.ACCENT_BG if active_row else colors.CANVAS
        pygame.draw.rect(surface, row_bg, (0, y0, right, _ROW_H))
        title = fit_text(font, matrix.doc_titles[ri], _LABEL_W - 8)
        rl = font.render(title, True, colors.ACCENT_LIGHT if active_row else colors.TEXT_2)
        surface.blit(rl, (8, y0 + (_ROW_H - rl.get_height()) // 2))
        for ci, j in enumerate(visible_cols):
            x0 = _LABEL_W + ci * _COL_W
            val = values[ri][j]
            cell = pygame.Rect(x0 + 1, y0 + 1, _COL_W - 2, _ROW_H - 2)
            picked = selected_cell == (ri, j) or j == selected_col
            pygame.draw.rect(
                surface, colors.ACCENT_BG if picked else heat_color(val, max_val), cell
            )
            if selected_cell == (ri, j):
                pygame.draw.rect(surface, colors.ACCENT_LIGHT, cell, 1)
            vs = font.render(fmt(val), True, colors.TEXT if val > 0 else colors.TEXT_3)
            surface.blit(vs, vs.get_rect(center=cell.center))
        pygame.draw.line(surface, colors.LINE, (0, y0 + _ROW_H - 1), (right, y0 + _ROW_H - 1))


class StepBowScene(Scene):
    def __init__(self, state: CorpusState) -> None:
        self._state = state
        self._done = False
        self._selected_col: int | None = None
        self._selected_cell: tuple[int, int] | None = None  # (row, col)
        self._col_offset = 0  # horizontal scroll
        self._tooltip: list[str] | None = None
        self._tooltip_pos: tuple[int, int] = (0, 0)
        self._last_matrix: WeightMatrix | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEWHEEL:
            self._col_offset = max(0, self._col_offset - event.x - event.y)
        if event.type != pygame.MOUSEBUTTONDOWN:
            return
        pos = event.pos
        if event.button == 3:
            self._open_tooltip(pos)
            return
        if event.button != 1:
            return
        self._tooltip = None
        # Column header click
        hdr_y = 28
        for ci in range(_MAX_COLS):
            x0 = _LABEL_W + ci * _COL_W
            rect = pygame.Rect(x0, hdr_y, _COL_W, _HDR_H)
            if rect.collidepoint(pos):
                col_idx = self._col_offset + ci
                self._selected_col = col_idx if self._selected_col != col_idx else None
                self._selected_cell = None
                return
        # Cell click
        for ri in range(20):
            for ci in range(_MAX_COLS):
                x0 = _LABEL_W + ci * _COL_W
                y0 = 28 + _HDR_H + ri * _ROW_H
                rect = pygame.Rect(x0, y0, _COL_W, _ROW_H)
                if rect.collidepoint(pos):
                    self._selected_cell = (ri, self._col_offset + ci)
                    self._selected_col = None
                    return

    def _open_tooltip(self, pos: tuple[int, int]) -> None:
        px, py = pos
        if px < 0 or px >= _W:
            return
        m = self._last_matrix
        hdr_y = 28
        iy = _STEP_H - 40
        # Insight banner
        if py >= iy - 6:
            self._tooltip = [
                "Bag of Words — spostrzeżenie",
                "",
                "BoW ignoruje kolejność słów.",
                "Długie dokumenty mają wyższe",
                "wartości — stąd potrzeba TF.",
            ]
            self._tooltip_pos = pos
            return
        # Column header zone
        if hdr_y <= py < hdr_y + _HDR_H and m is not None:
            for ci in range(_MAX_COLS):
                x0 = _LABEL_W + ci * _COL_W
                if x0 <= px < x0 + _COL_W:
                    j = self._col_offset + ci
                    if j < len(m.vocab):
                        tok = m.vocab[j]
                        N = len(m.doc_titles)
                        V = len(m.vocab)
                        total = sum(m.bow[i][j] for i in range(N))
                        df = sum(1 for i in range(N) if m.bow[i][j] > 0)
                        self._tooltip = [
                            f'Token: "{tok}"',
                            "",
                            f"Suma w korpusie: {total}",
                            f"Występuje w {df} z {N} dok.",
                            "",
                            "LPM = zaznacz kolumnę",
                        ]
                        self._tooltip_pos = pos
                        return
        # Row label zone
        if py >= hdr_y + _HDR_H and px < _LABEL_W and m is not None:
            N = len(m.doc_titles)
            V = len(m.vocab)
            ri = (py - (hdr_y + _HDR_H)) // _ROW_H
            if 0 <= ri < N:
                doc_len = sum(m.bow[ri])
                self._tooltip = [
                    f'Dokument: "{m.doc_titles[ri]}"',
                    "",
                    f"Długość: {doc_len} tokenów",
                    f"Różne tokeny: {sum(1 for j in range(V) if m.bow[ri][j] > 0)}",
                ]
                self._tooltip_pos = pos
                return
        # Cell zone
        if py >= hdr_y + _HDR_H and m is not None:
            N = len(m.doc_titles)
            V = len(m.vocab)
            ri = (py - (hdr_y + _HDR_H)) // _ROW_H
            if 0 <= ri < N:
                for ci in range(_MAX_COLS):
                    x0 = _LABEL_W + ci * _COL_W
                    if x0 <= px < x0 + _COL_W:
                        j = self._col_offset + ci
                        if j < V:
                            tok = m.vocab[j]
                            cnt = m.bow[ri][j]
                            dtitle = m.doc_titles[ri]
                            self._tooltip = [
                                f'Token "{tok}" w "{dtitle}"',
                                "",
                                f"BoW = {cnt}",
                                "",
                                "BoW = surowe zliczenia.",
                                "Nie uwzględnia długości dok.",
                                "LPM = zaznacz komórkę",
                            ]
                            self._tooltip_pos = pos
                            return
        # Fallback — formula
        self._tooltip = [
            "Bag of Words (BoW)",
            "",
            "Zlicza ile razy każdy token",
            "pojawia się w dokumencie.",
            "",
            "Ignoruje kolejność słów.",
        ]
        self._tooltip_pos = pos

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None

    def draw(self, surface: pygame.Surface, matrix: WeightMatrix | None = None) -> None:
        if matrix is not None:
            self._last_matrix = matrix
        surface.fill(colors.CANVAS)
        if matrix is None or not matrix.vocab:
            draw_empty(surface, "Brak tokenów — zmień ustawienia.")
            return

        V = len(matrix.vocab)
        N = len(matrix.doc_titles)

        draw_title(surface, "BoW — surowe zliczenia tokenów")

        self._col_offset = clamp_col_offset(self._col_offset, V)
        visible_start = self._col_offset
        visible_end = min(V, visible_start + _MAX_COLS)
        visible_cols = list(range(visible_start, visible_end))
        draw_matrix(
            surface,
            matrix,
            matrix.bow,
            lambda v: str(int(v)),
            28,
            visible_cols,
            selected_row=self._state.selected_idx,
            selected_cell=self._selected_cell,
            selected_col=self._selected_col,
        )
        draw_scroll_hint(surface, visible_start, visible_end, V)

        # Selected cell detail
        detail_y = 28 + _HDR_H + N * _ROW_H + 8
        if self._selected_cell is not None:
            ri, j = self._selected_cell
            if ri < N and j < V:
                tok = matrix.vocab[j]
                cnt = matrix.bow[ri][j]
                dtitle = matrix.doc_titles[ri]
                draw_detail(surface, detail_y, f'"{tok}" w "{dtitle}": {cnt}×')
        elif self._selected_col is not None and self._selected_col < V:
            tok = matrix.vocab[self._selected_col]
            draw_detail(surface, detail_y, f'Token "{tok}" — zaznaczony w całej macierzy')

        draw_insight(
            surface,
            "BoW = surowe zliczenia. Długi dokument dostaje duże liczby"
            " — dlatego potrzebujemy normalizacji.",
        )

        if self._tooltip:
            draw_tooltip(surface, self._tooltip_pos, self._tooltip)
