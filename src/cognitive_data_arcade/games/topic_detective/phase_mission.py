from __future__ import annotations

import random

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.topic_detective.missions import Mission, build_session
from cognitive_data_arcade.games.topic_detective.topic_data import TOPICS
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    FOOTER_Y,
    button_row,
    draw_option,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import (
    draw_button,
    draw_eyebrow,
    draw_key_hints,
    draw_mark,
    draw_mini_bar,
    draw_tooltip,
    wrap_text,
)

TOTAL_ROUNDS = 8
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
TYPE_TITLES = {
    "name_topic": "Nazwij temat",
    "assign_doc": "Przypisz dokument",
    "intruder": "Intruz w temacie",
}
_POINTS = {"name_topic": (15, -5), "assign_doc": (20, -5), "intruder": (25, -10)}

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TEXT_W = _RIGHT - _X
_CARD_X = CARD.x + _PAD
_CARD_RIGHT = CARD.right - _PAD
_CARD_W = _CARD_RIGHT - _CARD_X
_SECTION_GAP = 20
_OPTION_H = 40
_OPTION_GAP = 8
_CHIP_PX = 15
_CHIP_H = 32
_CHIP_PAD_X = 12
_CHIP_GAP = 8
_CHIP_ROW_GAP = 10
_DOC_PX = 15
_ROW_H = 40
_ROW_GAP = 6
_NAME_W = 96
_BAR_H = 10
_VERDICT_PX = 17
_KEY_VALUE_PX = 28
_MARK = 14
_FOOTER = (("klik", "wybierz"), ("Enter", "zatwierdź"), ("PPM", "podpowiedź"))
_FOOTER_REVEALED = (("Enter", "dalej"), ("PPM", "podpowiedź"))


def start_session() -> PhaseMissionScene:
    """Round 1 of a new session."""
    return PhaseMissionScene(build_session(), 0, 0, [])


def topic_label(key: str) -> str:
    return TOPICS[key]["label_pl"] if key in TOPICS else key


