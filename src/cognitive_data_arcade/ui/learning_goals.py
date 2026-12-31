"""The "what you'll learn" block: an eyebrow heading over a lesson's bulleted goals.

The menu lesson panel, the how-to-play screen and the session summary all draw it,
so it looks the same everywhere: no box, a small accent dot per goal, TEXT_2 text
wrapped to the block width with continuation lines aligned with the text.
"""

from __future__ import annotations

from collections.abc import Sequence

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.ui.widgets import draw_eyebrow, eyebrow_size, wrap_text

GOALS_TEXT_PX = 16
GOALS_LINE_H = 22
GOALS_TEXT_INDENT = 16
GOALS_HEAD_GAP = 10
GOALS_ITEM_GAP = 6

_BULLET_R = 3
_BULLET_X = 4


def goal_lines(goal: str, width: int) -> list[str]:
    """*goal* wrapped to the text column of a block *width* px wide."""
    return wrap_text(goal, get_font_px(GOALS_TEXT_PX), width - GOALS_TEXT_INDENT)


def goals_height(goals: Sequence[str], width: int) -> int:
    """Height of the block drawn for *goals* at *width*; 0 when there are none."""
    if not goals:
        return 0
    lines = sum(len(goal_lines(goal, width)) for goal in goals)
    head = eyebrow_size("X")[1] + GOALS_HEAD_GAP
    return head + lines * GOALS_LINE_H + GOALS_ITEM_GAP * (len(goals) - 1)


def draw_goals(
    surface: pygame.Surface,
    pos: tuple[int, int],
    width: int,
    heading: str,
    goals: Sequence[str],
) -> pygame.Rect:
    """Draw *heading* and the bulleted *goals* with the block's top-left at *pos*.

    Draws nothing for no goals. Returns the block's rect (*width* wide).
    """
    x, top = pos
    if not goals:
        return pygame.Rect(pos, (0, 0))
    font = get_font_px(GOALS_TEXT_PX)
    head = draw_eyebrow(surface, (x, top), heading)
    y = head.top + eyebrow_size("X")[1] + GOALS_HEAD_GAP
    for i, goal in enumerate(goals):
        if i:
            y += GOALS_ITEM_GAP
        pygame.draw.circle(
            surface, colors.ACCENT_LIGHT, (x + _BULLET_X, y + GOALS_LINE_H // 2), _BULLET_R
        )
        for line in goal_lines(goal, width):
            rendered = font.render(line, True, colors.TEXT_2)
            surface.blit(
                rendered, (x + GOALS_TEXT_INDENT, y + (GOALS_LINE_H - rendered.get_height()) // 2)
            )
            y += GOALS_LINE_H
    return pygame.Rect(x, top, width, goals_height(goals, width))
