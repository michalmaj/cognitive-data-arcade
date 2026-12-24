# src/cognitive_data_arcade/games/word_weight_factory/step_corpus.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.text_tokenizer.stop_words import STOP_WORDS_EN, STOP_WORDS_PL
from cognitive_data_arcade.games.word_weight_factory.corpus import CorpusState
from cognitive_data_arcade.games.word_weight_factory.engine import WeightMatrix
from cognitive_data_arcade.games.word_weight_factory.step_bow import draw_insight, draw_title
from cognitive_data_arcade.ui.widgets import draw_tooltip, wrap_text

_STEP_H = 720  # the scene's step area: 768 - 48 pipeline bar
_W = 804
_TEXT_PX = 14
_CHIP_PX = 13
_CHIP_H = 22
_CHIP_PAD = 6
_CHIP_GAP = 5
_CHIP_ROW = 26


class StepCorpusScene(Scene):
    def __init__(self, state: CorpusState) -> None:
        self._state = state
        self._done = False
        self._chip_data: list[tuple[pygame.Rect, str, bool]] = []  # (rect, token, is_stop)
        self._tooltip: list[str] | None = None
        self._tooltip_pos: tuple[int, int] = (0, 0)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.MOUSEBUTTONDOWN:
            return
        if event.button == 3:
            self._open_tooltip(event.pos)
        elif event.button == 1:
            self._tooltip = None

    def _open_tooltip(self, pos: tuple[int, int]) -> None:
        px, py = pos
        if px < 0 or px >= _W:
            return
        # Check chip hit
        for rect, tok, is_stop in self._chip_data:
            if rect.collidepoint(pos):
                if is_stop:
                    self._tooltip = [
                        f'Stop word: "{tok}"',
                        "",
                        "To często występujące słowo",
                        "bez wartości informacyjnej.",
                        "Włącz „Bez stop words”, aby je usunąć.",
                    ]
                else:
                    self._tooltip = [
                        f'Token: "{tok}"',
                        "",
                        "Ten token trafi do słownika.",
                        "Będzie kolumna w macierzy BoW.",
                    ]
                self._tooltip_pos = pos
                return
        # Fallback
        self._tooltip = [
            "Krok 1 — Korpus",
            "",
            "Tu widzisz tokeny dokumentu.",
            "Zielony = wejdzie do macierzy.",
            "Szary   = stop word (pomijany).",
            "",
            "PPM na tokenie = szczegóły",
        ]
        self._tooltip_pos = pos

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return None

    def draw(self, surface: pygame.Surface, matrix: WeightMatrix | None = None) -> None:
        surface.fill(colors.CANVAS)
        if matrix is None:
            return

        # Determine selected doc text and title
        docs = self._state.active_docs()
        sel = min(self._state.selected_idx, len(docs) - 1)
        if sel < 0:
            return
        title, text = docs[sel]

        draw_title(surface, f"Dokument: {title}")

        # Raw text (word-wrapped)
        font_text = get_font_px(_TEXT_PX)
        y = 34
        for ln in wrap_text(text, font_text, _W - 16)[:8]:
            surface.blit(font_text.render(ln, True, colors.READING), (8, y))
            y += font_text.get_linesize()

        # Token chips
        stops = STOP_WORDS_PL if self._state.lang == "pl" else STOP_WORDS_EN
        import string as _str

        tokens = text.split()
        if self._state.lowercase:
            tokens = [t.lower() for t in tokens]
        if self._state.rm_punct:
            tokens = [t.strip(_str.punctuation) for t in tokens]
            tokens = [t for t in tokens if t]
        if self._state.rm_stops:
            tokens = [t for t in tokens if t.lower() not in stops]

        chip_x, chip_y = 8, y + 14
        font_chip = get_font_px(_CHIP_PX)
        self._chip_data = []
        for tok in tokens:
            is_stop = tok.lower() in stops
            cw = min(font_chip.size(tok)[0] + 2 * _CHIP_PAD, _W - 16)
            if chip_x + cw > _W - 8:
                chip_x = 8
                chip_y += _CHIP_ROW
            chip_rect = pygame.Rect(chip_x, chip_y, cw, _CHIP_H)
            pygame.draw.rect(surface, colors.SURFACE, chip_rect, border_radius=_CHIP_H // 2)
            pygame.draw.rect(surface, colors.LINE, chip_rect, 1, border_radius=_CHIP_H // 2)
            lbl = font_chip.render(tok, True, colors.TEXT_3 if is_stop else colors.DONE)
            surface.blit(lbl, lbl.get_rect(center=chip_rect.center))
            self._chip_data.append((chip_rect, tok, is_stop))
            chip_x += cw + _CHIP_GAP

        # Insight banner
        n_vocab = len(matrix.vocab)
        draw_insight(
            surface,
            f"Słownik rośnie z każdym nowym dokumentem. Teraz jest {n_vocab} tokenów wspólnych.",
        )

        if self._tooltip:
            draw_tooltip(surface, self._tooltip_pos, self._tooltip)
