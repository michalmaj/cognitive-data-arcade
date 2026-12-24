# src/cognitive_data_arcade/games/word_weight_factory/step_idf.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.engine.scrollbar import ScrollBar
from cognitive_data_arcade.games.word_weight_factory.corpus import CorpusState
from cognitive_data_arcade.games.word_weight_factory.engine import WeightMatrix
from cognitive_data_arcade.games.word_weight_factory.step_bow import (
    draw_empty,
    draw_insight,
    draw_title,
)
from cognitive_data_arcade.ui.widgets import draw_tooltip

_STEP_H = 720  # the scene's step area: 768 - 48 pipeline bar
_W = 804
_TITLE_H = 28
_INSIGHT_H = 46
_CHART_Y = _TITLE_H
_CHART_H = _STEP_H - _TITLE_H - _INSIGHT_H  # 598 px visible

_BAR_ROW = 24  # px per token row
_LABEL_W = 165  # token label column
_BAR_MAX = 560  # max bar pixel width
_VAL_X = _LABEL_W + _BAR_MAX + 6  # IDF value text x
_SB_W = 8
_SB_X = _W - _SB_W - 4
_SB_MARGIN = 4  # gap between bar area and scrollbar

_ROW_PX = 13
_HINT_PX = 13


def _bar_color(ratio: float) -> colors.RGB:
    """Rare tokens (high IDF) are green, common ones fade to grey."""
    return colors.mix(colors.TEXT_3, colors.DONE, min(1.0, max(0.0, ratio)))


