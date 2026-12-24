"""Bridge from matplotlib figures to pygame surfaces, with the app's chart typography.

Every in-game chart goes through ``figure_to_surface``. Before drawing, it applies the
typography rule in one place: every visible text artist uses the bundled Inter font
and is at least ``CHART_MIN_PX`` pixels tall on the canvas; titles are SemiBold.
Sizes above the floor stay as the caller set them. This also covers figures built by
``analytics`` modules, which stay free of pygame and font concerns.
"""

from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import pygame
from matplotlib import font_manager
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.text import Text

from cognitive_data_arcade.engine import colors, fonts

CHART_MIN_PX = 13
_registered = False


def apply_chart_style() -> None:
    """Register bundled Inter with matplotlib and make it the default family.

    Idempotent. Does nothing (and never raises) when the font files are missing, so
    charts fall back to matplotlib's default font.
    """
    global _registered
    if _registered:
        return
    present = [
        p for p in (fonts.font_file(w) for w in ("regular", "medium", "semibold")) if p.exists()
    ]
    if not present:
        return
    for path in present:
        font_manager.fontManager.addfont(str(path))
    matplotlib.rcParams["font.family"] = ["Inter"]
    _registered = True


def _normalise_text(fig: Figure) -> None:
    """Raise small text to the floor, use Inter, and make titles SemiBold."""
    floor_pt = CHART_MIN_PX * 72 / fig.dpi
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            # Materialise tick labels now; ticks created later at draw time copy their
            # properties from the first tick, so one pass before the draw is enough.
            axis.get_ticklabels(which="both")
    titles = {id(ax.title) for ax in fig.axes}
    suptitle = getattr(fig, "_suptitle", None)
    if suptitle is not None:
        titles.add(id(suptitle))
    for text in fig.findobj(Text):
        if not text.get_visible() or not text.get_text().strip():
            continue
        if text.get_fontsize() < floor_pt:
            text.set_fontsize(floor_pt)
        if _registered:
            text.set_fontfamily("Inter")
        if id(text) in titles:
            text.set_fontweight(600)


def mpl_color(rgb: colors.RGB) -> str:
    """Return an RGB token as a lowercase ``"#rrggbb"`` string for matplotlib."""
    return "#{:02x}{:02x}{:02x}".format(*rgb[:3])


def style_axes(ax: Axes) -> None:
    """Colour a game chart with the app tokens; call it after labels and ticks are set.

    Figure and axes face SURFACE, spines LINE, ticks TEXT_3, axis labels and title TEXT_2.
    """
    surface, line = mpl_color(colors.SURFACE), mpl_color(colors.LINE)
    ax.figure.set_facecolor(surface)
    ax.set_facecolor(surface)
    for spine in ax.spines.values():
        spine.set_edgecolor(line)
    ax.tick_params(colors=mpl_color(colors.TEXT_3), which="both")
    text_2 = mpl_color(colors.TEXT_2)
    ax.xaxis.label.set_color(text_2)
    ax.yaxis.label.set_color(text_2)
    ax.title.set_color(text_2)


def figure_to_surface(fig: Figure, size: tuple[int, int]) -> pygame.Surface:
    """Render a matplotlib Figure to a pygame Surface of exactly `size` pixels.

    Applies the chart typography rule, draws the figure once, and closes it after
    conversion to free matplotlib memory.
    """
    dpi = fig.dpi
    fig.set_size_inches(size[0] / dpi, size[1] / dpi)
    apply_chart_style()
    _normalise_text(fig)
    fig.canvas.draw()
    actual_size = fig.canvas.get_width_height()
    buf = fig.canvas.buffer_rgba()
    surface = pygame.image.frombuffer(buf, actual_size, "RGBA").copy()
    plt.close(fig)
    return surface


apply_chart_style()
