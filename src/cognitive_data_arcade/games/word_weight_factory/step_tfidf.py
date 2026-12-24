# src/cognitive_data_arcade/games/word_weight_factory/step_tfidf.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.word_weight_factory.corpus import CorpusState
from cognitive_data_arcade.games.word_weight_factory.engine import WeightMatrix
from cognitive_data_arcade.games.word_weight_factory.step_bow import (
    _COL_W,
    _HDR_H,
    _LABEL_W,
    _MAX_COLS,
    _ROW_H,
    _STEP_H,
    _W,
    clamp_col_offset,
    draw_detail,
    draw_empty,
    draw_insight,
    draw_matrix,
    draw_scroll_hint,
    draw_title,
)
from cognitive_data_arcade.ui.widgets import draw_tooltip


class StepTfidfScene(Scene):
    def __init__(self, state: CorpusState) -> None:
        self._state = state
        self._done = False
        self._selected_cell: tuple[int, int] | None = None
        self._col_offset = 0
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
        HDR_TOP = 52
        for ri in range(20):
            for ci in range(_MAX_COLS):
                x0 = _LABEL_W + ci * _COL_W
                y0 = HDR_TOP + _HDR_H + ri * _ROW_H
                if pygame.Rect(x0, y0, _COL_W, _ROW_H).collidepoint(pos):
                    self._selected_cell = (ri, self._col_offset + ci)
                    return

    def _open_tooltip(self, pos: tuple[int, int]) -> None:
        px, py = pos
        if px < 0 or px >= _W:
            return
        HDR_TOP = 52
        m = self._last_matrix
        iy = _STEP_H - 40
        # Insight banner
        if py >= iy - 6:
            self._tooltip = [
                "TF-IDF — spostrzeżenie",
                "",
                "Łącze częstotliwość w dok.",
                "z rzadkością w korpusie.",
                "Wysoki TF-IDF = słowo ważne",
                "i unikalne dla tego dokumentu.",
            ]
            self._tooltip_pos = pos
            return
        # Formula area
        if py < HDR_TOP:
            self._tooltip = [
                "TF-IDF — miara wagi terminu",
                "",
                "TF-IDF(t, d) = TF(t, d) × IDF(t)",
                "",
                "TF  = częstotliwość w dok.",
                "IDF = rzadkość w korpusie",
                "",
                "Wysoki wynik = token ważny",
                "i charakterystyczny dla dok.",
            ]
            self._tooltip_pos = pos
            return
        if m is None:
            return
        N = len(m.doc_titles)
        V = len(m.vocab)
        # Column header
        if HDR_TOP <= py < HDR_TOP + _HDR_H:
            for ci in range(_MAX_COLS):
                x0 = _LABEL_W + ci * _COL_W
                if x0 <= px < x0 + _COL_W:
                    j = self._col_offset + ci
                    if j < V:
                        tok = m.vocab[j]
                        idf_val = m.idf[j]
                        self._tooltip = [
                            f'Token: "{tok}"',
                            "",
                            f"IDF = {idf_val:.4f}",
                            "",
                            "IDF wpływa na całą kolumnę.",
                        ]
                        self._tooltip_pos = pos
                        return
        # Cell zone
        if py >= HDR_TOP + _HDR_H:
            ri = (py - (HDR_TOP + _HDR_H)) // _ROW_H
            if 0 <= ri < N:
                for ci in range(_MAX_COLS):
                    x0 = _LABEL_W + ci * _COL_W
                    if x0 <= px < x0 + _COL_W:
                        j = self._col_offset + ci
                        if j < V:
                            tok = m.vocab[j]
                            tf_val = m.tf[ri][j]
                            idf_val = m.idf[j]
                            tfidf = m.tfidf[ri][j]
                            dtitle = m.doc_titles[ri]
                            self._tooltip = [
                                f'TF-IDF("{tok}", "{dtitle}")',
                                "",
                                "= TF × IDF",
                                f"= {tf_val:.4f} × {idf_val:.4f}",
                                f"= {tfidf:.4f}",
                                "",
                                "LPM = zaznacz komórkę",
                            ]
                            self._tooltip_pos = pos
                            return
        self._tooltip = [
            "TF-IDF — macierz wag",
            "",
            "Kolor = waga tokenu w dok.",
            "Mocniejszy kolor = ważniejszy.",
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
            draw_empty(surface, "Brak tokenów.")
            return

        V = len(matrix.vocab)
        N = len(matrix.doc_titles)

        draw_title(
            surface, "TF-IDF — waga terminu w dokumencie", "TF-IDF(t, d) = TF(t, d) × IDF(t)"
        )

        HDR_TOP = 52
        self._col_offset = clamp_col_offset(self._col_offset, V)
        visible_start = self._col_offset
        visible_end = min(V, visible_start + _MAX_COLS)
        visible_cols = list(range(visible_start, visible_end))
        draw_matrix(
            surface,
            matrix,
            matrix.tfidf,
            lambda v: f"{v:.3f}",
            HDR_TOP,
            visible_cols,
            selected_row=self._state.selected_idx,
            selected_cell=self._selected_cell,
        )
        draw_scroll_hint(surface, visible_start, visible_end, V)

        # Selected cell detail
        detail_y = HDR_TOP + _HDR_H + N * _ROW_H + 8
        if self._selected_cell is not None:
            ri, j = self._selected_cell
            if ri < N and j < V:
                tok = matrix.vocab[j]
                tf_val = matrix.tf[ri][j]
                idf_val = matrix.idf[j]
                tfidf = matrix.tfidf[ri][j]
                dtitle = matrix.doc_titles[ri]
                draw_detail(
                    surface,
                    detail_y,
                    f'"{tok}" w "{dtitle}": {tf_val:.3f} × {idf_val:.3f} = {tfidf:.3f}',
                )

        # Insight
        flat_tfidf = [
            (matrix.tfidf[i][j], matrix.vocab[j], matrix.doc_titles[i])
            for i in range(N)
            for j in range(V)
        ]
        flat_tfidf.sort(reverse=True)
        if flat_tfidf and flat_tfidf[0][0] > 0.2:
            best_val, best_tok, best_doc = flat_tfidf[0]
            insight = (
                f"Najwyższy TF-IDF: '{best_tok}' w '{best_doc}'"
                f" ({best_val:.3f}) — to słowo wyróżnia ten dokument."
            )
        else:
            insight = "TF-IDF łączy częstotliwość w dokumencie z rzadkością w korpusie."
        draw_insight(surface, insight)

        if self._tooltip:
            draw_tooltip(surface, self._tooltip_pos, self._tooltip)
