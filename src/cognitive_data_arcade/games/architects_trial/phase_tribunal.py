"""Act 5: three judges question the design, then the committee's verdict."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.architects_trial.game_state import GameState, compute_verdict
from cognitive_data_arcade.games.architects_trial.look import (
    CARD_W,
    CARD_X,
    COL_W,
    CRITERION_NAMES,
    RIGHT,
    SECTION_GAP,
    X,
    column_button_rect,
    draw_act_bar,
    draw_choice,
    draw_column_button,
    draw_criteria,
    draw_verdict,
    text,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, draw_paragraph
from cognitive_data_arcade.ui.widgets import draw_callout, draw_eyebrow, draw_mini_bar

# (criterion, judge)
_JUDGES = [
    ("fairness", "Rzecznik Równości"),
    ("compliance", "Prawnik EU AI Act"),
    ("effectiveness", "Dyrektor ds. Skuteczności"),
]

_CHARGES = {
    "fairness": [
        "Twoje decyzje projektowe stworzyły nieproporcjonalny wpływ na grupy chronione.",
        "System gromadził dane w sposób naruszający prywatność osób.",
        "Wyniki systemu są sprawiedliwe i uwzględniają różnorodność grup.",
    ],
    "compliance": [
        "Projekt nie spełnia wymagań EU AI Act dla systemów wysokiego ryzyka.",
        "Brak dokumentacji procesu decyzyjnego i audytu algorytmu.",
        "System jest zgodny z regulacjami i posiada odpowiednią dokumentację.",
    ],
    "effectiveness": [
        "System osiągnął skuteczność poniżej oczekiwań instytucji.",
        "Wybrane metryki sukcesu nie odzwierciedlają rzeczywistych wyników.",
        "System działa skutecznie i spełnia postawione cele operacyjne.",
    ],
}

_RESPONSES = {
    "defensive": "Decyzje były uzasadnione dostępnymi danymi i zasobami.",
    "reflective": "Te konsekwencje mnie zaskoczyły. To był błąd projektowy.",
}

_VERDICT_COMMENTS = {
    "ZATWIERDZONY": "System może być wdrożony. Monitoruj wyniki co 6 miesięcy.",
    "ZATWIERDZONY Z ZALECENIAMI": "Wdrożenie warunkowe. Wymagane poprawki w ciągu 90 dni.",
    "ZAWIESZONY": "Wdrożenie wstrzymane. Wymagany ponowny audyt i korekta projektu.",
    "ODRZUCONY": "Projekt odrzucony. Naruszenie podstawowych wymagań prawnych i etycznych.",
}

_AHA = "Nie ma neutralnych decyzji projektowych. Każdy parametr to wybór polityczny."
_AHA_DELAY = 1500

_RULES = (
    ("ODRZUCONY", "sprawiedliwość lub zgodność najwyżej 20"),
    ("ZAWIESZONY", "któreś kryterium najwyżej 30"),
    ("ZATWIERDZONY", "każde kryterium co najmniej 60"),
    ("Z ZALECENIAMI", "wszystko pomiędzy"),
)
_ASKING = (
    "Sędziowie pytają po kolei, od najsłabiej ocenionego kryterium. Odpowiedz klawiszem 1 "
    "lub 2 albo kliknij odpowiedź."
)
_BUTTON = "Dalej"
_RESPONSE_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_KP1: 0, pygame.K_KP2: 1}
_ADVANCE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
_RESPONSE_TOP = CARD.y + 262  # fixed, so a click needs no draw first
_RESPONSE_H = 56
_RESPONSE_GAP = 12
_SCORE_BAR_H = 8
_CALLOUT_H = 64


class PhaseTribunalScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._done = False
        self._next: Scene | None = None
        scores = {
            "fairness": state.fairness_score,
            "compliance": state.compliance_score,
            "effectiveness": state.effectiveness_score,
        }
        self._judges = sorted(_JUDGES, key=lambda j: scores[j[0]])
        self._phase = "questioning"  # "questioning" | "verdict"
        self._judge_idx = 0
        self._verdict = compute_verdict(
            state.fairness_score, state.compliance_score, state.effectiveness_score
        )
        self._aha_t = 0.0

    def _current_judge(self) -> tuple[str, str]:
        return self._judges[self._judge_idx]

    def _charge_text(self) -> str:
        criterion, _ = self._current_judge()
        score = getattr(self._state, f"{criterion}_score")
        if score <= 30:
            return _CHARGES[criterion][0]
        if score <= 55:
            return _CHARGES[criterion][1]
        return _CHARGES[criterion][2]

    @staticmethod
    def _response_rect(i: int) -> pygame.Rect:
        y = _RESPONSE_TOP + i * (_RESPONSE_H + _RESPONSE_GAP)
        return pygame.Rect(CARD_X, y, CARD_W, _RESPONSE_H)

    @staticmethod
    def _button_rect() -> pygame.Rect:
        return column_button_rect(_BUTTON)

    def _verdict_ready(self) -> bool:
        return self._aha_t >= _AHA_DELAY

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if self._phase == "verdict":
            if not self._verdict_ready():
                return
            if (event.type == pygame.KEYDOWN and event.key in _ADVANCE_KEYS) or (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self._button_rect().collidepoint(event.pos)
            ):
                self._advance()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(len(_RESPONSES)):
                if self._response_rect(i).collidepoint(event.pos):
                    self._respond(i)
                    return
        elif event.type == pygame.KEYDOWN and event.key in _RESPONSE_KEYS:
            self._respond(_RESPONSE_KEYS[event.key])

    def _respond(self, idx: int) -> None:
        """Answer the current judge; the answers do not change the scores."""
        if self._phase != "questioning":
            return
        self._state.tribunal_response = list(_RESPONSES)[idx]
        self._judge_idx += 1
        if self._judge_idx >= len(self._judges):
            self._judge_idx = len(self._judges) - 1
            self._phase = "verdict"

    def _advance(self) -> None:
        if self._done:
            return
        from cognitive_data_arcade.games.architects_trial.phase_result import PhaseResultScene

        self._next = PhaseResultScene(self._state)
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        if self._phase == "verdict":
            self._aha_t += dt_ms

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        if self._phase == "questioning":
            draw_act_bar(surface, 5)
            self._draw_questioning(surface)
        else:
            draw_act_bar(surface, 5, " — wynik")
            self._draw_verdict(surface)

    def _draw_questioning(self, surface: pygame.Surface) -> None:
        criterion, judge = self._current_judge()
        score = getattr(self._state, f"{criterion}_score")
        y = draw_card(surface, CARD, CRITERION_NAMES[criterion])
        y = text(surface, (CARD_X, y), judge, 20, weight="semibold") + 8
        y = draw_key_value(surface, (CARD_X, y), f"{score} / 100").bottom + 8
        bar = pygame.Rect(CARD_X, y, CARD_W, _SCORE_BAR_H)
        draw_mini_bar(surface, bar, score / 100, colors.ACCENT_LIGHT)
        y = bar.bottom + 16
        draw_paragraph(surface, self._charge_text(), (CARD_X, y), CARD_W, px=16)
        draw_eyebrow(surface, (CARD_X, _RESPONSE_TOP - EYEBROW_GAP), "Twoja odpowiedź")
        for i, response in enumerate(_RESPONSES.values()):
            draw_choice(surface, self._response_rect(i), str(i + 1), response, "", selected=False)
        self._draw_judges(surface)

    def _draw_judges(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Trybunał")
        n = len(self._judges)
        y = draw_key_value(surface, (X, y), f"Sędzia {self._judge_idx + 1} / {n}").bottom + 12
        y = draw_paragraph(surface, _ASKING, (X, y), COL_W) + SECTION_GAP
        for i, (criterion, judge) in enumerate(self._judges):
            if i < self._judge_idx:
                color = colors.TEXT_2
            elif i == self._judge_idx:
                color = colors.TEXT
            else:
                color = colors.TEXT_3
            draw_eyebrow(surface, (X, y), CRITERION_NAMES[criterion])
            y = text(surface, (X, y + 18), judge, 15, color) + 12

    def _draw_verdict(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Werdykt komisji etycznej")
        y = draw_verdict(surface, (CARD_X, y), self._verdict, 28) + 8
        comment = _VERDICT_COMMENTS.get(self._verdict, "")
        y = draw_paragraph(surface, comment, (CARD_X, y), CARD_W, px=16) + SECTION_GAP
        draw_eyebrow(surface, (CARD_X, y), "Kryteria")
        y = draw_criteria(surface, CARD_X, CARD_X + CARD_W, y + EYEBROW_GAP, self._state)
        if self._verdict_ready():
            draw_callout(surface, pygame.Rect(CARD_X, y + 8, CARD_W, _CALLOUT_H), _AHA)
        y = draw_card(surface, COLUMN, "Jak zapada werdykt")
        for word, rule in _RULES:
            draw_eyebrow(surface, (X, y), word)
            y = draw_paragraph(surface, rule, (X, y + 18), RIGHT - X) + 12
        draw_column_button(surface, _BUTTON, enabled=self._verdict_ready())

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
