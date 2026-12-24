from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.human_vs_model import round_ui as ui
from cognitive_data_arcade.games.human_vs_model.challenge_data import DetectChallenge
from cognitive_data_arcade.ui.widgets import draw_eyebrow

_W, _H = ui.W, ui.H
_TOP_H = ui.TOP_H
_MID = ui.MID

_LEVEL = ("Średni", colors.PUZZLE)
_TASK_LABEL = "Wykryj tekst człowieka"

# The two texts are stacked; the answers keep their internal values "Lewy" / "Prawy"
# (first / second text) but read as the box labels on screen.
_BOX_1 = pygame.Rect(16, 126, 480, 104)
_BOX_2 = pygame.Rect(16, 260, 480, 104)
_BOX_PAD = 10
_BOX_LABELS = {"Lewy": "Tekst 1", "Prawy": "Tekst 2"}

_BASE_SCORE = 20
_BEAT_BONUS = 10
_AI_THINK_MS = 1500.0

_BTN_LEWY = pygame.Rect(16, 384, 234, 44)  # center = (133, 406)
_BTN_PRAWY = pygame.Rect(262, 384, 234, 44)  # center = (379, 406)


class PhaseDetectScene(Scene):
    def __init__(
        self,
        challenges: list[DetectChallenge],
        round_idx: int,
        session_score: int,
        beat_ai_count: int,
    ) -> None:
        self._challenges = challenges
        self._challenge = challenges[round_idx]
        self._round_idx = round_idx
        self._session_score = session_score
        self._beat_ai_count = beat_ai_count
        self._selected: str | None = None  # "Lewy" | "Prawy"
        self._state = "task"  # "task" | "ai_thinking" | "reveal"
        self._ai_timer = 0.0
        self._anim_tick = 0.0
        self._dots = ""
        self._correct = False
        self._beat_ai = False
        self._round_score = 0
        self._done = False
        self._next: Scene | None = None

    # --- events ---------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if self._state == "reveal":
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_SPACE
                or event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
            ):
                self._advance()
            return
        if self._state != "task":
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if _BTN_LEWY.collidepoint(event.pos):
                self._submit("Lewy")
            elif _BTN_PRAWY.collidepoint(event.pos):
                self._submit("Prawy")

    # --- state transitions ----------------------------------------------------

    def _submit(self, chosen: str) -> None:
        self._selected = chosen
        self._state = "ai_thinking"
        self._ai_timer = _AI_THINK_MS
        self._anim_tick = 0.0

    def _calc_score(self) -> None:
        # Correct answer is always "Lewy" (human_text always shown on the left)
        self._correct = self._selected == "Lewy"
        self._beat_ai = self._correct  # AI always fails detect
        base = _BASE_SCORE if self._correct else 0
        bonus = _BEAT_BONUS if self._beat_ai else 0
        self._round_score = base + bonus

    def _advance(self) -> None:
        new_score = self._session_score + self._round_score
        new_beat = self._beat_ai_count + (1 if self._beat_ai else 0)
        if self._round_idx < len(self._challenges) - 1:
            self._next = PhaseDetectScene(
                self._challenges, self._round_idx + 1, new_score, new_beat
            )
        else:
            from cognitive_data_arcade.games.human_vs_model.challenge_data import (
                COMPLETE_CHALLENGES,
            )
            from cognitive_data_arcade.games.human_vs_model.phase_complete import PhaseCompleteScene

            self._next = PhaseCompleteScene(COMPLETE_CHALLENGES, 0, new_score, new_beat)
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
        ui.draw_top_bar(
            surface, _LEVEL, self._round_idx, len(self._challenges), self._session_score
        )
        ui.draw_halves(surface, _TASK_LABEL)
        self._draw_left_panel(surface)
        self._draw_right_panel(surface)

    def _draw_left_panel(self, surface: pygame.Surface) -> None:
        texts = (self._challenge.human_text, self._challenge.ai_text)
        for box, text, label in zip((_BOX_1, _BOX_2), texts, _BOX_LABELS.values(), strict=True):
            draw_eyebrow(surface, (box.x, box.y - 18), label)
            pygame.draw.rect(surface, colors.SURFACE, box, border_radius=6)
            pygame.draw.rect(surface, colors.LINE, box, 1, border_radius=6)
            ui.draw_text_block(
                surface,
                text,
                (box.x + _BOX_PAD, box.y + _BOX_PAD),
                box.w - 2 * _BOX_PAD,
            )
        for rect, value in ((_BTN_LEWY, "Lewy"), (_BTN_PRAWY, "Prawy")):
            ui.draw_option(
                surface,
                rect,
                _BOX_LABELS[value],
                self._state,
                value == self._selected,
                self._correct,
            )
        ui.draw_player_footer(surface, self._state, self._round_score, _BTN_LEWY.bottom + 24)

    def _draw_right_panel(self, surface: pygame.Surface) -> None:
        if self._state == "task":
            ui.draw_ai_waiting(surface)
        elif self._state == "ai_thinking":
            ui.draw_ai_thinking(surface, self._dots)
        elif self._state == "reveal":
            # The model always picks the second, machine-written text here.
            ui.draw_ai_reveal(
                surface,
                _BOX_LABELS["Prawy"],
                False,
                "AI się pomyliła",
                _BEAT_BONUS if self._beat_ai else None,
                self._challenge.explanation,
            )

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
