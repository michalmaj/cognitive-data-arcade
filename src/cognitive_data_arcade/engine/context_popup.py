from __future__ import annotations

from dataclasses import dataclass

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px

_W = 300
_PAD = 12
_RADIUS = 8
_MARGIN = 4
_TITLE_PX = 15
_BODY_PX = 13
_TITLE_GAP = 6


@dataclass(frozen=True)
class ContextInfo:
    title: str
    body: str
    impact: str


class ContextPopup:
    def __init__(self) -> None:
        self._entries: list[tuple[pygame.Rect, ContextInfo]] = []
        self._active: ContextInfo | None = None
        self._pos: tuple[int, int] = (0, 0)

    def register(self, rect: pygame.Rect, info: ContextInfo) -> None:
        self._entries.append((rect, info))

    def clear(self) -> None:
        self._entries.clear()
        self._active = None

    def is_visible(self) -> bool:
        return self._active is not None

    def current_title(self) -> str:
        return self._active.title if self._active else ""

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self._active:
            self._active = None
            return True
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3:
                for rect, info in self._entries:
                    if rect.collidepoint(event.pos):
                        self._active = info
                        self._pos = event.pos
                        return True
                self._active = None
                return False
            elif event.button == 1:
                if self._active:
                    self._active = None
                    return True
        return False

    def draw(self, surface: pygame.Surface) -> pygame.Rect | None:
        """Draw the open explanation near where it was opened; returns its rect.

        A SURFACE panel with a LINE border: the title in TEXT SemiBold, the body in
        TEXT_2 and the "impact" line in ACCENT_LIGHT, kept inside *surface*.
        """
        if not self._active:
            return None
        info = self._active
        title_font = get_font_px(_TITLE_PX, "semibold")
        body_font = get_font_px(_BODY_PX)
        inner_w = _W - 2 * _PAD
        title_lines = _wrap(info.title, title_font, inner_w)
        rows = [(line, colors.TEXT_2) for line in _wrap(info.body, body_font, inner_w)]
        rows += [(line, colors.ACCENT_LIGHT) for line in _wrap(info.impact, body_font, inner_w)]
        step = body_font.get_linesize()
        h = 2 * _PAD + len(title_lines) * title_font.get_linesize() + _TITLE_GAP + len(rows) * step
        rect = pygame.Rect(self._pos, (_W, h))
        rect.clamp_ip(surface.get_rect().inflate(-2 * _MARGIN, -2 * _MARGIN))
        pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_RADIUS)
        pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_RADIUS)
        y = rect.top + _PAD
        for line in title_lines:
            surface.blit(title_font.render(line, True, colors.TEXT), (rect.left + _PAD, y))
            y += title_font.get_linesize()
        y += _TITLE_GAP
        for line, color in rows:
            surface.blit(body_font.render(line, True, color), (rect.left + _PAD, y))
            y += step
        return rect


def _wrap(text: str, font: pygame.font.Font, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        test = (current + " " + word).strip()
        if font.size(test)[0] <= max_w:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]
