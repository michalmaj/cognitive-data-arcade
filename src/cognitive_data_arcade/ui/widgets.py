"""Shared drawing widgets for redesigned screens (menu, description screens and games).

Every ``draw_*`` function draws onto a surface and, where useful, returns the rect it
covered so callers can use it for hit-testing. Fonts are picked inside each function,
so callers never pass one.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Literal

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px

RGB = tuple[int, int, int]
ButtonKind = Literal["primary", "secondary", "disabled"]

KEYCAP_H = 20
CHIP_H = 28
BUTTON_H = 44

_KEYCAP_PX = 12
_KEYCAP_PAD = 6
_KEYCAP_MIN_W = 20
_KEYCAP_RADIUS = 5
_BUTTON_PX = 16
_BUTTON_PAD = 22
_BUTTON_GAP = 10
_BUTTON_RADIUS = 9
_EYEBROW_PX = 12

# Segmented tabs: the lesson reader's metrics.
SEGMENT_PX = 14
_SEG_PAD = 3
_SEG_PAD_Y, _SEG_PAD_X = 6, 14
_SEG_GAP = 2
_SEG_RADIUS = 9
_SEG_INNER_RADIUS = 7

_HINT_PX = 13
_HINT_KEY_GAP = 4
_HINT_CAPTION_GAP = 6

_CALLOUT_PX = 14
_CALLOUT_BAR_W = 3
_CALLOUT_PAD_X = 12
_CALLOUT_LINE_GAP = 2

_TOOLTIP_PX = 13
_TOOLTIP_PAD = 10
_TOOLTIP_STEP = 18
_TOOLTIP_BLANK = 8
_TOOLTIP_RADIUS = 8
_TOOLTIP_MARGIN = 4

_CHECKBOX_RADIUS = 3

_HINTS_GAP = 20

_PANEL_W = 560
_PANEL_PAD = 24
_PANEL_RADIUS = 12
_PANEL_TITLE_PX = 20
_PANEL_LINE_PX = 15
_PANEL_HINT_PX = 13
_PANEL_GAP = 12
_PANEL_OVERLAY_ALPHA = 200

# One key hint in a row: a keycap label, several labels, or () for a caption alone.
KeyItem = tuple[str | Sequence[str], str]

# Keycap inside a primary button (spec: border #8f92f5, bg #5558e0). The spec text
# colour #e0e1ff gives 4.25:1 on that bg, below AA for 12 px text; TEXT gives 4.85:1.
_PRIMARY_KEYCAP_BORDER = (143, 146, 245)
_PRIMARY_KEYCAP_TEXT = colors.TEXT
_PRIMARY_KEYCAP_BG = (85, 88, 224)


def keycap_size(label: str, min_w: int = _KEYCAP_MIN_W) -> tuple[int, int]:
    """Size of a keycap showing *label*: 12 px text, 6 px padding, at least *min_w* wide."""
    text_w = get_font_px(_KEYCAP_PX).size(label)[0]
    return max(min_w, text_w + 2 * _KEYCAP_PAD), KEYCAP_H


def _draw_keycap(
    surface: pygame.Surface,
    pos: tuple[int, int],
    label: str,
    bg: RGB,
    border: RGB,
    fg: RGB,
    min_w: int = _KEYCAP_MIN_W,
) -> pygame.Rect:
    rect = pygame.Rect(pos, keycap_size(label, min_w))
    pygame.draw.rect(surface, bg, rect, border_radius=_KEYCAP_RADIUS)
    pygame.draw.rect(surface, border, rect, 1, border_radius=_KEYCAP_RADIUS)
    # A 2 px bottom edge gives the key its "pressable" depth.
    pygame.draw.line(
        surface,
        border,
        (rect.left + _KEYCAP_RADIUS // 2, rect.bottom - 2),
        (rect.right - 1 - _KEYCAP_RADIUS // 2, rect.bottom - 2),
    )
    text = get_font_px(_KEYCAP_PX).render(label, True, fg)
    surface.blit(text, text.get_rect(center=(rect.centerx, rect.centery - 1)))
    return rect


def draw_keycap(
    surface: pygame.Surface,
    pos: tuple[int, int],
    label: str,
    *,
    primary: bool = False,
    min_w: int = _KEYCAP_MIN_W,
) -> pygame.Rect:
    """Draw a keycap with its top-left corner at *pos*; *primary* is the on-accent style."""
    if primary:
        return _draw_keycap(
            surface,
            pos,
            label,
            _PRIMARY_KEYCAP_BG,
            _PRIMARY_KEYCAP_BORDER,
            _PRIMARY_KEYCAP_TEXT,
            min_w,
        )
    return _draw_keycap(
        surface, pos, label, colors.SURFACE, colors.KEYCAP_BORDER, colors.TEXT, min_w
    )


def button_size(
    label: str, keycap: str | None = None, *, keycap_first: bool = False
) -> tuple[int, int]:
    """Size of a button: 16 px Medium label, 22 px padding, optional keycap 10 px away.

    *keycap_first* only moves the keycap before the label; the width is the same.
    """
    width = get_font_px(_BUTTON_PX, "medium").size(label)[0] + 2 * _BUTTON_PAD
    if keycap is not None:
        width += _BUTTON_GAP + keycap_size(keycap)[0]
    return width, BUTTON_H


def draw_button(
    surface: pygame.Surface,
    pos: tuple[int, int],
    label: str,
    kind: ButtonKind,
    keycap: str | None = None,
    *,
    keycap_first: bool = False,
) -> pygame.Rect:
    """Draw a primary, secondary or disabled button with its top-left corner at *pos*.

    With *keycap_first* the keycap comes before the label ("← Back").
    """
    rect = pygame.Rect(pos, button_size(label, keycap))
    if kind == "primary":
        pygame.draw.rect(surface, colors.ACCENT, rect, border_radius=_BUTTON_RADIUS)
        fg = colors.TEXT
    else:
        pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_BUTTON_RADIUS)
        pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_BUTTON_RADIUS)
        fg = colors.ACCENT_LIGHT if kind == "secondary" else colors.TEXT_3
    text = get_font_px(_BUTTON_PX, "medium").render(label, True, fg)
    x = rect.left + _BUTTON_PAD
    if keycap is not None and keycap_first:
        kx = x
        x += keycap_size(keycap)[0] + _BUTTON_GAP
    else:
        kx = x + text.get_width() + _BUTTON_GAP
    surface.blit(text, (x, rect.centery - text.get_height() // 2))
    if keycap is not None:
        ky = rect.centery - KEYCAP_H // 2
        if kind == "primary":
            draw_keycap(surface, (kx, ky), keycap, primary=True)
        elif kind == "secondary":
            draw_keycap(surface, (kx, ky), keycap)
        else:
            _draw_keycap(
                surface, (kx, ky), keycap, colors.SURFACE, colors.KEYCAP_BORDER, colors.TEXT_3
            )
    return rect


def draw_chip(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Draw an empty pill (SURFACE fill, LINE border); the caller draws its content."""
    radius = CHIP_H // 2
    pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=radius)
    pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=radius)


