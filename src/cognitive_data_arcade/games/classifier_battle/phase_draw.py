from __future__ import annotations

import random

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.classifier_battle.classifier import (
    classifier_accuracies,
    compute_round_score,
    player_accuracy,
)
from cognitive_data_arcade.games.classifier_battle.scenarios import (
    SCENARIOS,
    Scenario,
    generate_data,
)
from cognitive_data_arcade.games.classifier_battle.widgets import DrawCanvas
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card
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
    draw_tooltip,
)

TOTAL_ROUNDS = 5
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

_PAD = 16
_X = COLUMN.x + _PAD
_TEXT_W = COLUMN.w - 2 * _PAD
_TASK = "Narysuj jedną linię od góry do dołu, która oddzieli turkusowe punkty od bursztynowych."
_STATUS_EMPTY = "Przeciągnij myszą po wykresie."
_STATUS_SHORT = "Linia za krótka — przeciągnij przez co najmniej 60% wysokości."
_STATUS_READY = "Gotowe — zatwierdź granicę."
_RIVALS = ("Liniowy (regresja logistyczna)", "KNN (najbliżsi sąsiedzi)", "Drzewo decyzyjne")
_RIVALS_NOTE = "Ich wyniki zobaczysz po zatwierdzeniu."
_RIVAL_PX = 15
_SECTION_GAP = 24
_FOOTER = (((), "przeciągnij myszą — narysuj granicę"), ("PPM", "podpowiedź"))


def start_session(session_seed: int | None = None) -> PhaseDrawScene:
    """Round 1 of a new session; a random seed when *session_seed* is None."""
    seed = session_seed if session_seed is not None else random.randint(0, 10**6)
    return PhaseDrawScene(SCENARIOS[0], 0, seed, 0, [])


def round_title(round_idx: int, scenario: Scenario) -> str:
    return f"Runda {round_idx + 1} / {TOTAL_ROUNDS} · {scenario.name_pl}"


class PhaseDrawScene(Scene):
    def __init__(
        self,
        scenario: Scenario,
        round_idx: int,
        session_seed: int,
        session_score: int,
        round_results: list[dict],
    ) -> None:
        self._scenario = scenario
        self._round_idx = round_idx
        self._session_seed = session_seed
        self._session_score = session_score
        self._round_results = round_results

        seed = session_seed * 10 + round_idx
        self._X, self._y = generate_data(scenario, seed)
        self._clf_accs = classifier_accuracies(self._X, self._y, seed=seed)

        self._canvas = DrawCanvas(CARD)
        self._canvas.load_data(self._X, self._y)

        self._popup_visible = False
        self._popup_pos: tuple[int, int] = (0, 0)

        self._done = False
        self._next: Scene | None = None

    def _buttons(self) -> list[pygame.Rect]:
        return button_row(
            [("Wyczyść", None), ("Zatwierdź", "Enter")],
            COLUMN.right - _PAD,
            COLUMN.bottom - _PAD - 44,
        )

    def clear_rect(self) -> pygame.Rect:
        return self._buttons()[0]

    def confirm_rect(self) -> pygame.Rect:
        return self._buttons()[1]

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in ENTER_KEYS:
            self._popup_visible = False
            if self._canvas.is_valid():
                self._confirm()
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self._popup_visible:
                    self._popup_visible = False  # the click only closes the hint
                    return
                if self.clear_rect().collidepoint(event.pos):
                    self._canvas.clear()
                    return
                if self.confirm_rect().collidepoint(event.pos):
                    if self._canvas.is_valid():
                        self._confirm()
                    return
                self._canvas.handle_event(event)
            elif event.button == 3:
                if self._canvas.rect.collidepoint(event.pos):
                    self._popup_visible = not self._popup_visible
                    self._popup_pos = event.pos
            return
        self._canvas.handle_event(event)

    def _confirm(self) -> None:
        poly_norm = self._canvas.polyline_normalised
        acc = player_accuracy(poly_norm, self._X, self._y)
        score = compute_round_score(acc, self._clf_accs)

        result = {
            "round_idx": self._round_idx,
            "scenario_name": self._scenario.name_pl,
            "player_acc": acc,
            "clf_accs": self._clf_accs,
            "score": score,
        }
        new_results = self._round_results + [result]

        from cognitive_data_arcade.games.classifier_battle.phase_round_result import (
            PhaseRoundResultScene,
            RoundDisplay,
        )

        display = RoundDisplay(
            scenario=self._scenario,
            player_acc=acc,
            clf_accs=self._clf_accs,
            score=score,
            polyline_norm=poly_norm,
            X=self._X,
            y=self._y,
        )
        self._next = PhaseRoundResultScene(
            display=display,
            round_idx=self._round_idx,
            session_seed=self._session_seed,
            session_score=self._session_score + score,
            round_results=new_results,
        )
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def _status(self) -> str:
        if len(self._canvas.polyline) < 2:
            return _STATUS_EMPTY
        return _STATUS_READY if self._canvas.is_valid() else _STATUS_SHORT

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            round_title(self._round_idx, self._scenario),
            self._round_idx,
            TOTAL_ROUNDS,
            self._session_score,
        )
        self._canvas.draw(surface)
        self._draw_column(surface)
        draw_key_hints(surface, (CARD.centerx, FOOTER_Y), _FOOTER)
        if self._popup_visible:
            draw_tooltip(surface, self._popup_pos, [self._scenario.name_pl, self._scenario.hint_pl])

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Zadanie")
        y = draw_paragraph(surface, _TASK, (_X, y), _TEXT_W, px=15, color=colors.TEXT)
        y = draw_paragraph(surface, self._status(), (_X, y + 8), _TEXT_W)

        y += _SECTION_GAP
        draw_eyebrow(surface, (_X, y), "Przeciwnicy")
        y += EYEBROW_GAP
        font = get_font_px(_RIVAL_PX)
        for name in _RIVALS:
            surface.blit(font.render(name, True, colors.TEXT), (_X, y))
            y += font.get_linesize() + 4
        draw_paragraph(surface, _RIVALS_NOTE, (_X, y + 4), _TEXT_W, px=13, color=colors.TEXT_3)

        clear, confirm = self._buttons()
        draw_button(surface, clear.topleft, "Wyczyść", "secondary")
        if self._canvas.is_valid():
            draw_button(surface, confirm.topleft, "Zatwierdź", "primary", keycap="Enter")
        else:
            draw_button(surface, confirm.topleft, "Zatwierdź", "disabled", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