class PhaseMissionScene(Scene):
    def __init__(
        self,
        missions: list[Mission],
        round_idx: int,
        session_score: int,
        round_results: list[dict],
    ) -> None:
        self._missions = missions
        self._mission = missions[round_idx]
        self._round_idx = round_idx
        self._session_score = session_score
        self._round_results = round_results
        self._selected: set[str] = set()
        self._hint_visible = False
        self._hint_pos: tuple[int, int] = (0, 0)
        self._revealed = False
        self._round_result: dict | None = None
        self._done = False
        self._next: Scene | None = None

        if self._mission.type == "intruder":
            words = list(self._mission.payload["all_words"])
            random.shuffle(words)
            self._intruder_words = words
        else:
            self._intruder_words = []

    # ── geometry ───────────────────────────────────────────────────────────────

    def _material_top(self) -> int:
        return CARD.y + _PAD + EYEBROW_GAP

    def chip_rects(self) -> list[tuple[pygame.Rect, str]]:
        """The card's word chips: the five words, or the intruder candidates."""
        m = self._mission
        if m.type == "assign_doc":
            return []
        words = self._intruder_words if m.type == "intruder" else list(m.payload["top5_words"])
        font = get_font_px(_CHIP_PX)
        x, y = _CARD_X, self._material_top()
        rects = []
        for word in words:
            w = font.size(word)[0] + 2 * _CHIP_PAD_X
            if x > _CARD_X and x + w > _CARD_RIGHT:
                x = _CARD_X
                y += _CHIP_H + _CHIP_ROW_GAP
            rects.append((pygame.Rect(x, y, w, _CHIP_H), word))
            x += w + _CHIP_GAP
        return rects

    def _doc_lines(self) -> list[str]:
        return wrap_text(self._mission.payload["text_pl"], get_font_px(_DOC_PX), _CARD_W)

    def _material_bottom(self) -> int:
        if self._mission.type == "assign_doc":
            font = get_font_px(_DOC_PX)
            return self._material_top() + len(self._doc_lines()) * font.get_linesize()
        return max(r.bottom for r, _ in self.chip_rects())

    def _question(self) -> str:
        m = self._mission
        if m.type == "name_topic":
            return "Który temat pasuje do tych słów?"
        if m.type == "assign_doc":
            return "Który temat dominuje w tym tekście?"
        return f"Które słowo nie pasuje do tematu {topic_label(m.payload['topic_key'])}?"

    def _question_bottom(self) -> int:
        font = get_font_px(15)
        lines = wrap_text(self._question(), font, _TEXT_W)
        return COLUMN.y + _PAD + EYEBROW_GAP + len(lines) * font.get_linesize()

    def _reveal_head_bottom(self) -> int:
        """The y under the verdict and the points in the reveal column."""
        verdict_h = get_font_px(_VERDICT_PX, "semibold").get_height()
        points_h = get_font_px(_KEY_VALUE_PX, "semibold").get_height()
        return COLUMN.y + _PAD + EYEBROW_GAP + verdict_h + 6 + points_h + _SECTION_GAP

    def option_rects(self) -> list[tuple[pygame.Rect, str]]:
        """The five topic answers in the column (none in an intruder mission)."""
        if self._mission.type == "intruder":
            return []
        if self._revealed:
            y = self._reveal_head_bottom() + EYEBROW_GAP
        else:
            y = self._question_bottom() + _SECTION_GAP + EYEBROW_GAP
        rects = []
        for key in TOPICS:
            rects.append((pygame.Rect(_X, y, _TEXT_W, _OPTION_H), key))
            y += _OPTION_H + _OPTION_GAP
        return rects

    def confirm_rect(self) -> pygame.Rect:
        return button_row([("Zatwierdź", "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def _next_label(self) -> str:
        return "Podsumowanie" if self._round_idx >= len(self._missions) - 1 else "Dalej"

    def next_rect(self) -> pygame.Rect:
        return button_row([(self._next_label(), "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    # ── events ─────────────────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN and (
            event.key in ENTER_KEYS or event.key == pygame.K_SPACE
        ):
            self._hint_visible = False
            if self._revealed:
                self._advance()
            elif self._selected:
                self._submit()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self._hint_visible = not self._hint_visible
            self._hint_pos = event.pos
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._hint_visible:
                self._hint_visible = False  # the click only closes the hint
                return
            self._handle_click(event.pos)

    def _handle_click(self, pos: tuple[int, int]) -> None:
        if self._revealed:
            if self.next_rect().collidepoint(pos):
                self._advance()
            return
        if self.confirm_rect().collidepoint(pos):
            if self._selected:
                self._submit()
            return
        for rect, key in self.option_rects():
            if rect.collidepoint(pos):
                self._selected = {key}
                return
        if self._mission.type == "intruder":
            for rect, word in self.chip_rects():
                if rect.collidepoint(pos):
                    self._selected = set() if word in self._selected else {word}
                    return

    # ── submit / advance ───────────────────────────────────────────────────────

    def _submit(self) -> None:
        if self._revealed or not self._selected:
            return
        m = self._mission
        is_correct = next(iter(self._selected)) == m.answer
        win, lose = _POINTS[m.type]
        score = max(0, win if is_correct else lose)
        self._round_result = {"type": m.type, "correct": is_correct, "score": score}
        self._revealed = True

    def _advance(self) -> None:
        if not self._revealed or self._round_result is None:
            return
        new_score = self._session_score + self._round_result["score"]
        new_results = self._round_results + [self._round_result]
        if self._round_idx < len(self._missions) - 1:
            self._next = PhaseMissionScene(
                self._missions, self._round_idx + 1, new_score, new_results
            )
        else:
            from cognitive_data_arcade.games.topic_detective.phase_result import PhaseResultScene

            self._next = PhaseResultScene(session_score=new_score, round_results=new_results)
        self._done = True

    def _answer_marks(self) -> dict[str, bool]:
        """After the reveal: a check on the right answer, a cross on a wrong choice."""
        if not self._revealed:
            return {}
        marks = {key: False for key in self._selected}
        marks[self._mission.answer] = True
        return marks

    # ── update / draw ──────────────────────────────────────────────────────────

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        m = self._mission
        title = f"Runda {self._round_idx + 1} / {TOTAL_ROUNDS} · {TYPE_TITLES[m.type]}"
        score = self._session_score
        if self._revealed and self._round_result is not None:
            title += " — wynik"
            score += self._round_result["score"]
        draw_round_bar(surface, title, self._round_idx, TOTAL_ROUNDS, score)
        self._draw_card(surface)
        if self._revealed:
            self._draw_reveal(surface)
        else:
            self._draw_column(surface)
        footer = _FOOTER_REVEALED if self._revealed else _FOOTER
        draw_key_hints(surface, (CARD.centerx, FOOTER_Y), footer)
        if self._hint_visible:
            draw_tooltip(surface, self._hint_pos, [TYPE_TITLES[m.type], m.hint_pl])

    # card

    def _draw_card(self, surface: pygame.Surface) -> None:
        m = self._mission
        eyebrow = {
            "name_topic": "Słowa",
            "assign_doc": "Dokument",
            "intruder": "Słowa do sprawdzenia",
        }[m.type]
        draw_card(surface, CARD, eyebrow)
        if m.type == "assign_doc":
            font = get_font_px(_DOC_PX)
            y = self._material_top()
            for line in self._doc_lines():
                surface.blit(font.render(line, True, colors.TEXT), (_CARD_X, y))
                y += font.get_linesize()
        else:
            marks = self._answer_marks() if m.type == "intruder" else {}
            for rect, word in self.chip_rects():
                self._draw_chip(surface, rect, word, marks.get(word))

        y = self._material_bottom() + 2 * _SECTION_GAP
        if m.type == "intruder":
            self._draw_topic_words(surface, y)
        elif m.type == "assign_doc" and self._revealed:
            self._draw_lda_bars(surface, y)
        else:
            self._draw_fingerprints(surface, y)

    def _draw_chip(
        self, surface: pygame.Surface, rect: pygame.Rect, word: str, mark: bool | None
    ) -> None:
        selected = word in self._selected and self._mission.type == "intruder"
        fill = colors.ACCENT_BG if selected else colors.SURFACE_2
        pygame.draw.rect(surface, fill, rect, border_radius=_CHIP_H // 2)
        if selected:
            pygame.draw.rect(surface, colors.ACCENT_LIGHT, rect, 2, border_radius=_CHIP_H // 2)
        label = get_font_px(_CHIP_PX).render(word, True, colors.TEXT)
        surface.blit(label, (rect.x + _CHIP_PAD_X, rect.centery - label.get_height() // 2))
        if mark is not None:
            size = _MARK + 4
            badge = pygame.Rect(rect.right - size // 2, rect.y - size // 2, size, size)
            pygame.draw.rect(surface, colors.CANVAS, badge, border_radius=size // 2)
            draw_mark(surface, badge.inflate(-4, -4), mark)

    def _draw_fingerprints(self, surface: pygame.Surface, y: int) -> None:
        draw_eyebrow(surface, (_CARD_X, y), "Odciski palców tematów")
        y += EYEBROW_GAP
        name_font = get_font_px(15, "medium")
        words_font = get_font_px(14)
        for td in TOPICS.values():
            row = pygame.Rect(_CARD_X, y, _CARD_W, _ROW_H)
            pygame.draw.rect(surface, colors.SURFACE_2, row, border_radius=8)
            name = name_font.render(td["label_pl"], True, colors.TEXT)
            surface.blit(name, (row.x + 12, row.centery - name.get_height() // 2))
            words = words_font.render(" · ".join(td["words"][:5]), True, colors.TEXT_2)
            surface.blit(words, (row.x + 12 + _NAME_W, row.centery - words.get_height() // 2))
            y += _ROW_H + _ROW_GAP

    def _draw_topic_words(self, surface: pygame.Surface, y: int) -> None:
        key = self._mission.payload["topic_key"]
        draw_eyebrow(surface, (_CARD_X, y), f"Słowa tematu: {topic_label(key)}")
        y += EYEBROW_GAP
        draw_paragraph(surface, " · ".join(TOPICS[key]["words"]), (_CARD_X, y), _CARD_W, px=15)

    def _draw_lda_bars(self, surface: pygame.Surface, y: int) -> None:
        draw_eyebrow(surface, (_CARD_X, y), "Rozkład LDA")
        y += EYEBROW_GAP
        name_font = get_font_px(15, "medium")
        pct_font = get_font_px(15)
        pct_w = pct_font.size("100%")[0]
        track_x = _CARD_X + _NAME_W
        track_w = _CARD_W - _NAME_W - pct_w - 16
        weights = self._mission.payload["weights"]
        for key, weight in sorted(weights.items(), key=lambda kv: -kv[1]):
            name = name_font.render(topic_label(key), True, colors.TEXT)
            surface.blit(name, (_CARD_X, y + (_ROW_H - name.get_height()) // 2))
            track = pygame.Rect(track_x, y + (_ROW_H - _BAR_H) // 2, track_w, _BAR_H)
            draw_mini_bar(surface, track, weight, colors.ACCENT_LIGHT)
            pct = pct_font.render(f"{round(weight * 100)}%", True, colors.TEXT)
            surface.blit(pct, (_CARD_RIGHT - pct.get_width(), y + (_ROW_H - pct.get_height()) // 2))
            y += _ROW_H

    # column

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, TYPE_TITLES[self._mission.type])
        draw_paragraph(surface, self._question(), (_X, y), _TEXT_W, px=15, color=colors.TEXT)
        y = self._question_bottom() + _SECTION_GAP
        draw_eyebrow(surface, (_X, y), "Odpowiedź")
        y += EYEBROW_GAP
        if self._mission.type == "intruder":
            if self._selected:
                chosen = f"Wybrane: {next(iter(self._selected))}"
                draw_paragraph(surface, chosen, (_X, y), _TEXT_W, px=15, color=colors.TEXT)
            else:
                note = "Kliknij słowo w karcie."
                draw_paragraph(surface, note, (_X, y), _TEXT_W, color=colors.TEXT_3)
        for rect, key in self.option_rects():
            draw_option(surface, rect, topic_label(key), selected=key in self._selected)
        kind = "primary" if self._selected else "disabled"
        draw_button(surface, self.confirm_rect().topleft, "Zatwierdź", kind, keycap="Enter")

    def _draw_reveal(self, surface: pygame.Surface) -> None:
        m = self._mission
        r = self._round_result or {"score": 0, "correct": False}
        y = draw_card(surface, COLUMN, "Wynik misji")
        ok = bool(r["correct"])
        text, color = ("Dobrze!", colors.DONE) if ok else ("Niestety", colors.ERROR)
        verdict = get_font_px(_VERDICT_PX, "semibold").render(text, True, color)
        mark = pygame.Rect(_X, y + (verdict.get_height() - _MARK) // 2, _MARK, _MARK)
        draw_mark(surface, mark, ok)
        surface.blit(verdict, (_X + _MARK + 8, y))
        y += verdict.get_height() + 6
        draw_key_value(surface, (_X, y), f"+{r['score']} pkt" if r["score"] else "0 pkt")
        y = self._reveal_head_bottom()

        if m.type == "intruder":
            draw_eyebrow(surface, (_X, y), "Poprawna odpowiedź")
            y += EYEBROW_GAP
            y = draw_paragraph(surface, m.answer, (_X, y), _TEXT_W, px=15, color=colors.TEXT)
        else:
            draw_eyebrow(surface, (_X, y), "Odpowiedź")
            marks = self._answer_marks()
            for rect, key in self.option_rects():
                label = topic_label(key)
                draw_option(
                    surface, rect, label, selected=key in self._selected, mark=marks.get(key)
                )
                y = rect.bottom
        y += _SECTION_GAP
        draw_eyebrow(surface, (_X, y), "Wyjaśnienie")
        y += EYEBROW_GAP
        draw_paragraph(surface, m.hint_pl, (_X, y), _TEXT_W)
        draw_button(
            surface, self.next_rect().topleft, self._next_label(), "primary", keycap="Enter"
        )

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
