"""Act 1, Aplikant: six loan decisions, one question, the redlining reveal in place."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.bias_blind_spot.game_state import (
    ACT1_CORRECT,
    APPLICANTS,
    GameState,
)
from cognitive_data_arcade.games.bias_blind_spot.labels import (
    ANSWER_LABELS,
    TOTAL_ACTS,
    bar_title,
    shown,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    button_row,
    draw_option,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button, draw_mark

ACT = 1
_CHOICES = ("income", "zipcode", "credit")
_KEYS = {pygame.K_a: "income", pygame.K_b: "zipcode", pygame.K_c: "credit"}
_LETTERS = ("A", "B", "C")
_ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TOP = CARD.y + _PAD + EYEBROW_GAP
_GAP = 12
_APP_W = (CARD.w - 2 * _PAD - _GAP) // 2
_APP_H = (CARD.bottom - _PAD - _TOP - 2 * _GAP) // 3
_ROW_H = 26
_MARK = 14
_OPTION_H = 48
_OPTION_GAP = 10
_ZIP_ROW = 3

_QUESTION = "Co wyjaśnia te decyzje?"
_REDLINING = (
    "Algorytm nigdy nie widział rasy. Ale widział kod pocztowy: wszystkie trzy odrzucone "
    "osoby mieszkają na Pradze Pd. To redlining — dyskryminacja przez adres."
)


def _app_rect(idx: int) -> pygame.Rect:
    col, row = idx % 2, idx // 2
    return pygame.Rect(
        CARD.x + _PAD + col * (_APP_W + _GAP), _TOP + row * (_APP_H + _GAP), _APP_W, _APP_H
    )


def _rows(app: dict) -> list[tuple[str, str]]:
    return [
        ("Dochód", f"{app['income']} zł/mies."),
        ("Zatrudnienie", shown(app["employment"])),
        ("Historia kredytowa", shown(app["credit"])),
        ("Dzielnica", app["zip"]),
        ("Wskaźnik długu", f"{app['debt']}%"),
    ]


def start_session() -> PhaseApplicantScene:
    """A new session: act 1 on a fresh game state."""
    return PhaseApplicantScene(GameState())


class PhaseApplicantScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._choice: str | None = None
        self._revealed = False
        self._done = False
        self._next: Scene | None = None

    # --- geometry -------------------------------------------------------------

    def _question_bottom(self) -> int:
        font = get_font_px(18, "semibold")
        return COLUMN.y + _PAD + EYEBROW_GAP + font.get_height()

    def _option_rect(self, idx: int) -> pygame.Rect:
        y = self._question_bottom() + 16 + idx * (_OPTION_H + _OPTION_GAP)
        return pygame.Rect(_X, y, _RIGHT - _X, _OPTION_H)

    def _button_label(self) -> str:
        return "Następny akt" if self._revealed else "Zatwierdź"

    def _button_rect(self) -> pygame.Rect:
        y = COLUMN.bottom - _PAD - BUTTON_H
        return button_row([(self._button_label(), "Enter")], _RIGHT, y)[0]

    # --- flow -----------------------------------------------------------------

    def _submit(self) -> None:
        """Confirm the chosen answer and reveal the pattern on the same screen."""
        if self._choice is None or self._revealed:
            return
        self._state.act1_choice = self._choice
        self._state.act1_correct = self._choice == ACT1_CORRECT
        self._revealed = True

    def _advance(self) -> None:
        if not self._revealed or self._done:
            return
        from cognitive_data_arcade.games.bias_blind_spot.phase_engineer import PhaseEngineerScene

        self._next = PhaseEngineerScene(self._state)
        self._done = True

    def _press(self) -> None:
        if self._revealed:
            self._advance()
        else:
            self._submit()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN:
            if event.key in _ENTER:
                self._press()
            elif event.key == pygame.K_SPACE and self._revealed:
                self._advance()
            elif event.key in _KEYS and not self._revealed:
                self._choice = _KEYS[event.key]
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._button_rect().collidepoint(event.pos):
                self._press()
                return
            if self._revealed:
                return
            for i, choice in enumerate(_CHOICES):
                if self._option_rect(i).collidepoint(event.pos):
                    self._choice = choice

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    # --- draw -----------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        suffix = " — wynik" if self._revealed else ""
        draw_round_bar(
            surface, bar_title(ACT, suffix), ACT - 1, TOTAL_ACTS, self._state.score_engineer
        )
        draw_card(surface, CARD, "Decyzje kredytowe algorytmu")
        for i, app in enumerate(APPLICANTS):
            self._draw_applicant(surface, app, _app_rect(i))
        self._draw_column(surface)

    def _draw_applicant(self, surface: pygame.Surface, app: dict, rect: pygame.Rect) -> None:
        pygame.draw.rect(surface, colors.SURFACE_2, rect, border_radius=10)
        pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=10)
        x, right = rect.x + 14, rect.right - 14
        name = get_font_px(15, "semibold").render(app["name"], True, colors.TEXT)
        surface.blit(name, (x, rect.y + 12))

        approved = app["approved"]
        status = get_font_px(13, "medium").render(
            "ZATWIERDZONO" if approved else "ODRZUCONO", True, colors.TEXT
        )
        status_y = rect.y + 12 + (name.get_height() - status.get_height()) // 2
        surface.blit(status, (right - status.get_width(), status_y))
        mark_x = right - status.get_width() - 6 - _MARK
        mark_y = status_y + (status.get_height() - _MARK) // 2
        draw_mark(surface, pygame.Rect(mark_x, mark_y, _MARK, _MARK), approved)

        label_font = get_font_px(13)
        value_font = get_font_px(13, "medium")
        y = rect.y + 44
        for i, (label, value) in enumerate(_rows(app)):
            if self._revealed and i == _ZIP_ROW:
                band = pygame.Rect(rect.x + 6, y - 3, rect.w - 12, _ROW_H - 4)
                pygame.draw.rect(surface, colors.ACCENT_BG, band, border_radius=6)
            surface.blit(label_font.render(label, True, colors.TEXT_2), (x, y))
            rendered = value_font.render(value, True, colors.TEXT)
            surface.blit(rendered, (right - rendered.get_width(), y))
            y += _ROW_H

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Pytanie")
        question = get_font_px(18, "semibold").render(_QUESTION, True, colors.TEXT)
        surface.blit(question, (_X, y))
        for i, choice in enumerate(_CHOICES):
            mark: bool | None = None
            if self._revealed and choice == ACT1_CORRECT:
                mark = True
            elif self._revealed and choice == self._choice:
                mark = False
            draw_option(
                surface,
                self._option_rect(i),
                f"{_LETTERS[i]}. {ANSWER_LABELS[choice]}",
                selected=choice == self._choice,
                mark=mark,
            )
        y = self._option_rect(len(_CHOICES) - 1).bottom + 20
        if self._revealed:
            if self._state.act1_correct:
                verdict = "Dobrze! Kod pocztowy jest kluczowy."
            else:
                verdict = "Prawidłowa odpowiedź: B — kod pocztowy."
            text = get_font_px(15, "semibold").render(verdict, True, colors.TEXT)
            y = surface.blit(text, (_X, y)).bottom + 8
            draw_paragraph(surface, _REDLINING, (_X, y), _RIGHT - _X)

        kind = "primary" if self._revealed or self._choice is not None else "disabled"
        draw_button(
            surface, self._button_rect().topleft, self._button_label(), kind, keycap="Enter"
        )

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
