from __future__ import annotations

from collections import Counter

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerState
from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState
from cognitive_data_arcade.ui.widgets import draw_callout, draw_segmented, segmented_layout

_PHASE_H = 676  # the scene's phase area: 768 - 48 input bar - 44 tab bar
_W = 1024
_CHIP_PX = 13
_CHIP_H = 22
_CHIP_ROW = 28
_CALLOUT_H = 46
_EDGE = 12

_SIZES = [(1, "Unigramy (1)"), (2, "Bigramy (2)"), (3, "Trigramy (3)")]


def _ngram_label(gram: tuple[str, ...]) -> str:
    """An n-gram as chip text: its tokens joined by middle dots."""
    return " · ".join(gram)


class PhaseNgramsScene(Scene):
    def __init__(self, state: SharedState) -> None:
        self._state = state
        self._done = False
        self._btn_rects: list[pygame.Rect] = []

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self._btn_rects):
                if rect.collidepoint(event.pos):
                    self._state.ngram_n = _SIZES[i][0]
                    return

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

        # Selector row
        labels = [label for _, label in _SIZES]
        active = next((i for i, (n, _) in enumerate(_SIZES) if n == self._state.ngram_n), 0)
        track, self._btn_rects = segmented_layout(labels, (_EDGE, 10))
        draw_segmented(surface, track, self._btn_rects, labels, active)

        # N-gram chips
        font = get_font_px(_CHIP_PX)
        counts = Counter(result.ngrams)
        cy = track.bottom + 14
        cx = _EDGE
        right = _W - _EDGE
        for gram, count in sorted(counts.items(), key=lambda kv: -kv[1]):
            is_repeat = count > 1
            badge = f"×{count}" if is_repeat else ""
            badge_w = get_font_px(_CHIP_PX, "medium").size(badge)[0] + 12 if is_repeat else 0
            label = fit_text(font, _ngram_label(gram), right - _EDGE - badge_w - 12)
            lw = font.size(label)[0] + 12
            total_w = lw + badge_w
            if cx + total_w > right:
                cx = _EDGE
                cy += _CHIP_ROW
            if cy > _PHASE_H - 60 - _CHIP_H:
                break

            chip_rect = pygame.Rect(cx, cy, total_w, _CHIP_H)
            radius = _CHIP_H // 2
            if is_repeat:
                pygame.draw.rect(surface, colors.ACCENT_BG, chip_rect, border_radius=radius)
                pygame.draw.rect(surface, colors.ACCENT_BORDER, chip_rect, 1, border_radius=radius)
                badge_rect = pygame.Rect(cx + lw, cy, badge_w, _CHIP_H)
                pygame.draw.rect(
                    surface,
                    colors.ACCENT,
                    badge_rect,
                    border_top_right_radius=radius,
                    border_bottom_right_radius=radius,
                )
                bs = get_font_px(_CHIP_PX, "medium").render(badge, True, colors.TEXT)
                surface.blit(bs, bs.get_rect(center=badge_rect.center))
                col = colors.ACCENT_LIGHT
            else:
                pygame.draw.rect(surface, colors.SURFACE, chip_rect, border_radius=radius)
                pygame.draw.rect(surface, colors.LINE, chip_rect, 1, border_radius=radius)
                col = colors.TEXT_2
            tok_s = font.render(label, True, col)
            surface.blit(tok_s, (cx + 6, chip_rect.centery - tok_s.get_height() // 2))

            cx += total_w + 8

        # Insight banner
        draw_callout(
            surface,
            pygame.Rect(0, _PHASE_H - _CALLOUT_H, _W, _CALLOUT_H),
            self._make_insight(result, counts),
        )

    def _make_insight(self, result: TokenizerState, counts: Counter) -> str:
        n = self._state.ngram_n
        if n >= 3 and len(result.tokens) < 6:
            return "Tekst za krótki na powtarzające się trigramy — spróbuj dłuższego."
        repeated = [(g, c) for g, c in counts.items() if c > 1]
        if repeated and n > 1:
            top = max(repeated, key=lambda x: x[1])
            gram_str = " ".join(top[0])
            return (
                f'"{gram_str}" pojawia się {top[1]}× — '
                f"n-gramy wykrywają kolokacje, których unigramy nie widzą."
            )
        return "N-gramy = sekwencje N sąsiadujących tokenów. Wyróżnione = powtarzające się."
