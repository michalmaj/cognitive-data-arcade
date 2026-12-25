# src/cognitive_data_arcade/games/data_cleaning/ui_legend.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.ui.widgets import draw_key_hints

_PANEL_W = 680
_PAD = 24
_NAME_W = 130  # column of the name; the description starts after it
_ROW_STEP = 30
_RADIUS = 12


def draw_legend_overlay(surface: pygame.Surface, strings: Strings) -> pygame.Rect:
    """Draw a centred legend panel over a dimmed screen; returns the panel rect."""
    w, h = surface.get_size()
    overlay = pygame.Surface((w, h), pygame.SRCALPHA)
    overlay.fill((*colors.CANVAS, 160))
    surface.blit(overlay, (0, 0))

    entries = [
        strings.legend_col_participant_id,
        strings.legend_col_session,
        strings.legend_col_trial,
        strings.legend_col_rt_ms,
        strings.legend_col_accuracy,
    ]
    panel = pygame.Rect(0, 0, _PANEL_W, _PAD + 28 + 16 + len(entries) * _ROW_STEP + 12 + 20 + _PAD)
    panel.center = (w // 2, h // 2)
    pygame.draw.rect(surface, colors.SURFACE, panel, border_radius=_RADIUS)
    pygame.draw.rect(surface, colors.LINE, panel, 1, border_radius=_RADIUS)

    title = get_font_px(20, "semibold").render(strings.legend_title, True, colors.TEXT)
    surface.blit(title, (panel.x + _PAD, panel.y + _PAD))

    font_name = get_font_px(14, "medium")
    font_desc = get_font_px(14)
    y = panel.y + _PAD + 28 + 16
    for entry in entries:
        name, _, desc = entry.partition(" — ")
        surface.blit(font_name.render(name, True, colors.ACCENT_LIGHT), (panel.x + _PAD, y))
        surface.blit(font_desc.render(desc, True, colors.TEXT_2), (panel.x + _PAD + _NAME_W, y))
        y += _ROW_STEP

    caption = "zamknij" if strings.language == "pl" else "close"
    draw_key_hints(surface, (panel.centerx, panel.bottom - _PAD - 10), [("L", caption)])
    return panel