def eyebrow_size(text: str) -> tuple[int, int]:
    """Size of *text* drawn by draw_eyebrow (uppercased, 12 px Medium)."""
    return get_font_px(_EYEBROW_PX, "medium").size(text.upper())


def draw_eyebrow(
    surface: pygame.Surface, pos: tuple[int, int], text: str, color: RGB = colors.TEXT_3
) -> pygame.Rect:
    """Draw *text* uppercased in 12 px Medium with its top-left corner at *pos*."""
    rendered = get_font_px(_EYEBROW_PX, "medium").render(text.upper(), True, color)
    return surface.blit(rendered, pos)


def draw_mini_bar(
    surface: pygame.Surface, rect: pygame.Rect, fraction: float, fill: RGB = colors.DONE
) -> None:
    """Draw a rounded progress track filled to *fraction* (clamped to 0..1)."""
    fraction = min(1.0, max(0.0, fraction))
    radius = rect.h // 2
    pygame.draw.rect(surface, colors.SURFACE_2, rect, border_radius=radius)
    fill_w = round(rect.w * fraction)
    if fill_w > 0:
        filled = pygame.Rect(rect.left, rect.top, max(fill_w, rect.h), rect.h)
        filled.w = min(filled.w, rect.w)
        pygame.draw.rect(surface, fill, filled, border_radius=radius)


def draw_chevron(
    surface: pygame.Surface,
    center: tuple[int, int],
    direction: Literal["right", "down"],
    color: RGB,
    size: int = 5,
) -> pygame.Rect:
    """Draw a 2 px chevron (▸ collapsed, ▾ expanded) centred on *center*."""
    cx, cy = center
    half = size // 2
    if direction == "right":
        points = [(cx - half, cy - size), (cx + half, cy), (cx - half, cy + size)]
    else:
        points = [(cx - size, cy - half), (cx, cy + half), (cx + size, cy - half)]
    return pygame.draw.lines(surface, color, False, points, 2)


