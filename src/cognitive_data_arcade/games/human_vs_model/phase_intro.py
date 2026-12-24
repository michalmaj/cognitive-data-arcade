from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.widgets import button_size, draw_button, wrap_text

_W, _H = 1024, 768
_HEADER_H = 56
_HEADER_PX = 20
_TITLE_PX = 24
_LINE_PX = 16
_LINE_W = 760
_LINE_STEP = 24
_ITEM_GAP = 14
_BLANK_GAP = 16
_DOTS_Y = 540
_BUTTON_KEY = "Spacja"

_SLIDES = [
    (
        "Co potrafi model językowy?",
        [
            "Model to maszyna do przewidywania następnego słowa.",
            "Uczy się ze statystyk — nie rozumie znaczenia.",
            "",
            "Wzorzec bez sensu: 'nie był zły' = zły, 'wszyscy uwielbiają' = pozytywny.",
        ],
    ),
    (
        "Kiedy AI zawodzi",
        [
            "Negacja: 'nie był zły film' — AI widzi 'zły', ignoruje 'nie'.",
            "Sarkazm: 'no jasne, super robota…' — AI widzi 'super'.",
            "",
            "Idiomy i kontekst kulturowy także zbijają model z tropu.",
        ],
    ),
    (
        "Twoja misja",
        [
            "3 rodzaje zadań: klasyfikacja, detekcja, uzupełnianie.",
            "Pobij AI na trudnych przypadkach.",
            "",
            "Obserwuj, gdzie model się myli — to właśnie uczy najbardziej.",
            "Naciśnij Spację lub kliknij, żeby zacząć!",
        ],
    ),
]


class PhaseIntroScene(Scene):
    def __init__(self) -> None:
        self._slide = 0
        self._done = False
        self._next: Scene | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        if (
            event.type == pygame.KEYDOWN
            and event.key in (pygame.K_SPACE, pygame.K_RETURN)
            or event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
        ):
            self._advance()

    def _advance(self) -> None:
        if self._slide < len(_SLIDES) - 1:
            self._slide += 1
        else:
            from cognitive_data_arcade.games.human_vs_model.challenge_data import (
                CLASSIFY_CHALLENGES,
            )
            from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

            self._next = PhaseClassifyScene(
                challenges=CLASSIFY_CHALLENGES,
                round_idx=0,
                session_score=0,
                beat_ai_count=0,
            )
            self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _W, _HEADER_H))
        pygame.draw.line(surface, colors.LINE, (0, _HEADER_H - 1), (_W, _HEADER_H - 1))
        title = get_font_px(_HEADER_PX, "semibold").render("Human vs Model", True, colors.TEXT)
        surface.blit(
            title, (_W // 2 - title.get_width() // 2, (_HEADER_H - title.get_height()) // 2)
        )

        slide_title, lines = _SLIDES[self._slide]
        st = get_font_px(_TITLE_PX, "semibold").render(slide_title, True, colors.TEXT)
        surface.blit(st, (_W // 2 - st.get_width() // 2, 100))

        font = get_font_px(_LINE_PX)
        y = 160
        for line in lines:
            if not line:
                y += _BLANK_GAP
                continue
            for part in wrap_text(line, font, _LINE_W):
                surf = font.render(part, True, colors.TEXT_2)
                surface.blit(surf, (_W // 2 - surf.get_width() // 2, y))
                y += _LINE_STEP
            y += _ITEM_GAP

        for i in range(len(_SLIDES)):
            col = colors.ACCENT if i == self._slide else colors.SURFACE_2
            pygame.draw.circle(
                surface, col, (_W // 2 - (len(_SLIDES) - 1) * 14 + i * 28, _DOTS_Y), 6
            )

        label = "Dalej" if self._slide < len(_SLIDES) - 1 else "Zacznij grę"
        btn_w, _ = button_size(label, _BUTTON_KEY)
        draw_button(surface, (_W // 2 - btn_w // 2, _H - 90), label, "primary", _BUTTON_KEY)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
