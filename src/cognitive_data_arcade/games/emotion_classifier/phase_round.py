# src/cognitive_data_arcade/games/emotion_classifier/phase_round.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.emotion_classifier.lexicon import (
    LEXICON,
    TRAP_HINTS,
    classify,
    compute_round_score,
)
from cognitive_data_arcade.games.emotion_classifier.sentences import (
    SENTENCE_BANK,
    Sentence,
    draw_session,
)
from cognitive_data_arcade.ui.lab_panel import (
    EYEBROW_GAP,
    draw_card,
    draw_key_value,
    draw_stat_row,
)
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    FOOTER_Y,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import (
    draw_button,
    draw_eyebrow,
    draw_key_hints,
    draw_segmented,
    draw_tooltip,
    segmented_layout,
    wrap_text,
)

TOTAL_ROUNDS = 8
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
VERDICTS = ("positive", "negative", "neutral")
VERDICT_LABELS = {"positive": "Pozytywny", "negative": "Negatywny", "neutral": "Neutralny"}
BONUS_SECONDS = 15.0
SPEED_BONUS = 5
TRAP_TITLES = {
    "clear_pos": "Łatwe zdanie",
    "clear_neg": "Łatwe zdanie",
    "negation": "Pułapka: Negacja",
    "intensity": "Pułapka: Intensywność",
    "irony": "Pułapka: Ironia",
    "mixed": "Pułapka: Mieszany",
}
INSTRUCTION = "Oznacz słowa tak, jak widzi je słownik: LPM — pozytywne, PPM — negatywne."

_VERDICT_KEYS = {
    pygame.K_1: "positive",
    pygame.K_KP1: "positive",
    pygame.K_2: "negative",
    pygame.K_KP2: "negative",
    pygame.K_3: "neutral",
    pygame.K_KP3: "neutral",
}
_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_CARD_X = CARD.x + _PAD
_CARD_RIGHT = CARD.right - _PAD
_SECTION_GAP = 24
_ROW_STEP = 28
_MAX_WORD_ROWS = 8
CHIP_PX = 15
CHIP_H = 32
CHIP_PAD_X = 12
CHIP_GAP = 8
CHIP_ROW_GAP = 10
_LEGEND_PX = 13
_FOOTER = (("LPM / PPM", "oznacz słowo"), ("1 2 3", "ocena"), ("PPM", "podpowiedź (poza słowem)"))


def start_session() -> PhaseRoundScene:
    """Round 1 of a new session."""
    return PhaseRoundScene(draw_session(SENTENCE_BANK), 0, 0, [])


def round_title(round_idx: int, sentence: Sentence) -> str:
    return f"Runda {round_idx + 1} / {TOTAL_ROUNDS} · {TRAP_TITLES[sentence.trap]}"


def word_key(word: str) -> str:
    """The dictionary form of a chip: no trailing punctuation, lower case."""
    return word.rstrip(".,;:!?").lower()


def signed(value: int) -> str:
    """An integer with its sign and a typographic minus; a bare "0" for zero."""
    if value > 0:
        return f"+{value}"
    if value < 0:
        return f"−{-value}"
    return "0"


def clock_text(elapsed_s: float) -> str:
    secs = int(elapsed_s)
    return f"{secs // 60}:{secs % 60:02d}"


def layout_chips(
    words: list[str], top: int, left: int = _CARD_X, right: int = _CARD_RIGHT, row_extra: int = 0
) -> list[pygame.Rect]:
    """Chip rects for *words*, wrapped between *left* and *right* from *top*.

    *row_extra* is room kept above each row (for annotations).
    """
    font = get_font_px(CHIP_PX)
    rects: list[pygame.Rect] = []
    x, y = left, top + row_extra
    for word in words:
        w = font.size(word)[0] + 2 * CHIP_PAD_X
        if x > left and x + w > right:
            x = left
            y += CHIP_H + CHIP_ROW_GAP + row_extra
        rects.append(pygame.Rect(x, y, w, CHIP_H))
        x += w + CHIP_GAP
    return rects


