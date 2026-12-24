from __future__ import annotations

from dataclasses import dataclass, field

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import figure_to_surface, mpl_color, style_axes
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.games.feature_hunter.config import EASY, HARD, MEDIUM, DifficultyConfig
from cognitive_data_arcade.games.feature_hunter.features import Feature
from cognitive_data_arcade.games.feature_hunter.simulator import simulate_scatter

_LABEL_H = 24
_LABEL_PX = 13
_LABEL_PAD = 4
_PLOT_MARGIN = 8


def difficulty_color(difficulty: DifficultyConfig) -> colors.RGB:
    """Semantic colour of a difficulty level: easy DONE, medium PUZZLE, hard ERROR."""
    return {EASY: colors.DONE, MEDIUM: colors.PUZZLE, HARD: colors.ERROR}.get(
        difficulty, colors.TEXT
    )


@dataclass
class FeatureCard:
    feature: Feature
    surface: pygame.Surface
    home_rect: pygame.Rect  # original grid position (for snap-back)
    rect: pygame.Rect  # current position (moves during drag)
    assigned: str | None = None  # None | "useful" | "noise"
    dragging: bool = False
    drag_offset: tuple[int, int] = field(default_factory=lambda: (0, 0))


def grid_layout(n: int) -> tuple[int, int]:
    """Return (cols, rows) for n cards. Supports n in {4, 6, 8}."""
    mapping = {4: (2, 2), 6: (3, 2), 8: (4, 2)}
    return mapping.get(n, (n, 1))


def render_card(feature: Feature, card_w: int, card_h: int, seed: int) -> pygame.Surface:
    """Render a FeatureCard surface: name bar (top 24 px) + scatter plot (the rest)."""
    plot_h = card_h - _LABEL_H
    dpi = 100
    fig_w_in = card_w / dpi
    fig_h_in = plot_h / dpi

    x, y = simulate_scatter(feature, n_points=60, seed=seed)

    fig, ax = plt.subplots(figsize=(fig_w_in, fig_h_in), dpi=dpi)
    # The values are normalised to 0..1, so the card shows only the trend: no tick
    # labels or axis titles, which did not fit on the narrow cards.
    mx, my = _PLOT_MARGIN / card_w, _PLOT_MARGIN / plot_h
    fig.subplots_adjust(left=mx, right=1 - mx, bottom=my, top=1 - my)
    ax.scatter(x, y, s=10, alpha=0.70, color=mpl_color(colors.ACCENT_LIGHT))
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.tick_params(labelbottom=False, labelleft=False, length=3)
    style_axes(ax)

    plot_surf = figure_to_surface(fig, (card_w, plot_h))

    # Compose: name bar on top, scatter below
    card_surf = pygame.Surface((card_w, card_h))
    card_surf.fill(colors.SURFACE)
    card_surf.blit(plot_surf, (0, _LABEL_H))
    pygame.draw.line(card_surf, colors.LINE, (0, _LABEL_H - 1), (card_w, _LABEL_H - 1))

    font = get_font_px(_LABEL_PX)
    name = fit_text(font, feature.name_pl, card_w - 2 * _LABEL_PAD)
    lbl = font.render(name, True, colors.TEXT)
    card_surf.blit(lbl, ((card_w - lbl.get_width()) // 2, (_LABEL_H - lbl.get_height()) // 2))

    return card_surf