def draw_hamburger(surface: pygame.Surface, rect: pygame.Rect, color: RGB) -> None:
    """Draw three 2 px horizontal lines spread over *rect* (the ☰ glyph)."""
    for i in range(3):
        y = rect.top + round(i * (rect.h - 2) / 2)
        pygame.draw.line(surface, color, (rect.left, y), (rect.right - 1, y), 2)


def wrap_text(text: str, font: pygame.font.Font, max_w: int) -> list[str]:
    """Greedy word wrap; each "\\n" starts a new paragraph and a blank line stays blank."""
    lines: list[str] = []
    for para in text.split("\n"):
        if not para.strip():
            lines.append("")
            continue
        words = para.split()
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= max_w:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


SLIDER_TRACK_OFFSET = 28  # the track's centre below the label's top
_SLIDER_LABEL_PX = 13
_SLIDER_VALUE_PX = 15
_SLIDER_TRACK_H = 4
_SLIDER_THUMB_R = 8
_SLIDER_VALUE_GAP = 12


def draw_slider(
    surface: pygame.Surface,
    pos: tuple[int, int],
    width: int,
    frac: float,
    label: str,
    value_text: str,
    *,
    active: bool = True,
) -> None:
    """Draw a horizontal slider with its label's top-left corner at *pos*.

    A 13 px Medium TEXT_2 label, a 4 px SURFACE_2 track ``SLIDER_TRACK_OFFSET`` px below
    the label's top, the part up to the thumb and an 8 px thumb in ACCENT (TEXT_3 when
    not *active*), and *value_text* in 15 px TEXT 12 px after the track's end.
    """
    x, y = pos
    label_font = get_font_px(_SLIDER_LABEL_PX, "medium")
    surface.blit(label_font.render(label, True, colors.TEXT_2), (x, y))
    ty = y + SLIDER_TRACK_OFFSET
    top = ty - _SLIDER_TRACK_H // 2
    pygame.draw.rect(surface, colors.SURFACE_2, (x, top, width, _SLIDER_TRACK_H), border_radius=2)
    tx = x + round(min(1.0, max(0.0, frac)) * width)
    color = colors.ACCENT if active else colors.TEXT_3
    if tx > x:
        pygame.draw.rect(surface, color, (x, top, tx - x, _SLIDER_TRACK_H), border_radius=2)
    pygame.draw.circle(surface, color, (tx, ty), _SLIDER_THUMB_R)
    value = get_font_px(_SLIDER_VALUE_PX).render(value_text, True, colors.TEXT)
    surface.blit(value, (x + width + _SLIDER_VALUE_GAP, ty - value.get_height() // 2))


def segmented_layout(
    labels: Sequence[str], pos: tuple[int, int]
) -> tuple[pygame.Rect, list[pygame.Rect]]:
    """Place segmented tabs: the track rect (top-left at *pos*) and one rect per label."""
    font = get_font_px(SEGMENT_PX, "medium")
    seg_h = 2 * _SEG_PAD_Y + font.get_height()
    widths = [2 * _SEG_PAD_X + font.size(label)[0] for label in labels]
    track_w = 2 * _SEG_PAD + sum(widths) + _SEG_GAP * max(0, len(labels) - 1)
    track = pygame.Rect(pos, (track_w, seg_h + 2 * _SEG_PAD))
    segments: list[pygame.Rect] = []
    x = track.left + _SEG_PAD
    for w in widths:
        segments.append(pygame.Rect(x, track.top + _SEG_PAD, w, seg_h))
        x += w + _SEG_GAP
    return track, segments


def draw_segmented(
    surface: pygame.Surface,
    track: pygame.Rect,
    segments: Sequence[pygame.Rect],
    labels: Sequence[str],
    active: int,
    *,
    enabled: bool = True,
) -> None:
    """Draw segmented tabs from :func:`segmented_layout`; segment *active* is filled ACCENT.

    Disabled, the active segment is SURFACE_2 and every label TEXT_3.
    """
    pygame.draw.rect(surface, colors.SURFACE, track, border_radius=_SEG_RADIUS)
    pygame.draw.rect(surface, colors.LINE, track, 1, border_radius=_SEG_RADIUS)
    for i, (rect, label) in enumerate(zip(segments, labels)):
        on = i == active
        if on:
            fill = colors.ACCENT if enabled else colors.SURFACE_2
            pygame.draw.rect(surface, fill, rect, border_radius=_SEG_INNER_RADIUS)
        font = get_font_px(SEGMENT_PX, "medium" if on else "regular")
        if not enabled:
            color = colors.TEXT_3
        else:
            color = colors.TEXT if on else colors.TEXT_2
        text = font.render(label, True, color)
        surface.blit(text, text.get_rect(center=rect.center))


def key_hint_size(keys: Sequence[str], caption: str) -> tuple[int, int]:
    """Size of a key hint: keycaps 4 px apart, then the caption 6 px after the last one."""
    keys_w = sum(keycap_size(k)[0] for k in keys) + _HINT_KEY_GAP * max(0, len(keys) - 1)
    caption_w, caption_h = get_font_px(_HINT_PX).size(caption)
    return keys_w + _HINT_CAPTION_GAP + caption_w, max(KEYCAP_H, caption_h)


def draw_key_hint(
    surface: pygame.Surface, pos: tuple[int, int], keys: Sequence[str], caption: str
) -> pygame.Rect:
    """Draw keycaps followed by a 13 px TEXT_3 caption; returns the rect it covers."""
    rect = pygame.Rect(pos, key_hint_size(keys, caption))
    x = rect.left
    top = rect.centery - KEYCAP_H // 2
    for i, key in enumerate(keys):
        cap = draw_keycap(surface, (x, top), key)
        x = cap.right + (_HINT_KEY_GAP if i < len(keys) - 1 else _HINT_CAPTION_GAP)
    text = get_font_px(_HINT_PX).render(caption, True, colors.TEXT_3)
    surface.blit(text, (x, rect.centery - text.get_height() // 2))
    return rect


def draw_callout(surface: pygame.Surface, rect: pygame.Rect, text: str) -> list[pygame.Rect]:
    """Draw a tip banner: ACCENT_BG fill, a 3 px ACCENT bar, wrapped 14 px READING text.

    Lines that do not fit are dropped and the last kept line ends with "…".
    Returns the rect of each drawn line.
    """
    pygame.draw.rect(surface, colors.ACCENT_BG, rect)
    pygame.draw.rect(surface, colors.ACCENT, (rect.left, rect.top, _CALLOUT_BAR_W, rect.h))
    font = get_font_px(_CALLOUT_PX)
    max_w = rect.w - 2 * _CALLOUT_PAD_X
    lines = wrap_text(text, font, max_w)
    step = font.get_height() + _CALLOUT_LINE_GAP
    fit = max(1, (rect.h - 2 * _CALLOUT_LINE_GAP) // step)
    if len(lines) > fit:
        rest = " ".join(lines[fit - 1 :])
        lines = lines[: fit - 1] + [fit_text(font, rest, max_w)]
    lines = [fit_text(font, line, max_w) for line in lines]
    block_h = len(lines) * step - _CALLOUT_LINE_GAP
    y = rect.top + (rect.h - block_h) // 2
    drawn: list[pygame.Rect] = []
    for line in lines:
        rendered = font.render(line, True, colors.READING)
        drawn.append(surface.blit(rendered, (rect.left + _CALLOUT_PAD_X, y)))
        y += step
    return drawn


def draw_tooltip(
    surface: pygame.Surface,
    pos: tuple[int, int],
    lines: Sequence[str],
    *,
    max_w: int = 300,
) -> pygame.Rect:
    """Draw a tooltip box near *pos*, kept 4 px inside *surface*; returns the box rect.

    ``lines[0]`` is the Medium title, the rest are body lines, and "" is an 8 px gap.
    """
    inner_w = max_w - 2 * _TOOLTIP_PAD
    rows: list[tuple[str, bool]] = []  # (text, is_title); "" is a gap
    for i, line in enumerate(lines):
        if not line:
            rows.append(("", False))
            continue
        font = get_font_px(_TOOLTIP_PX, "medium" if i == 0 else "regular")
        for part in wrap_text(line, font, inner_w):
            rows.append((fit_text(font, part, inner_w), i == 0))
    text_w = 0
    height = 0
    for text, is_title in rows:
        if not text:
            height += _TOOLTIP_BLANK
            continue
        font = get_font_px(_TOOLTIP_PX, "medium" if is_title else "regular")
        text_w = max(text_w, font.size(text)[0])
        height += _TOOLTIP_STEP
    box = pygame.Rect(pos, (text_w + 2 * _TOOLTIP_PAD, height + 2 * _TOOLTIP_PAD))
    box.clamp_ip(surface.get_rect().inflate(-2 * _TOOLTIP_MARGIN, -2 * _TOOLTIP_MARGIN))
    pygame.draw.rect(surface, colors.SURFACE_2, box, border_radius=_TOOLTIP_RADIUS)
    pygame.draw.rect(surface, colors.KEYCAP_BORDER, box, 1, border_radius=_TOOLTIP_RADIUS)
    y = box.top + _TOOLTIP_PAD
    for text, is_title in rows:
        if not text:
            y += _TOOLTIP_BLANK
            continue
        font = get_font_px(_TOOLTIP_PX, "medium" if is_title else "regular")
        rendered = font.render(text, True, colors.TEXT if is_title else colors.TEXT_2)
        surface.blit(rendered, (box.left + _TOOLTIP_PAD, y))
        y += _TOOLTIP_STEP
    return box


def draw_checkbox(surface: pygame.Surface, rect: pygame.Rect, checked: bool) -> None:
    """Draw a SURFACE box with a TEXT_3 border and, when *checked*, a 2 px ACCENT check.

    The border is TEXT_3, not LINE, so an unchecked box still reads as a control on a
    SURFACE panel (LINE on SURFACE is 1.2:1).
    """
    pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=_CHECKBOX_RADIUS)
    pygame.draw.rect(surface, colors.TEXT_3, rect, 1, border_radius=_CHECKBOX_RADIUS)
    if checked:
        points = [
            (rect.x + 2, rect.centery),
            (rect.centerx, rect.bottom - 2),
            (rect.right - 2, rect.y + 2),
        ]
        pygame.draw.lines(surface, colors.ACCENT, False, points, 2)


def _item_keys(keys: str | Sequence[str]) -> list[str]:
    return [keys] if isinstance(keys, str) else list(keys)


def _item_size(item: KeyItem) -> tuple[int, int]:
    keys, caption = item
    labels = _item_keys(keys)
    if labels:
        return key_hint_size(labels, caption)
    w, h = get_font_px(_HINT_PX).size(caption)
    return w, max(KEYCAP_H, h)


def key_hints_size(items: Sequence[KeyItem], gap: int = _HINTS_GAP) -> tuple[int, int]:
    """Size of a row of key hints laid out *gap* px apart."""
    sizes = [_item_size(item) for item in items]
    if not sizes:
        return 0, 0
    return sum(w for w, _ in sizes) + gap * (len(sizes) - 1), max(h for _, h in sizes)


def draw_key_hints(
    surface: pygame.Surface,
    center: tuple[int, int],
    items: Sequence[KeyItem],
    gap: int = _HINTS_GAP,
) -> list[pygame.Rect]:
    """Draw a row of key hints centred on *center*; returns one rect per item.

    An item with no keys, ``((), caption)``, is drawn as the 13 px TEXT_3 caption alone.
    """
    total_w, _ = key_hints_size(items, gap)
    x = center[0] - total_w // 2
    rects: list[pygame.Rect] = []
    for item in items:
        w, h = _item_size(item)
        pos = (x, center[1] - h // 2)
        labels = _item_keys(item[0])
        if labels:
            rects.append(draw_key_hint(surface, pos, labels, item[1]))
        else:
            rect = pygame.Rect(pos, (w, h))
            text = get_font_px(_HINT_PX).render(item[1], True, colors.TEXT_3)
            surface.blit(text, (rect.left, rect.centery - text.get_height() // 2))
            rects.append(rect)
        x += w + gap
    return rects


def draw_mark(surface: pygame.Surface, rect: pygame.Rect, ok: bool) -> None:
    """Draw a 2 px check in DONE (*ok*) or a cross in ERROR inside *rect*.

    Drawn as shapes: the UI font does not render the check and cross glyphs reliably.
    """
    inner = rect.inflate(-4, -4)
    if ok:
        points = [
            (inner.left, inner.centery),
            (inner.left + inner.w // 3, inner.bottom),
            (inner.right, inner.top),
        ]
        pygame.draw.lines(surface, colors.DONE, False, points, 2)
    else:
        pygame.draw.line(surface, colors.ERROR, inner.topleft, inner.bottomright, 2)
        pygame.draw.line(surface, colors.ERROR, inner.bottomleft, inner.topright, 2)


_STAR_GAP = 4
_STAR_INNER = 0.4  # inner radius as a share of the outer one


def _star_points(center: tuple[float, float], radius: float) -> list[tuple[float, float]]:
    """The 10 corners of a five-point star with its first point straight up."""
    cx, cy = center
    points = []
    for k in range(10):
        r = radius if k % 2 == 0 else radius * _STAR_INNER
        angle = math.pi / 2 + k * math.pi / 5
        points.append((cx + r * math.cos(angle), cy - r * math.sin(angle)))
    return points


def draw_stars(
    surface: pygame.Surface, pos: tuple[int, int], earned: int, total: int = 3, size: int = 16
) -> pygame.Rect:
    """Draw *total* stars from *pos* (top-left), the first *earned* filled; returns the row.

    Earned stars are PUZZLE, the rest a 1 px TEXT_3 outline. Drawn as shapes: Inter has
    no star glyph.
    """
    for i in range(total):
        center = (pos[0] + i * (size + _STAR_GAP) + size / 2, pos[1] + size / 2)
        points = _star_points(center, size / 2)
        if i < earned:
            pygame.draw.polygon(surface, colors.PUZZLE, points)
        else:
            pygame.draw.polygon(surface, colors.TEXT_3, points, 1)
    return pygame.Rect(pos[0], pos[1], total * size + (total - 1) * _STAR_GAP, size)


_PROGRESS_H = 4
_PROGRESS_LABEL_PX = 13


def draw_trial_progress(surface: pygame.Surface, done: int, total: int, label: str) -> None:
    """A 4 px SURFACE_2 track across the top, filled in ACCENT for *done* of *total*.

    *label* (e.g. "Próba 7 / 24") is drawn under the track in 13 px TEXT_3. Nothing is
    filled when *total* is not positive.
    """
    w = surface.get_width()
    pygame.draw.rect(surface, colors.SURFACE_2, (0, 0, w, _PROGRESS_H))
    if total > 0:
        fill = int(w * min(max(done, 0), total) / total)
        if fill > 0:
            pygame.draw.rect(surface, colors.ACCENT, (0, 0, fill, _PROGRESS_H))
    if label:
        text = get_font_px(_PROGRESS_LABEL_PX).render(label, True, colors.TEXT_3)
        surface.blit(text, (16, _PROGRESS_H + 10))


def draw_summary_panel(
    surface: pygame.Surface, title: str, lines: Sequence[str], hint: str
) -> pygame.Rect:
    """Dim the screen and draw a centred exit-summary panel; returns the panel rect."""
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill((*colors.CANVAS, _PANEL_OVERLAY_ALPHA))
    surface.blit(overlay, (0, 0))

    title_font = get_font_px(_PANEL_TITLE_PX, "semibold")
    line_font = get_font_px(_PANEL_LINE_PX)
    hint_font = get_font_px(_PANEL_HINT_PX)
    text_w = _PANEL_W - 2 * _PANEL_PAD
    body = [row for line in lines for row in wrap_text(line, line_font, text_w)]
    h = (
        2 * _PANEL_PAD
        + title_font.get_height()
        + _PANEL_GAP
        + len(body) * line_font.get_linesize()
        + _PANEL_GAP
        + hint_font.get_height()
    )
    panel = pygame.Rect(0, 0, _PANEL_W, h)
    panel.center = surface.get_rect().center
    pygame.draw.rect(surface, colors.SURFACE, panel, border_radius=_PANEL_RADIUS)
    pygame.draw.rect(surface, colors.LINE, panel, 1, border_radius=_PANEL_RADIUS)

    y = panel.top + _PANEL_PAD
    rendered = title_font.render(fit_text(title_font, title, text_w), True, colors.TEXT)
    surface.blit(rendered, (panel.left + _PANEL_PAD, y))
    y += title_font.get_height() + _PANEL_GAP
    for row in body:
        surface.blit(line_font.render(row, True, colors.TEXT_2), (panel.left + _PANEL_PAD, y))
        y += line_font.get_linesize()
    y += _PANEL_GAP
    rendered = hint_font.render(fit_text(hint_font, hint, text_w), True, colors.TEXT_3)
    surface.blit(rendered, (panel.left + _PANEL_PAD, y))
    return panel
