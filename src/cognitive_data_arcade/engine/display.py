"""Window mode and the fixed 1024×768 canvas.

Scenes always draw on a 1024×768 canvas. In fullscreen the window has the desktop's
size, so the canvas is scaled uniformly to fit, centred, with black bars (letterbox
or pillarbox). Mouse events are mapped from window to canvas coordinates before
scenes see them: a press in the bars is dropped, while releases and motion in the
bars are clamped to the canvas edge so a drag that leaves the canvas still ends.
"""

from __future__ import annotations

import pygame

CANVAS_SIZE: tuple[int, int] = (1024, 768)
_W, _H = CANVAS_SIZE
_BAR_COLOR = (0, 0, 0)
_MOUSE_TYPES = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)

_fullscreen: bool = False
_scaled: pygame.Surface | None = None  # reused letterbox buffer


def init(fullscreen: bool) -> None:
    global _fullscreen
    _fullscreen = fullscreen
    _apply()


def toggle() -> None:
    global _fullscreen
    _fullscreen = not _fullscreen
    _apply()


def is_fullscreen() -> bool:
    return _fullscreen


def _apply() -> None:
    surface = pygame.display.get_surface()
    if surface is None:
        return
    currently = bool(surface.get_flags() & pygame.FULLSCREEN)
    if _fullscreen == currently:
        return
    if _fullscreen:
        # (0, 0) = desktop resolution: no video-mode switch, we letterbox ourselves.
        pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        pygame.display.set_mode(CANVAS_SIZE)


def viewport(screen_size: tuple[int, int]) -> pygame.Rect:
    """Largest 4:3 rect that fits *screen_size*, centred — where the canvas is shown."""
    sw, sh = screen_size
    scale = min(sw / _W, sh / _H)
    w, h = round(_W * scale), round(_H * scale)
    return pygame.Rect((sw - w) // 2, (sh - h) // 2, w, h)


def to_canvas(pos: tuple[int, int], screen_size: tuple[int, int]) -> tuple[int, int] | None:
    """Window position → canvas position, or None when *pos* is in the bars."""
    view = viewport(screen_size)
    if not view.collidepoint(pos):
        return None
    return ((pos[0] - view.x) * _W // view.w, (pos[1] - view.y) * _H // view.h)


def clamp_to_canvas(pos: tuple[int, int], screen_size: tuple[int, int]) -> tuple[int, int]:
    """Window position → nearest canvas pixel (positions in the bars land on the edge)."""
    view = viewport(screen_size)
    x = min(max(pos[0], view.left), view.right - 1)
    y = min(max(pos[1], view.top), view.bottom - 1)
    return ((x - view.x) * _W // view.w, (y - view.y) * _H // view.h)


def map_mouse_event(
    event: pygame.event.Event, screen_size: tuple[int, int]
) -> pygame.event.Event | None:
    """Return *event* in canvas coordinates; None for a press in the bars.

    Non-mouse events, and every event when the window is canvas-sized, are returned
    unchanged (the same object).
    """
    if event.type not in _MOUSE_TYPES or tuple(screen_size) == CANVAS_SIZE:
        return event
    pos = to_canvas(event.pos, screen_size)
    if pos is None:
        if event.type == pygame.MOUSEBUTTONDOWN:
            return None
        pos = clamp_to_canvas(event.pos, screen_size)
    attrs = dict(event.dict)
    attrs["pos"] = pos
    if event.type == pygame.MOUSEMOTION and "rel" in attrs:
        scale = viewport(screen_size).w / _W
        attrs["rel"] = (round(attrs["rel"][0] / scale), round(attrs["rel"][1] / scale))
    return pygame.event.Event(event.type, attrs)


def mouse_pos() -> tuple[int, int]:
    """Current pointer position on the canvas; (-1, -1) in the bars or without a window."""
    surface = pygame.display.get_surface()
    if surface is None:
        return (-1, -1)
    mapped = to_canvas(pygame.mouse.get_pos(), surface.get_size())
    return mapped if mapped is not None else (-1, -1)


def present(canvas: pygame.Surface, screen: pygame.Surface) -> None:
    """Show *canvas* on *screen*: 1:1 when sizes match, else smooth-scaled and letterboxed."""
    if screen.get_size() == canvas.get_size():
        screen.blit(canvas, (0, 0))
        return
    global _scaled
    view = viewport(screen.get_size())
    # smoothscale into a subsurface of the screen ignores the subsurface offset, so
    # scale into a reusable buffer of the viewport size and blit that instead.
    if _scaled is None or _scaled.get_size() != view.size:
        _scaled = pygame.Surface(view.size)
    pygame.transform.smoothscale(canvas, view.size, _scaled)
    screen.fill(_BAR_COLOR)
    screen.blit(_scaled, view.topleft)
