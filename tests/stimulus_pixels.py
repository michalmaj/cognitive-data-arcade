"""Helpers for the stimulus characterisation tests (rule P7 of the batch-3 restyle).

The restyle changes the background colour, and anti-aliased stimulus edges blend with
the background, so a game is drawn onto `BlackFill` and its stimulus region compared
with a reference rendered independently on black.
"""

from __future__ import annotations

import pygame


class BlackFill(pygame.Surface):
    """A canvas whose full-screen fill is always black."""

    def fill(self, color, rect=None, special_flags=0):  # type: ignore[no-untyped-def, override]
        return super().fill((0, 0, 0) if rect is None else color, rect, special_flags)


def black_canvas(size: tuple[int, int] = (1024, 768)) -> pygame.Surface:
    """A plain black surface to draw the reference stimulus on."""
    surface = pygame.Surface(size)
    surface.fill((0, 0, 0))
    return surface


def region_bytes(surface: pygame.Surface, rect: pygame.Rect) -> bytes:
    """The RGB bytes of *rect* on *surface*, for an exact comparison."""
    return pygame.image.tobytes(surface.subsurface(rect), "RGB")
