from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.feature_hunter.config import EASY, HARD, MEDIUM
from cognitive_data_arcade.games.feature_hunter.widgets import difficulty_color

_W, _H = 1024, 768
_TITLE_PX = 24
_SUBTITLE_PX = 16
_NAME_PX = 20
_DESC_PX = 14
_ACCENT_BAR_W = 4
_CARD_RADIUS = 8

_DIFFICULTIES = [
    (EASY, difficulty_color(EASY), "4 cechy · bez limitu czasu · podpowiedź z wartością r"),
    (MEDIUM, difficulty_color(MEDIUM), "6 cech · 45 sekund · podpowiedź: sam wykres"),
    (HARD, difficulty_color(HARD), "8 cech · 20 sekund · bez podpowiedzi"),
]


class PhaseAScene(Scene):
    def __init__(self) -> None:
        self._done = False
        self._next: Scene | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, (diff, _col, _desc) in enumerate(_DIFFICULTIES):
                btn_rect = self._btn_rect(i)
                if btn_rect.collidepoint(event.pos):
                    from cognitive_data_arcade.games.feature_hunter.phase_b import PhaseBScene

                    self._next = PhaseBScene(diff)
                    self._done = True
                    return

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        title = get_font_px(_TITLE_PX, "semibold").render("Feature Hunter", True, colors.TEXT)
        surface.blit(title, (_W // 2 - title.get_width() // 2, 80))
        sub = get_font_px(_SUBTITLE_PX).render("Wybierz poziom trudności", True, colors.TEXT_2)
        surface.blit(sub, (_W // 2 - sub.get_width() // 2, 124))

        for i, (diff, col, desc) in enumerate(_DIFFICULTIES):
            rect = self._btn_rect(i)
            pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_CARD_RADIUS)
            pygame.draw.rect(
                surface,
                col,
                (rect.x, rect.y, _ACCENT_BAR_W, rect.h),
                border_top_left_radius=_CARD_RADIUS,
                border_bottom_left_radius=_CARD_RADIUS,
            )
            pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_CARD_RADIUS)
            name_lbl = get_font_px(_NAME_PX, "semibold").render(diff.name_pl, True, col)
            surface.blit(name_lbl, (rect.x + 24, rect.y + 14))
            desc_lbl = get_font_px(_DESC_PX).render(desc, True, colors.TEXT_2)
            surface.blit(desc_lbl, (rect.x + 24, rect.y + 46))

    def _btn_rect(self, i: int) -> pygame.Rect:
        return pygame.Rect(_W // 2 - 280, 200 + i * 130, 560, 80)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