def draw_chip(surface: pygame.Surface, rect: pygame.Rect, word: str, tag: str | None) -> None:
    """A word chip: tinted DONE for positive, ERROR for negative, SURFACE_2 when untagged."""
    radius = CHIP_H // 2
    if tag in ("positive", "negative"):
        token = colors.DONE if tag == "positive" else colors.ERROR
        pygame.draw.rect(
            surface, colors.mix(token, colors.SURFACE, 0.85), rect, border_radius=radius
        )
        pygame.draw.rect(surface, token, rect, 2, border_radius=radius)
        color = token
    else:
        pygame.draw.rect(surface, colors.SURFACE_2, rect, border_radius=radius)
        color = colors.TEXT
    label = get_font_px(CHIP_PX).render(word, True, color)
    surface.blit(label, (rect.x + CHIP_PAD_X, rect.centery - label.get_height() // 2))


class PhaseRoundScene(Scene):
    def __init__(
        self,
        sentences: list[Sentence],
        round_idx: int,
        session_score: int,
        round_results: list[dict],
    ) -> None:
        self._sentences = sentences
        self._sentence = sentences[round_idx]
        self._round_idx = round_idx
        self._session_score = session_score
        self._round_results = round_results
        self._tagged: dict[str, str] = {}  # word key → "positive" | "negative"
        self._verdict: str | None = None
        self._elapsed: float = 0.0
        self._hint_visible: bool = False
        self._hint_pos: tuple[int, int] = (0, 0)
        self._chips: list[tuple[pygame.Rect, str]] | None = None
        self._done = False
        self._next: Scene | None = None

    # ── layout ─────────────────────────────────────────────────────────────────

    def _instruction_bottom(self) -> int:
        top = CARD.y + _PAD + EYEBROW_GAP
        font = get_font_px(14)
        lines = wrap_text(INSTRUCTION, font, _CARD_RIGHT - _CARD_X)
        return top + len(lines) * font.get_linesize()

    def chip_rects(self) -> list[tuple[pygame.Rect, str]]:
        if self._chips is None:
            words = self._sentence.text.split()
            rects = layout_chips(words, self._instruction_bottom() + 16)
            self._chips = list(zip(rects, words, strict=True))
        return self._chips

    def _chips_bottom(self) -> int:
        return max(r.bottom for r, _ in self.chip_rects())

    def _segments(self) -> tuple[pygame.Rect, list[pygame.Rect]]:
        top = self._chips_bottom() + 12 + get_font_px(_LEGEND_PX).get_linesize() + _SECTION_GAP
        labels = [VERDICT_LABELS[v] for v in VERDICTS]
        return segmented_layout(labels, (_CARD_X, top + EYEBROW_GAP))

    def segment_rects(self) -> list[pygame.Rect]:
        return self._segments()[1]

    def confirm_rect(self) -> pygame.Rect:
        return button_row([("Zatwierdź", "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def _chip_at(self, pos: tuple[int, int]) -> str | None:
        for rect, word in self.chip_rects():
            if rect.collidepoint(pos):
                return word
        return None

    # ── events ─────────────────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN:
            if event.key in ENTER_KEYS or event.key == pygame.K_SPACE:
                self._hint_visible = False
                self._submit()
            elif event.key in _VERDICT_KEYS:
                self._verdict = _VERDICT_KEYS[event.key]
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button not in (1, 3):
            return
        if self._hint_visible:
            self._hint_visible = False  # the click only closes the hint
            return

        word = self._chip_at(event.pos)
        if event.button == 3:
            if word is None:
                self._hint_visible = True
                self._hint_pos = event.pos
            else:
                self._toggle(word, "negative")
            return
        if word is not None:
            self._toggle(word, "positive")
            return
        for verdict, rect in zip(VERDICTS, self.segment_rects(), strict=True):
            if rect.collidepoint(event.pos):
                self._verdict = verdict
                return
        if self.confirm_rect().collidepoint(event.pos):
            self._submit()

    def _toggle(self, word: str, tag: str) -> None:
        key = word_key(word)
        if self._tagged.get(key) == tag:
            del self._tagged[key]
        else:
            self._tagged[key] = tag

    def _submit(self) -> None:
        if self._verdict is None:
            return
        s = self._sentence
        correct_pts, wrong_pts, beat_bonus, speed_bonus = compute_round_score(
            self._tagged, s.word_scores, s.truth, self._elapsed, self._verdict
        )
        lexicon_verdict, _ = classify(s.word_scores)
        round_score = max(0, correct_pts + wrong_pts + beat_bonus + speed_bonus)
        result = {
            "trap": s.trap,
            "beat_lexicon": beat_bonus > 0,
            "correct_pts": correct_pts,
            "wrong_pts": wrong_pts,
            "beat_bonus": beat_bonus,
            "speed_bonus": speed_bonus,
            "round_score": round_score,
            "player_verdict": self._verdict,
            "lexicon_verdict": lexicon_verdict,
            "player_ok": self._verdict == s.truth,
            "lexicon_ok": lexicon_verdict == s.truth,
        }
        from cognitive_data_arcade.games.emotion_classifier.phase_round_result import (
            PhaseRoundResultScene,
        )

        self._next = PhaseRoundResultScene(
            sentences=self._sentences,
            sentence=s,
            tagged_words=dict(self._tagged),
            result=result,
            round_idx=self._round_idx,
            session_score=self._session_score + round_score,
            round_results=self._round_results + [result],
        )
        self._done = True

    # ── update / draw ───────────────────────────────────────────────────────────

    def update(self, dt_ms: float = 0.0) -> None:
        self._elapsed += dt_ms / 1000.0

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            round_title(self._round_idx, self._sentence),
            self._round_idx,
            TOTAL_ROUNDS,
            self._session_score,
        )
        self._draw_card(surface)
        self._draw_column(surface)
        draw_key_hints(surface, (CARD.centerx, FOOTER_Y), _FOOTER)
        if self._hint_visible:
            trap = self._sentence.trap
            draw_tooltip(surface, self._hint_pos, [TRAP_TITLES[trap], TRAP_HINTS[trap]])

    def _draw_card(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Zdanie")
        draw_paragraph(surface, INSTRUCTION, (_CARD_X, y), _CARD_RIGHT - _CARD_X)
        for rect, word in self.chip_rects():
            draw_chip(surface, rect, word, self._tagged.get(word_key(word)))
        legend = get_font_px(_LEGEND_PX).render(
            "Kliknij słowo ponownie, aby usunąć oznaczenie.", True, colors.TEXT_3
        )
        surface.blit(legend, (_CARD_X, self._chips_bottom() + 12))

        track, segments = self._segments()
        draw_eyebrow(surface, (_CARD_X, track.y - EYEBROW_GAP), "Twoja ocena całego zdania")
        active = VERDICTS.index(self._verdict) if self._verdict is not None else -1
        labels = [VERDICT_LABELS[v] for v in VERDICTS]
        draw_segmented(surface, track, segments, labels, active)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Leksykon widzi")
        font = get_font_px(14)
        words = list(self._tagged)
        if not words:
            surface.blit(font.render("Oznacz słowa w zdaniu.", True, colors.TEXT_3), (_X, y))
            y += _ROW_STEP
        shown = words if len(words) <= _MAX_WORD_ROWS else words[: _MAX_WORD_ROWS - 1]
        for word in shown:
            weight = LEXICON.get(word)
            value = signed(weight) if weight is not None else "nie w słowniku"
            draw_stat_row(surface, _X, _RIGHT, y, word, value)
            y += _ROW_STEP
        if len(shown) < len(words):
            more = font.render(f"i {len(words) - len(shown)} więcej", True, colors.TEXT_3)
            surface.blit(more, (_X, y))
            y += _ROW_STEP

        pygame.draw.line(surface, colors.LINE, (_X, y), (_RIGHT, y))
        y += 8
        weights = {w: LEXICON[w] for w in words if w in LEXICON}
        verdict, total = classify(weights)
        draw_stat_row(surface, _X, _RIGHT, y, "Suma", signed(total))
        y += _ROW_STEP
        draw_stat_row(surface, _X, _RIGHT, y, "Werdykt leksykonu", VERDICT_LABELS[verdict])
        y += _ROW_STEP + _SECTION_GAP

        draw_eyebrow(surface, (_X, y), "Czas")
        y += EYEBROW_GAP
        y = draw_key_value(surface, (_X, y), clock_text(self._elapsed)).bottom + 6
        if self._elapsed < BONUS_SECONDS:
            line = font.render(f"bonus +{SPEED_BONUS} pkt do 0:15", True, colors.TEXT_2)
        else:
            line = font.render("bonus czasu minął", True, colors.TEXT_3)
        surface.blit(line, (_X, y))

        kind = "primary" if self._verdict is not None else "disabled"
        draw_button(surface, self.confirm_rect().topleft, "Zatwierdź", kind, keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
