from __future__ import annotations

from typing import Any

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.widgets import KeyItem, draw_eyebrow, draw_key_hints, wrap_text

_COLOR_MAP: dict[str, colors.RGB] = {
    "indigo": colors.ACCENT_LIGHT,
    "orange": colors.PUZZLE,
    "green": colors.DONE,
}

_TOPBAR_H = 52
_MARGIN_X = 40
_CARDS_TOP = _TOPBAR_H + 28
_CARD_GAP = 16
_CARD_PAD = 18
_CARD_RADIUS = 12
_BAR_H = 3
_EYEBROW_H = 16  # draw_eyebrow's 12 px line plus its gap to the body
_QUESTION_GAP = 24
_FOOTER_FROM_BOTTOM = 32


class ReflectionScene(Scene):
    def __init__(
        self,
        reflection: dict[str, Any],
        strings: Strings,
        back_scene: Scene,
    ) -> None:
        self._reflection = reflection
        self._strings = strings
        self._back = back_scene
        self._done = False
        pygame.font.init()

    def handle_event(self, event: pygame.event.Event) -> None:
        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            or event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
        ):
            self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._back if self._done else None

    def _footer_items(self) -> list[KeyItem]:
        pl = self._strings.language == "pl"
        return [("Esc", "wróć" if pl else "back"), ((), "lub kliknij" if pl else "or click")]

    def draw(self, surface: pygame.Surface) -> None:
        lang = self._strings.language
        data = self._reflection.get(lang) or self._reflection.get("en", {})
        surface.fill(colors.CANVAS)
        w, h = surface.get_size()

        pygame.draw.rect(surface, colors.SURFACE, (0, 0, w, _TOPBAR_H))
        pygame.draw.line(surface, colors.LINE, (0, _TOPBAR_H), (w, _TOPBAR_H))
        title = get_font_px(20, "semibold").render(
            data.get("title", "Reflection"), True, colors.TEXT
        )
        surface.blit(title, (_MARGIN_X, (_TOPBAR_H - title.get_height()) // 2))

        question_top = self._draw_cards(surface, data.get("cards", []), w) + _QUESTION_GAP
        self._draw_question(surface, data.get("question", ""), question_top, w)
        draw_key_hints(surface, (w // 2, h - _FOOTER_FROM_BOTTOM), self._footer_items())

    def _draw_cards(self, surface: pygame.Surface, cards: list[dict[str, str]], w: int) -> int:
        """Draw the cards in one row; return the y below them."""
        if not cards:
            return _CARDS_TOP - _QUESTION_GAP
        n = len(cards)
        card_w = (w - 2 * _MARGIN_X - _CARD_GAP * (n - 1)) // n
        body_font = get_font_px(15)
        line_h = body_font.get_linesize() + 2
        bodies = [wrap_text(c.get("text", ""), body_font, card_w - 2 * _CARD_PAD) for c in cards]
        card_h = 2 * _CARD_PAD + _BAR_H + _EYEBROW_H + 8 + max(len(b) for b in bodies) * line_h

        x = _MARGIN_X
        for card, body in zip(cards, bodies, strict=True):
            color = _COLOR_MAP.get(card.get("color", "indigo"), colors.ACCENT_LIGHT)
            rect = pygame.Rect(x, _CARDS_TOP, card_w, card_h)
            pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_CARD_RADIUS)
            bar = pygame.Rect(x, _CARDS_TOP, card_w, _BAR_H)
            pygame.draw.rect(
                surface,
                color,
                bar,
                border_top_left_radius=_CARD_RADIUS,
                border_top_right_radius=_CARD_RADIUS,
            )
            y = _CARDS_TOP + _BAR_H + _CARD_PAD
            draw_eyebrow(surface, (x + _CARD_PAD, y), card.get("label", ""), color)
            y += _EYEBROW_H + 8
            for line in body:
                surface.blit(body_font.render(line, True, colors.TEXT_2), (x + _CARD_PAD, y))
                y += line_h
            x += card_w + _CARD_GAP
        return _CARDS_TOP + card_h

    def _draw_question(self, surface: pygame.Surface, text: str, top: int, w: int) -> None:
        pl = self._strings.language == "pl"
        font = get_font_px(16)
        line_h = font.get_linesize() + 2
        text_x = _MARGIN_X + _BAR_H + _CARD_PAD
        lines = wrap_text(text, font, w - _MARGIN_X - text_x - _CARD_PAD)
        rect = pygame.Rect(
            _MARGIN_X, top, w - 2 * _MARGIN_X, 2 * _CARD_PAD + _EYEBROW_H + 6 + len(lines) * line_h
        )
        pygame.draw.rect(surface, colors.ACCENT_BG, rect)
        pygame.draw.rect(surface, colors.ACCENT, (rect.x, rect.y, _BAR_H, rect.h))
        y = top + _CARD_PAD
        draw_eyebrow(
            surface, (text_x, y), "Zastanów się" if pl else "Think about it", colors.ACCENT_LIGHT
        )
        y += _EYEBROW_H + 6
        for line in lines:
            surface.blit(font.render(line, True, colors.TEXT), (text_x, y))
            y += line_h