class StepIdfScene(Scene):
    def __init__(self, state: CorpusState) -> None:
        self._state = state
        self._done = False
        self._sb = ScrollBar(
            total=0,
            visible=_CHART_H,
            x=_SB_X,
            y=_CHART_Y,
            h=_CHART_H,
            width=_SB_W,
        )
        self._pairs: list[tuple[float, str, int]] = []  # (idf, tok, df_count)
        self._n_docs: int = 0
        self._max_idf: float = 1.0
        self._cached_key: tuple | None = None
        self._tooltip: list[str] | None = None
        self._tooltip_pos: tuple[int, int] = (0, 0)

    # ------------------------------------------------------------------
    def _rebuild(self, matrix: WeightMatrix) -> None:
        key = (tuple(matrix.vocab), tuple(matrix.idf))
        if key == self._cached_key:
            return
        self._cached_key = key
        N = len(matrix.doc_titles)
        V = len(matrix.vocab)
        df = [sum(1 for i in range(N) if matrix.bow[i][j] > 0) for j in range(V)]
        pairs = sorted(
            zip(matrix.idf, matrix.vocab, df),
            key=lambda x: x[0],
            reverse=True,
        )
        self._pairs = list(pairs)
        self._n_docs = N
        self._max_idf = max((v for v, _, _ in self._pairs), default=1.0) or 1.0
        self._sb.set_total(len(self._pairs) * _BAR_ROW)
        self._tooltip = None

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEWHEEL:
            self._sb.handle_wheel(-event.y * 3)
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self._sb.handle_mousedown(event.pos):
                    return
                self._tooltip = None
            if event.button == 3:
                self._open_tooltip(event.pos)
        if event.type == pygame.MOUSEMOTION:
            self._sb.handle_mousemotion(event.pos, pygame.mouse.get_pressed())
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._tooltip = None

    def _open_tooltip(self, pos: tuple[int, int]) -> None:
        px, py = pos
        if px < 0 or px >= _W:
            return
        # Is click inside chart area?
        if not (_CHART_Y <= py < _CHART_Y + _CHART_H):
            return
        rel_y = py - _CHART_Y + self._sb.scroll
        row = rel_y // _BAR_ROW
        if not (0 <= row < len(self._pairs)):
            # Right-click on empty space below bars → formula tooltip
            self._tooltip = [
                "IDF — Inverse Document Frequency",
                "",
                "Wzór: IDF(t) = log((N+1) / (df(t)+1))",
                "",
                "N   = liczba dokumentów w korpusie",
                "df  = ile dok zawiera ten token",
                "",
                "Wysoki IDF → token rzadki → ważny",
                "Niski IDF  → token pospolity → mniej ważny",
            ]
            self._tooltip_pos = pos
            return
        idf_val, tok, df_val = self._pairs[row]
        N = self._n_docs
        if df_val == N:
            uniqueness = "we wszystkich dok — pospolity"
        elif df_val == 1:
            uniqueness = "tylko w 1 dok — bardzo unikalne"
        else:
            uniqueness = f"w {df_val} z {N} dok"
        self._tooltip = [
            f'Token: "{tok}"',
            "",
            f"IDF  = {idf_val:.4f}",
            f"df   = {df_val} ({uniqueness})",
            "",
            f"IDF = log(({N}+1) / ({df_val}+1))",
            "",
            "Zielony = rzadki (wysoki IDF)",
            "Szary   = pospolity (niski IDF)",
        ]
        self._tooltip_pos = pos

    # ------------------------------------------------------------------
    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None

    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface, matrix: WeightMatrix | None = None) -> None:
        surface.fill(colors.CANVAS)
        if matrix is None or not matrix.vocab:
            draw_empty(surface, "Brak tokenów.")
            return

        self._rebuild(matrix)

        # ── Title ──────────────────────────────────────────────────────
        draw_title(surface, "IDF — rzadkość tokenów w korpusie")
        hint = get_font_px(_HINT_PX).render(
            "PPM: opis · kółko myszy: przewijanie", True, colors.TEXT_3
        )
        surface.blit(hint, (_W - hint.get_width() - _SB_W - 10, 9))

        # ── Chart clip region ──────────────────────────────────────────
        clip = pygame.Rect(0, _CHART_Y, _W, _CHART_H)
        surface.set_clip(clip)

        scroll = self._sb.scroll
        font = get_font_px(_ROW_PX)

        for idx, (idf_val, tok, _df) in enumerate(self._pairs):
            row_y = _CHART_Y + idx * _BAR_ROW - scroll
            if row_y + _BAR_ROW < _CHART_Y:
                continue
            if row_y >= _CHART_Y + _CHART_H:
                break

            ratio = idf_val / self._max_idf
            bar_px = max(2, round(ratio * _BAR_MAX))

            # Row background (alternating)
            row_bg = colors.SURFACE if idx % 2 == 0 else colors.CANVAS
            pygame.draw.rect(surface, row_bg, (0, row_y, _SB_X - _SB_MARGIN, _BAR_ROW))

            # Token label (right-aligned in label column)
            lbl = font.render(fit_text(font, tok, _LABEL_W - 8), True, colors.TEXT)
            surface.blit(
                lbl, (_LABEL_W - lbl.get_width() - 4, row_y + (_BAR_ROW - lbl.get_height()) // 2)
            )

            # Bar
            bar_rect = pygame.Rect(_LABEL_W, row_y + 4, bar_px, _BAR_ROW - 8)
            pygame.draw.rect(surface, _bar_color(ratio), bar_rect, border_radius=2)

            # IDF value text
            val_lbl = font.render(f"{idf_val:.3f}", True, colors.TEXT_3)
            surface.blit(
                val_lbl, (_LABEL_W + bar_px + 4, row_y + (_BAR_ROW - val_lbl.get_height()) // 2)
            )

            # Row separator
            pygame.draw.line(
                surface,
                colors.LINE,
                (0, row_y + _BAR_ROW - 1),
                (_SB_X - _SB_MARGIN, row_y + _BAR_ROW - 1),
            )

        # x-axis grid lines (faint verticals at 25% intervals)
        for frac in (0.25, 0.5, 0.75, 1.0):
            gx = _LABEL_W + round(frac * _BAR_MAX)
            pygame.draw.line(surface, colors.LINE, (gx, _CHART_Y), (gx, _CHART_Y + _CHART_H))

        surface.set_clip(None)

        # ── Scrollbar ─────────────────────────────────────────────────
        self._sb.draw(surface)

        # ── Insight banner ────────────────────────────────────────────
        if self._pairs:
            min_tok = self._pairs[-1][1]
            min_idf = self._pairs[-1][0]
            max_tok = self._pairs[0][1]
            max_idf = self._pairs[0][0]
            insight = (
                f"'{max_tok}' jest unikalne (IDF={max_idf:.2f})."
                f"  '{min_tok}' jest pospolite (IDF={min_idf:.2f})."
                f"  PPM na pasku = szczegóły."
            )
        else:
            insight = "IDF karze za popularność — słowa wspólne mają niski IDF."
        draw_insight(surface, insight)

        # ── Tooltip ───────────────────────────────────────────────────
        if self._tooltip:
            draw_tooltip(surface, self._tooltip_pos, self._tooltip)
