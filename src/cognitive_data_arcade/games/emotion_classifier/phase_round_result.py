# src/cognitive_data_arcade/games/emotion_classifier/phase_round_result.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.emotion_classifier.lexicon import TRAP_LABELS
from cognitive_data_arcade.games.emotion_classifier.phase_round import (
    CHIP_H,
    ENTER_KEYS,
    TOTAL_ROUNDS,
    VERDICT_LABELS,
    draw_chip,
    layout_chips,
    round_title,
    signed,
    word_key,
)
from cognitive_data_arcade.games.emotion_classifier.sentences import Sentence
from cognitive_data_arcade.ui.lab_panel import (
    EYEBROW_GAP,
    draw_card,
    draw_key_value,
    draw_stat_row,
)
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    button_row,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import (
    draw_button,
    draw_callout,
    draw_eyebrow,
    draw_mark,
    wrap_text,
)

_NEGATION_WORDS = {"nie", "nikt", "żadnych", "żadne", "nigdy"}
_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_CARD_X = CARD.x + _PAD
_CARD_RIGHT = CARD.right - _PAD
_ROW_STEP = 28
_SECTION_GAP = 24
_MARK = 14
_ANNOT_PX = 13
_ANNOT_H = 18  # room for a weight or "NEG" above each chip
_CALLOUT_PX = 14
_CALLOUT_PAD = 10


def _callout_height(text: str, width: int) -> int:
    """A callout tall enough for every line of *text* (draw_callout drops the rest)."""
    font = get_font_px(_CALLOUT_PX)
    lines = wrap_text(text, font, width - 24)  # draw_callout pads 12 px each side
    return len(lines) * (font.get_height() + 2) + 2 * _CALLOUT_PAD


class PhaseRoundResultScene(Scene):
    def __init__(
        self,
        sentences: list[Sentence],
        sentence: Sentence,
        tagged_words: dict[str, str],
        result: dict,
        round_idx: int,
        session_score: int,
        round_results: list[dict],
    ) -> None:
        self._sentences = sentences
        self._sentence = sentence
        self._tagged = tagged_words
        self._result = result
        self._round_idx = round_idx
        self._session_score = session_score
        self._round_results = round_results
        self._done = False
        self._next: Scene | None = None

    def _is_last(self) -> bool:
        return self._round_idx + 1 >= len(self._sentences)

    def _label(self) -> str:
        return "Podsumowanie" if self._is_last() else "Następna runda"

    def next_rect(self) -> pygame.Rect:
        return button_row([(self._label(), "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN and (
            event.key in ENTER_KEYS or event.key == pygame.K_SPACE
        ):
            self._advance()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.next_rect().collidepoint(event.pos):
                self._advance()

    def _advance(self) -> None:
        if not self._is_last():
            from cognitive_data_arcade.games.emotion_classifier.phase_round import PhaseRoundScene

            self._next = PhaseRoundScene(
                sentences=self._sentences,
                round_idx=self._round_idx + 1,
                session_score=self._session_score,
                round_results=self._round_results,
            )
        else:
            from cognitive_data_arcade.games.emotion_classifier.phase_session_result import (
                PhaseSessionResultScene,
            )

            self._next = PhaseSessionResultScene(
                session_score=self._session_score,
                round_results=self._round_results,
            )
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            f"{round_title(self._round_idx, self._sentence)} — wynik",
            self._round_idx,
            TOTAL_ROUNDS,
            self._session_score,
        )
        self._draw_card(surface)
        self._draw_column(surface)

    def _draw_card(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Zdanie oczami leksykonu")
        words = self._sentence.text.split()
        rects = layout_chips(words, y, row_extra=_ANNOT_H)
        font = get_font_px(_ANNOT_PX, "medium")
        for rect, word in zip(rects, words, strict=True):
            key = word_key(word)
            weight = self._sentence.word_scores.get(key)
            tag = None
            note = ""
            if weight is not None and weight != 0:
                tag = "positive" if weight > 0 else "negative"
                note = signed(weight)
            elif key in _NEGATION_WORDS:
                note = "NEG"
            draw_chip(surface, rect, word, tag)
            if key in _NEGATION_WORDS:
                pygame.draw.rect(surface, colors.TEXT_2, rect, 2, border_radius=CHIP_H // 2)
            if note:
                color = colors.TEXT if weight else colors.TEXT_2
                label = font.render(note, True, color)
                surface.blit(label, (rect.centerx - label.get_width() // 2, rect.y - _ANNOT_H))
        y = max(r.bottom for r in rects) + 12
        legend = get_font_px(13).render(
            "Liczba nad słowem to jego waga w słowniku. NEG — słowo przeczące.",
            True,
            colors.TEXT_3,
        )
        surface.blit(legend, (_CARD_X, y))
        y += legend.get_height() + _SECTION_GAP

        draw_eyebrow(surface, (_CARD_X, y), TRAP_LABELS.get(self._sentence.trap, ""))
        y += EYEBROW_GAP
        width = _CARD_RIGHT - _CARD_X
        rect = pygame.Rect(_CARD_X, y, width, _callout_height(self._sentence.explanation, width))
        draw_callout(surface, rect, self._sentence.explanation)

    def _verdict_row(
        self, surface: pygame.Surface, y: int, label: str, verdict: str, ok: bool | None
    ) -> None:
        right = _RIGHT if ok is None else _RIGHT - _MARK - 8
        draw_stat_row(surface, _X, right, y, label, VERDICT_LABELS.get(verdict, verdict))
        if ok is not None:
            text_h = get_font_px(15).get_height()
            draw_mark(
                surface, pygame.Rect(_RIGHT - _MARK, y + (text_h - _MARK) // 2, _MARK, _MARK), ok
            )

    def _draw_column(self, surface: pygame.Surface) -> None:
        r = self._result
        truth = self._sentence.truth
        lexicon = r.get("lexicon_verdict", truth)
        player = r.get("player_verdict", truth)
        y = draw_card(surface, COLUMN, "Werdykty")
        self._verdict_row(surface, y, "Leksykon", lexicon, lexicon == truth)
        y += _ROW_STEP
        self._verdict_row(surface, y, "Twoja ocena", player, player == truth)
        y += _ROW_STEP
        self._verdict_row(surface, y, "Prawda", truth, None)
        y += _ROW_STEP + _SECTION_GAP

        draw_eyebrow(surface, (_X, y), "Punkty")
        y += EYEBROW_GAP
        rows = (
            ("Trafione tagi", signed(r["correct_pts"])),
            ("Błędne tagi", signed(r["wrong_pts"])),
            ("Pobity leksykon", signed(r["beat_bonus"])),
            ("Szybkość", signed(r["speed_bonus"])),
        )
        for label, value in rows:
            draw_stat_row(surface, _X, _RIGHT, y, label, value)
            y += _ROW_STEP
        draw_key_value(surface, (_X, y + 8), f"{signed(r['round_score'])} pkt")

        draw_button(surface, self.next_rect().topleft, self._label(), "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
