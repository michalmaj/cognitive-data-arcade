from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.human_vs_model import round_ui as ui
from cognitive_data_arcade.games.human_vs_model.challenge_data import ClassifyChallenge
from cognitive_data_arcade.games.human_vs_model.session import TASK_NAMES, RoundRecord

_W, _H = ui.W, ui.H
_TOP_H = ui.TOP_H
_MID = ui.MID

_LEVEL = ("Łatwy", colors.DONE)
_TASK_LABEL = "Klasyfikacja sentymentu"

_BASE_SCORE = 10
_BEAT_BONUS = 5
_AI_THINK_MS = 1500.0

_OPT_Y_START = _TOP_H + 200  # = 244
_OPT_H = 42
_OPT_STEP = 52  # height + gap


class PhaseClassifyScene(Scene):
    def __init__(
        self,
        challenges: list[ClassifyChallenge],
        round_idx: int,
        session_score: int,
        beat_ai_count: int,
        *,
        records: list[RoundRecord] | None = None,
        slots: tuple[str, ...] | None = None,
    ) -> None:
        self._challenges = challenges
        self._challenge = challenges[round_idx]
        self._round_idx = round_idx
        self._session_score = session_score
        self._beat_ai_count = beat_ai_count
        self._selected: str | None = None
        self._state = "task"  # "task" | "ai_thinking" | "reveal"
        self._ai_timer = 0.0
        self._anim_tick = 0.0
        self._dots = ""
        self._correct = False
        self._beat_ai = False
        self._round_score = 0
        self._records: list[RoundRecord] = list(records) if records is not None else []
        self._slots = slots  # the detect rounds' text order, passed on untouched
        self._done = False
        self._next: Scene | None = None

    # --- events ---------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if self._state == "reveal":
            if (
                event.type == pygame.KEYDOWN
                and event.key in ui.NEXT_KEYS
                or event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
            ):
                self._advance()
            return
        if self._state != "task":
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, opt in self._option_rects():
                if rect.collidepoint(event.pos):
                    self._submit(opt)
                    return

    def _option_rects(self) -> list[tuple[pygame.Rect, str]]:
        rects = []
        y = _OPT_Y_START
        for opt in self._challenge.options:
            rects.append((pygame.Rect(16, y, _MID - 32, _OPT_H), opt))
            y += _OPT_STEP
        return rects

    # --- state transitions ----------------------------------------------------

    def _submit(self, chosen: str) -> None:
        self._selected = chosen
        self._state = "ai_thinking"
        self._ai_timer = _AI_THINK_MS
        self._anim_tick = 0.0

    def _calc_score(self) -> None:
        ch = self._challenge
        self._correct = self._selected == ch.answer
        self._beat_ai = self._correct and ch.model_answer != ch.answer
        base = _BASE_SCORE if self._correct else 0
        bonus = _BEAT_BONUS if self._beat_ai else 0
        self._round_score = base + bonus

    def _advance(self) -> None:
        new_score = self._session_score + self._round_score
        new_beat = self._beat_ai_count + (1 if self._beat_ai else 0)
        ch = self._challenge
        record = RoundRecord(
            TASK_NAMES["classify"], self._correct, ch.model_answer == ch.answer, self._round_score
        )
        records = [*self._records, record]
        if self._round_idx < len(self._challenges) - 1:
            self._next = PhaseClassifyScene(
                self._challenges,
                self._round_idx + 1,
                new_score,
                new_beat,
                records=records,
                slots=self._slots,
            )
        else:
            from cognitive_data_arcade.games.human_vs_model.challenge_data import DETECT_CHALLENGES
            from cognitive_data_arcade.games.human_vs_model.phase_detect import PhaseDetectScene

            self._next = PhaseDetectScene(
                DETECT_CHALLENGES, 0, new_score, new_beat, records=records, slots=self._slots
            )
        self._done = True

    # --- update ---------------------------------------------------------------

    def update(self, dt_ms: float = 0.0) -> None:
        if self._state == "ai_thinking":
            self._ai_timer -= dt_ms
            self._anim_tick += dt_ms
            self._dots = "." * (int(self._anim_tick / 400) % 4)
            if self._ai_timer <= 0:
                self._calc_score()
                self._state = "reveal"

    # --- draw -----------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        ui.draw_bar(surface, "classify", _TASK_LABEL, self._round_idx, self._session_score)
        ui.draw_halves(surface, _TASK_LABEL, _LEVEL)
        self._draw_left_panel(surface)
        self._draw_right_panel(surface)

    def _draw_left_panel(self, surface: pygame.Surface) -> None:
        ui.draw_text_block(surface, self._challenge.text, (ui.EDGE, ui.TEXT_Y), _MID - 2 * ui.EDGE)
        for rect, opt in self._option_rects():
            ui.draw_option(
                surface,
                rect,
                opt,
                self._state,
                opt == self._selected,
                self._correct,
                answer=opt == self._challenge.answer,
            )
        ui.draw_player_footer(surface, self._state, self._round_score, _TOP_H + 380)

    def _draw_right_panel(self, surface: pygame.Surface) -> None:
        if self._state == "task":
            ui.draw_ai_waiting(surface)
        elif self._state == "ai_thinking":
            ui.draw_ai_thinking(surface, self._dots)
        elif self._state == "reveal":
            ch = self._challenge
            ai_correct = ch.model_answer == ch.answer
            ui.draw_ai_reveal(
                surface,
                ch.model_answer,
                ai_correct,
                "poprawnie" if ai_correct else "błąd",
                _BEAT_BONUS if self._beat_ai else None,
                ch.explanation,
            )

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
