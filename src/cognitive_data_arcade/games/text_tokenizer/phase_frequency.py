# src/cognitive_data_arcade/games/text_tokenizer/phase_frequency.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerState
from cognitive_data_arcade.games.text_tokenizer.stop_words import STOP_WORDS_EN, STOP_WORDS_PL
from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState
from cognitive_data_arcade.ui.widgets import draw_callout, draw_checkbox, draw_eyebrow

_LEFT_W = 220
_PHASE_H = 676  # the scene's phase area: 768 - 48 input bar - 44 tab bar
_CHART_W = 1024 - _LEFT_W - 8
_CHART_H = _PHASE_H - 60
_DPI = 96
_W = 1024
_LABEL_PX = 14
_SMALL_PX = 13
_CALLOUT_H = 46


class PhaseFrequencyScene(Scene):
    def __init__(self, state: SharedState) -> None:
        self._state = state
        self._done = False
        self._chart_surf: pygame.Surface | None = None
        self._cached_key: tuple | None = None

        self._slider_rect = pygame.Rect(8, 60, _LEFT_W - 16, 20)
        self._dragging_slider = False
        self._checkbox_rect = pygame.Rect(8, 110, 16, 16)
        # The box and its "Pokaż stop words" label both toggle the option.
        self._checkbox_hit = pygame.Rect(4, 106, _LEFT_W - 8, 24)

    def _chart_key(self, result: TokenizerState) -> tuple:
        return (
            tuple(result.freq.items()),
            self._state.topn,
            self._state.show_stops_in_chart,
            self._state.lang,
        )

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._checkbox_hit.collidepoint(event.pos):
                self._state.show_stops_in_chart = not self._state.show_stops_in_chart
                return
            if self._slider_rect.collidepoint(event.pos):
                self._dragging_slider = True
                self._update_slider(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP:
            self._dragging_slider = False
        elif event.type == pygame.MOUSEMOTION and self._dragging_slider:
            self._update_slider(event.pos[0])

    def _update_slider(self, px: int) -> None:
        ratio = (px - self._slider_rect.x) / max(1, self._slider_rect.w)
        ratio = max(0.0, min(1.0, ratio))
        self._state.topn = 5 + round(ratio * 15)

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None

    def draw(self, surface: pygame.Surface, result: TokenizerState | None = None) -> None:  # type: ignore[override]
        if result is None:
            return
        surface.fill(colors.CANVAS)
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _LEFT_W, _PHASE_H))

        draw_eyebrow(surface, (8, 16), "Ustawienia")

        # Top-N slider
        topn_lbl = get_font_px(_LABEL_PX).render(f"Top N: {self._state.topn}", True, colors.TEXT)
        surface.blit(topn_lbl, (8, 36))
        track = self._slider_rect.inflate(0, -12)
        pygame.draw.rect(surface, colors.SURFACE_2, track, border_radius=track.h // 2)
        ratio = (self._state.topn - 5) / 15.0
        filled_w = int(ratio * self._slider_rect.w)
        if filled_w > 0:
            pygame.draw.rect(
                surface,
                colors.ACCENT,
                (track.x, track.y, filled_w, track.h),
                border_radius=track.h // 2,
            )
        thumb_x = self._slider_rect.x + filled_w
        pygame.draw.circle(surface, colors.ACCENT, (thumb_x, self._slider_rect.centery), 7)

        # Show stop words checkbox
        font_small = get_font_px(_SMALL_PX)
        draw_checkbox(surface, self._checkbox_rect, self._state.show_stops_in_chart)
        chk_lbl = font_small.render("Pokaż stop words", True, colors.TEXT_2)
        surface.blit(
            chk_lbl,
            (
                self._checkbox_rect.right + 8,
                self._checkbox_rect.centery - chk_lbl.get_height() // 2,
            ),
        )

        # Stats
        y = 145
        pygame.draw.line(surface, colors.LINE, (8, y), (_LEFT_W - 8, y))
        y += 12
        font_value = get_font_px(_LABEL_PX)
        if result.freq:
            top_tok = next(iter(result.freq))
            top_cnt = result.freq[top_tok]
            hapax = sum(1 for v in result.freq.values() if v == 1)
            for label, val, col in [
                ("Najczęstszy:", f'"{top_tok}" ({top_cnt}×)', colors.ACCENT_LIGHT),
                ("Unikalne:", str(len(result.freq)), colors.TEXT),
                ("Hapax legomena:", str(hapax), colors.TEXT),
            ]:
                surface.blit(font_small.render(label, True, colors.TEXT_2), (8, y))
                y += 18
                shown = fit_text(font_value, val, _LEFT_W - 16)
                surface.blit(font_value.render(shown, True, col), (8, y))
                y += 24
        hapax_hint = font_small.render("Hapax = token jednorazowy", True, colors.TEXT_3)
        surface.blit(hapax_hint, (8, y))

        # Chart (right panel) — cached
        key = self._chart_key(result)
        if key != self._cached_key:
            self._chart_surf = _render_chart(result, self._state)
            self._cached_key = key
        if self._chart_surf:
            surface.blit(self._chart_surf, (_LEFT_W + 4, 10))

        # Insight banner
        draw_callout(
            surface,
            pygame.Rect(0, _PHASE_H - _CALLOUT_H, _W, _CALLOUT_H),
            self._make_insight(result),
        )

    def _make_insight(self, result: TokenizerState) -> str:
        vals = list(result.freq.values())
        if len(vals) >= 2 and vals[0] >= 2 * vals[1]:
            return (
                "Prawo Zipfa: najczęstszy token pojawia się ~2× częściej "
                "niż drugi — nawet w krótkich tekstach."
            )
        return (
            "Prawo Zipfa: częstotliwość tokenów spada bardzo szybko. "
            "Kilka tokenów dominuje, reszta to hapax legomena."
        )


def _render_chart(result: TokenizerState, state: SharedState) -> pygame.Surface:
    stops = STOP_WORDS_PL if state.lang == "pl" else STOP_WORDS_EN

    items = list(result.freq.items())
    if not state.show_stops_in_chart:
        items = [(t, c) for t, c in items if t.lower() not in stops]
    items = items[: state.topn]

    if not items:
        items = [("(brak tokenów)", 0)]

    tokens = [t for t, _ in items]
    counts = [c for _, c in items]
    bar_colors = [
        mpl_color(colors.TEXT_3) if t.lower() in stops else mpl_color(colors.DONE) for t in tokens
    ]

    fig, ax = plt.subplots(
        figsize=(_CHART_W / _DPI, _CHART_H / _DPI),
        dpi=_DPI,
    )
    y_pos = range(len(tokens))
    ax.barh(list(y_pos), counts, color=bar_colors, edgecolor="none")
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(tokens, fontsize=8)
    ax.set_xlabel("Częstotliwość", fontsize=8)
    ax.tick_params(labelsize=8)
    if max(counts, default=0) > 0:
        ax.axvline(x=1, color=mpl_color(colors.LINE), linestyle="--", linewidth=0.8)
    ax.invert_yaxis()
    ax.set_title(f"Top {state.topn} tokenów", fontsize=9, pad=4)
    style_axes(ax)
    # Token names are the content of this chart, so they read in TEXT_2, not caption grey.
    ax.tick_params(axis="y", labelcolor=mpl_color(colors.TEXT_2))
    # Lay out at draw time, after figure_to_surface raises the font sizes.
    fig.set_layout_engine("tight", pad=0.5)
    surf = figure_to_surface(fig, (_CHART_W, _CHART_H))
    plt.close(fig)
    return surf
