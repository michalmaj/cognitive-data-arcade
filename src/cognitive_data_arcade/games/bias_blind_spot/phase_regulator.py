"""Act 3, Regulator: pick a fairness criterion, confirm it, see what it costs."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.bias_blind_spot.game_state import CONSEQUENCE_TABLE, GameState
from cognitive_data_arcade.games.bias_blind_spot.labels import (
    CRITERION_LABELS,
    TOTAL_ACTS,
    bar_title,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    draw_button,
    draw_callout,
    draw_eyebrow,
    draw_mark,
)

ACT = 3
METRICS = ("parity", "opportunity", "calibration")
_KEYS = {pygame.K_1: "parity", pygame.K_2: "opportunity", pygame.K_3: "calibration"}
_ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)

# The stakeholders' quotes are the game's teaching text; lesson 30 task 2 uses the criteria.
_PANELS = (
    (
        "parity",
        "Rzecznik równości",
        "Wskaźnik zatwierdzenia gr. A: 71%, gr. B: 38%. To dyskryminacja. "
        "Wymagam parytetu demograficznego.",
    ),
    (
        "opportunity",
        "Bank",
        "Model ma 82% trafności. Obniżenie progu dla gr. B zniszczy portfel kredytowy.",
    ),
    (
        "calibration",
        "Prawnik / EU AI Act",
        "Kalibracja jest wymogiem prawnym. Parytet i równe szanse nie mogą być egzekwowane naraz.",
    ),
)
_AHA = (
    "To nie bug — to twierdzenie matematyczne (Chouldechova 2017). Nie istnieje algorytm "
    "spełniający wszystkie 3 kryteria naraz. Ta decyzja jest polityczna, nie techniczna."
)
_INSTRUCTION = (
    "Każda strona chce innej definicji sprawiedliwości. Wybierz kryterium, które model ma spełniać."
)

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TOP = CARD.y + _PAD + EYEBROW_GAP
_GAP = 12
_PANEL_H = (CARD.bottom - _PAD - _TOP - 2 * _GAP) // 3
_INNER = 20
_MARK = 16
_ROW_H = 36
_CALLOUT_H = 96
_SECTION_GAP = 20


class PhaseRegulatorScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._choice: str | None = None
        self._show_table = False
        self._done = False
        self._next: Scene | None = None

    # --- geometry -------------------------------------------------------------

    def _panel_rect(self, idx: int) -> pygame.Rect:
        return pygame.Rect(
            CARD.x + _PAD, _TOP + idx * (_PANEL_H + _GAP), CARD.w - 2 * _PAD, _PANEL_H
        )

    def _button_label(self) -> str:
        return "Podsumowanie" if self._show_table else "Zatwierdź"

    def _button_rect(self) -> pygame.Rect:
        y = COLUMN.bottom - _PAD - BUTTON_H
        return button_row([(self._button_label(), "Enter")], _RIGHT, y)[0]

    # --- flow -----------------------------------------------------------------

    def _submit(self) -> None:
        """Confirm the chosen criterion and show its consequences on the same screen."""
        if self._choice is None or self._show_table:
            return
        self._state.regulator_choice = self._choice
        self._show_table = True

    def _advance(self) -> None:
        if not self._show_table or self._done:
            return
        from cognitive_data_arcade.games.bias_blind_spot.phase_result import PhaseResultScene

        self._next = PhaseResultScene(self._state)
        self._done = True

    def _press(self) -> None:
        if self._show_table:
            self._advance()
        else:
            self._submit()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN:
            if event.key in _ENTER:
                self._press()
            elif event.key == pygame.K_SPACE and self._show_table:
                self._advance()
            elif event.key in _KEYS and not self._show_table:
                self._choice = _KEYS[event.key]
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._button_rect().collidepoint(event.pos):
                self._press()
                return
            if self._show_table:
                return
            for i, (key, _, _) in enumerate(_PANELS):
                if self._panel_rect(i).collidepoint(event.pos):
                    self._choice = key

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    # --- draw -----------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        suffix = " — wynik" if self._show_table else ""
        draw_round_bar(
            surface, bar_title(ACT, suffix), ACT - 1, TOTAL_ACTS, self._state.score_engineer
        )
        if self._show_table:
            self._draw_consequences(surface)
        else:
            self._draw_panels(surface)
        self._draw_column(surface)

    def _draw_panels(self, surface: pygame.Surface) -> None:
        draw_card(surface, CARD, "Interesariusze · wybierz kryterium")
        title_font = get_font_px(16, "semibold")
        crit_font = get_font_px(14, "medium")
        for i, (key, title, quote) in enumerate(_PANELS):
            rect = self._panel_rect(i)
            selected = key == self._choice
            fill = colors.ACCENT_BG if selected else colors.SURFACE_2
            border = colors.ACCENT_LIGHT if selected else colors.LINE
            pygame.draw.rect(surface, fill, rect, border_radius=10)
            pygame.draw.rect(surface, border, rect, 2 if selected else 1, border_radius=10)
            x, width = rect.x + _INNER, rect.w - 2 * _INNER
            head = title_font.render(f"{i + 1} · {title}", True, colors.TEXT)
            y = surface.blit(head, (x, rect.y + 16)).bottom + 6
            crit = crit_font.render(f"Kryterium: {CRITERION_LABELS[key]}", True, colors.TEXT_2)
            y = surface.blit(crit, (x, y)).bottom + 10
            draw_paragraph(surface, f"„{quote}”", (x, y), width, color=colors.TEXT_2)

    def _draw_consequences(self, surface: pygame.Surface) -> None:
        assert self._choice is not None
        y = draw_card(surface, CARD, "Konsekwencje wyboru")
        x, right = CARD.x + _PAD, CARD.right - _PAD
        head = get_font_px(16, "semibold").render(
            f"Wybrane kryterium: {CRITERION_LABELS[self._choice]}", True, colors.TEXT
        )
        y = surface.blit(head, (x, y)).bottom + 16
        row = CONSEQUENCE_TABLE[self._choice]
        font = get_font_px(15)
        state_font = get_font_px(15, "medium")
        for metric in METRICS:
            ok = bool(row[metric])
            pygame.draw.line(surface, colors.LINE, (x, y), (right, y))
            cy = y + _ROW_H // 2
            draw_mark(surface, pygame.Rect(x, cy - _MARK // 2, _MARK, _MARK), ok)
            name = font.render(CRITERION_LABELS[metric], True, colors.TEXT)
            surface.blit(name, (x + _MARK + 12, cy - name.get_height() // 2))
            state = state_font.render("spełnione" if ok else "naruszone", True, colors.TEXT)
            surface.blit(state, (right - state.get_width(), cy - state.get_height() // 2))
            y += _ROW_H
        pygame.draw.line(surface, colors.LINE, (x, y), (right, y))
        accuracy = get_font_px(15, "medium").render(
            f"Dokładność modelu: {row['accuracy'] * 100:.0f}%", True, colors.TEXT
        )
        y = surface.blit(accuracy, (x, y + 14)).bottom + _SECTION_GAP
        draw_callout(surface, pygame.Rect(x, y, right - x, _CALLOUT_H), _AHA)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Rola")
        role = get_font_px(20, "semibold").render("Regulator", True, colors.TEXT)
        y = surface.blit(role, (_X, y)).bottom + 6
        y = draw_paragraph(surface, _INSTRUCTION, (_X, y), _RIGHT - _X) + _SECTION_GAP
        label = CRITERION_LABELS[self._choice] if self._choice else "—"
        eyebrow = "Twój wybór" if self._show_table else "Wybrane kryterium"
        draw_eyebrow(surface, (_X, y), eyebrow)
        chosen = get_font_px(16, "semibold").render(label, True, colors.TEXT)
        y = surface.blit(chosen, (_X, y + EYEBROW_GAP)).bottom + _SECTION_GAP
        if not self._show_table:
            draw_paragraph(
                surface, "Klawisze 1 / 2 / 3 albo kliknięcie w kartę.", (_X, y), _RIGHT - _X, px=13
            )
        kind = "primary" if self._show_table or self._choice is not None else "disabled"
        draw_button(
            surface, self._button_rect().topleft, self._button_label(), kind, keycap="Enter"
        )

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
