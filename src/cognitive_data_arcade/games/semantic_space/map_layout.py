"""Where the word map draws its nodes and labels.

Node positions come from the word data, scaled into the map area. Each label is placed
by a fixed rule that tries every spot near its node and never covers another label or
another node, so the map stays readable where clusters meet.
"""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.games.semantic_space.word_data import WORDS
from cognitive_data_arcade.ui.round_bar import CARD

NODE_R = 7
LEGEND_H = 28
MAP_RECT = pygame.Rect(CARD.x + 12, CARD.y + 12, CARD.w - 24, CARD.h - 24 - LEGEND_H)
CLUSTER_COLORS: dict[str, colors.RGB] = {
    "emocje": colors.mix(colors.ACCENT_LIGHT, colors.ERROR, 0.5),
    "zwierzeta": colors.DONE,
    "nauka": colors.LAB,
    "jedzenie": colors.PUZZLE,
    "sport": colors.ACCENT_LIGHT,
}

_REACH = 48  # the farthest a label may sit from its node
_STEP = 2
_cache: dict[tuple, dict[str, pygame.Rect]] = {}


def node_positions(area: pygame.Rect = MAP_RECT) -> dict[str, tuple[int, int]]:
    """Each word's node centre: its (x, y) in [0, 1] mapped into *area* inset by a node."""
    inset = NODE_R + 4
    w, h = area.w - 2 * inset, area.h - 2 * inset
    return {
        key: (round(area.x + inset + wd["x"] * w), round(area.y + inset + wd["y"] * h))
        for key, wd in WORDS.items()
    }


def _node_boxes(positions: dict[str, tuple[int, int]]) -> list[pygame.Rect]:
    return [
        pygame.Rect(x - NODE_R, y - NODE_R, 2 * NODE_R, 2 * NODE_R) for x, y in positions.values()
    ]


def _candidates(center: tuple[int, int], size: tuple[int, int]) -> list[pygame.Rect]:
    """Plate rects near *center*, best first: close, centred under the node, not above."""
    x, y = center
    w, h = size
    ranked: list[tuple[float, pygame.Rect]] = []
    for dy in range(-_REACH, _REACH + 1, _STEP):
        for dx in range(-_REACH - w, _REACH + 1, _STEP):
            rect = pygame.Rect(x + dx, y + dy, w, h)
            nx = min(max(x, rect.left), rect.right)
            ny = min(max(y, rect.top), rect.bottom)
            dist = ((nx - x) ** 2 + (ny - y) ** 2) ** 0.5
            if dist < NODE_R + 2 or dist > _REACH:
                continue
            score = dist + 0.05 * abs(rect.centerx - x) + (3 if rect.top < y else 0)
            ranked.append((score, rect))
    ranked.sort(key=lambda item: item[0])
    return [rect for _, rect in ranked]


def place_labels(
    positions: dict[str, tuple[int, int]],
    font: pygame.font.Font,
    area: pygame.Rect = MAP_RECT,
    pad: int = 2,
) -> dict[str, pygame.Rect]:
    """Each word's label plate (its text plus *pad* each side), in ``WORDS`` order.

    A plate lies inside *area* and overlaps no node and no plate placed before it. A word
    with no free spot gets none (the real data always has one).
    """
    key = (tuple(sorted(positions.items())), font.get_height(), tuple(area), pad)
    if key in _cache:
        return _cache[key]
    boxes = _node_boxes(positions)
    plates: dict[str, pygame.Rect] = {}
    for word, center in positions.items():
        tw, th = font.size(WORDS[word]["label"])
        for rect in _candidates(center, (tw + 2 * pad, th)):
            if not area.contains(rect):
                continue
            if rect.collidelist(boxes) != -1:
                continue
            if any(rect.colliderect(p) for p in plates.values()):
                continue
            plates[word] = rect
            break
    _cache[key] = plates
    return plates
