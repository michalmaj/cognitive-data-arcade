"""How the network games draw a network: nodes by SIR state, edges, the hover ring, the legend.

Shared by Social Network Simulator and Misinformation Spread. Node coordinates are the
graph's own; *offset* moves the whole drawing, so a click is hit-tested with the same
offset it was drawn with.

S (susceptible) is a quiet dot with an outline, I (infected) a filled ERROR dot and R
(recovered) a DONE ring: I and R differ in shape as well as colour, so they stay apart for
students who cannot tell red from green.
"""

from __future__ import annotations

import math

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.games.social_network.graph import Graph

__all__ = ["HUB_R", "NODE_R", "draw_network", "draw_sir_legend", "node_at"]

NODE_R = 10
HUB_R = 14

_EDGE = colors.mix(colors.LINE, colors.TEXT_3, 0.35)
_S_OUTLINE_W = 2
_R_RING_W = 3
_HOVER_GAP = 4
_HIT_SLACK = 4
_LEGEND_PX = 13
_LEGEND_DOT = 6
_LEGEND_GAP = 18  # between legend items
_LEGEND_TEXT_GAP = 6  # between a glyph and its label


def _at(node_xy: tuple[float, float], offset: tuple[int, int]) -> tuple[int, int]:
    return round(node_xy[0]) + offset[0], round(node_xy[1]) + offset[1]


def _draw_node(surface: pygame.Surface, center: tuple[int, int], radius: int, state: str) -> None:
    if state == "I":
        pygame.draw.circle(surface, colors.ERROR, center, radius)
    elif state == "R":
        pygame.draw.circle(surface, colors.SURFACE, center, radius)
        pygame.draw.circle(surface, colors.DONE, center, radius, _R_RING_W)
    else:
        pygame.draw.circle(surface, colors.SURFACE_2, center, radius)
        pygame.draw.circle(surface, colors.TEXT_3, center, radius, _S_OUTLINE_W)


def draw_network(
    surface: pygame.Surface,
    graph: Graph,
    *,
    offset: tuple[int, int] = (0, 0),
    hub: int | None = None,
    hover: int | None = None,
) -> None:
    """Draw *graph*'s edges and nodes; *hub* is drawn larger, *hover* gets a TEXT ring."""
    for a, b in graph.edges:
        na, nb = graph.nodes[a], graph.nodes[b]
        pygame.draw.line(surface, _EDGE, _at((na.x, na.y), offset), _at((nb.x, nb.y), offset))
    for i, node in enumerate(graph.nodes):
        radius = HUB_R if i == hub else NODE_R
        center = _at((node.x, node.y), offset)
        _draw_node(surface, center, radius, node.state)
        if i == hover:
            pygame.draw.circle(surface, colors.TEXT, center, radius + _HOVER_GAP, 2)


def node_at(
    graph: Graph,
    pos: tuple[int, int],
    *,
    offset: tuple[int, int] = (0, 0),
    hub: int | None = None,
) -> int | None:
    """The node under *pos* (within its radius plus a little slack), nearest first."""
    best: int | None = None
    best_d = math.inf
    for i, node in enumerate(graph.nodes):
        cx, cy = _at((node.x, node.y), offset)
        d = math.hypot(cx - pos[0], cy - pos[1])
        reach = (HUB_R if i == hub else NODE_R) + _HIT_SLACK
        if d <= reach and d < best_d:
            best, best_d = i, d
    return best


def draw_sir_legend(
    surface: pygame.Surface, pos: tuple[int, int], *, r_label: str = "odporny"
) -> pygame.Rect:
    """One row "S podatny · I zarażony · R <r_label>" with each state's glyph; its rect."""
    font = get_font_px(_LEGEND_PX)
    x, y = pos
    height = max(font.get_height(), 2 * _LEGEND_DOT)
    for state, label in (("S", "podatny"), ("I", "zarażony"), ("R", r_label)):
        _draw_node(surface, (x + _LEGEND_DOT, y + height // 2), _LEGEND_DOT, state)
        x += 2 * _LEGEND_DOT + _LEGEND_TEXT_GAP
        text = font.render(f"{state} {label}", True, colors.TEXT_2)
        surface.blit(text, (x, y + (height - text.get_height()) // 2))
        x += text.get_width() + _LEGEND_GAP
    return pygame.Rect(pos[0], y, x - _LEGEND_GAP - pos[0], height)
