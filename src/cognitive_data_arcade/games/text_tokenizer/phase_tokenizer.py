from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerState
from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState
from cognitive_data_arcade.ui.widgets import draw_callout, draw_eyebrow

_LEFT_W = 220
_PHASE_H = 676  # the scene's phase area: 768 - 48 input bar - 44 tab bar
_W = 1024
_LABEL_PX = 14
_HINT_PX = 13
_STAT_PX = 14
_CHIP_PX = 13
_DETAIL_PX = 14
_CHIP_H = 22
_CHIP_ROW = 26
_CALLOUT_H = 46


class _Toggle:
    def __init__(self, label: str, hint: str, x: int, y: int, default: bool) -> None:
        self.label = label
        self.hint = hint
        self.x, self.y = x, y
        self.on = default
        self.rect = pygame.Rect(x, y, _LEFT_W - 16, 44)

    def handle_click(self, pos: tuple[int, int]) -> bool:
        if self.rect.collidepoint(pos):
            self.on = not self.on
            return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        knob_x = self.x + 18 if self.on else self.x + 2
        track_col = colors.ACCENT if self.on else colors.SURFACE_2
        pygame.draw.rect(surface, track_col, (self.x, self.y + 12, 32, 14), border_radius=7)
        pygame.draw.circle(surface, colors.TEXT, (knob_x + 6, self.y + 19), 6)
        lbl = get_font_px(_LABEL_PX).render(
            self.label, True, colors.TEXT if self.on else colors.TEXT_2
        )
        surface.blit(lbl, (self.x + 44, self.y + 8))
        hint_s = get_font_px(_HINT_PX).render(self.hint, True, colors.TEXT_3)
        surface.blit(hint_s, (self.x + 44, self.y + 26))


class PhaseTokenizerScene(Scene):
    def __init__(self, state: SharedState) -> None:
        self._state = state
        self._selected_idx: int | None = None
        self._done = False

        self._toggles = [
            _Toggle("Małe litery", '"CZAS" → "czas"', 8, 60, default=True),
            _Toggle("Usuń interpunkcję", '"reakcji," → "reakcji"', 8, 112, default=True),
            _Toggle("Usuń stop words", "ze, się, i, w…", 8, 164, default=False),
        ]
        self._chip_rects: list[pygame.Rect] = []

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for tog in self._toggles:
                if tog.handle_click(event.pos):
                    self._state.lowercase = self._toggles[0].on
                    self._state.rm_punct = self._toggles[1].on
                    self._state.rm_stops = self._toggles[2].on
                    self._selected_idx = None
                    return
            for idx, rect in enumerate(self._chip_rects):
                if rect.collidepoint(event.pos):
                    self._selected_idx = idx if self._selected_idx != idx else None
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

        # Left panel
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _LEFT_W, _PHASE_H))
        draw_eyebrow(surface, (8, 16), "Kroki przetwarzania")

        for tog in self._toggles:
            tog.draw(surface)

        # Stats
        y = 230
        pygame.draw.line(surface, colors.LINE, (8, y), (_LEFT_W - 8, y))
        y += 12
        draw_eyebrow(surface, (8, y), "Statystyki")
        y += 24
        font_stat = get_font_px(_STAT_PX)
        for label, val, col in [
            ("Tokeny surowe:", str(len(result.raw_tokens)), colors.TEXT),
            ("Tokeny po czyszczeniu:", str(len(result.tokens)), colors.DONE),
            ("Unikalne:", str(result.unique_count), colors.ACCENT_LIGHT),
        ]:
            val_s = font_stat.render(val, True, col)
            surface.blit(font_stat.render(label, True, colors.TEXT_2), (8, y))
            surface.blit(val_s, (_LEFT_W - 8 - val_s.get_width(), y))
            y += 24

        # Right panel — token chips
        rx = _LEFT_W + 12
        ry = 16
        eyebrow = draw_eyebrow(surface, (rx, ry), "Tokeny")
        caption = get_font_px(_HINT_PX).render(
            "Kliknij token, żeby zobaczyć szczegóły", True, colors.TEXT_3
        )
        surface.blit(caption, (eyebrow.right + 12, eyebrow.centery - caption.get_height() // 2))
        ry += 26

        stops: set[str] = set()
        if not self._state.rm_stops:
            from cognitive_data_arcade.games.text_tokenizer.stop_words import (
                STOP_WORDS_EN,
                STOP_WORDS_PL,
            )

            stops = STOP_WORDS_PL if self._state.lang == "pl" else STOP_WORDS_EN

        font_chip = get_font_px(_CHIP_PX)
        chip_rects: list[pygame.Rect] = []
        cx, cy = rx, ry
        right = _W - 12
        for i, tok in enumerate(result.tokens):
            is_stop = tok.lower() in stops
            is_sel = i == self._selected_idx
            label = fit_text(font_chip, tok, right - rx - 12)
            tw = font_chip.size(label)[0] + 12
            if cx + tw > right:
                cx = rx
                cy += _CHIP_ROW
            chip_rect = pygame.Rect(cx, cy, tw, _CHIP_H)
            chip_rects.append(chip_rect)

            if is_sel:
                bg, border, col = colors.ACCENT_BG, colors.ACCENT_LIGHT, colors.ACCENT_LIGHT
            else:
                bg, border = colors.SURFACE, colors.LINE
                col = colors.TEXT_3 if is_stop else colors.DONE
            pygame.draw.rect(surface, bg, chip_rect, border_radius=_CHIP_H // 2)
            pygame.draw.rect(surface, border, chip_rect, 1, border_radius=_CHIP_H // 2)
            tok_s = font_chip.render(label, True, col)
            surface.blit(tok_s, tok_s.get_rect(center=chip_rect.center))
            cx += tw + 6

        self._chip_rects = chip_rects
        cy += _CHIP_H + 12

        # Selected token detail
        if self._selected_idx is not None and self._selected_idx < len(result.tokens):
            tok = result.tokens[self._selected_idx]
            count = result.freq.get(tok, 0)
            positions = [i for i, t in enumerate(result.tokens) if t == tok]
            font_detail = get_font_px(_DETAIL_PX)
            detail = f'"{tok}" pojawia się {count}× · pozycje: {positions[:6]}'
            det_s = font_detail.render(
                fit_text(font_detail, detail, right - rx), True, colors.ACCENT_LIGHT
            )
            surface.blit(det_s, (rx, cy))

        # Insight banner
        insight = self._make_insight(result, stops)
        draw_callout(
            surface,
            pygame.Rect(_LEFT_W, _PHASE_H - _CALLOUT_H, _W - _LEFT_W, _CALLOUT_H),
            insight,
        )

    def _make_insight(self, result: TokenizerState, stops: set[str]) -> str:
        if not self._toggles[0].on:
            lowers = [t.lower() for t in result.raw_tokens]
            has_case_dup = any(t != t.lower() and t.lower() in lowers for t in result.raw_tokens)
            if has_case_dup:
                return (
                    "Bez małych liter te same słowa to różne tokeny — "
                    "słownik jest sztucznie większy."
                )
        if self._toggles[2].on and stops:
            removed = sum(1 for t in result.raw_tokens if t.lower() in stops)
            if removed:
                pct = round(100 * removed / max(1, len(result.raw_tokens)))
                return f"Usunięto {removed} stop words — słownik skurczył się o ~{pct}%."
        return "Kliknij token, żeby zobaczyć, ile razy występuje w tekście."
