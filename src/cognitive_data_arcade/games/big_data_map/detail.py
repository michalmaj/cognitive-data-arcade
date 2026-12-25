from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.colors import readable_on
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.widgets import draw_eyebrow, draw_key_hints, wrap_text

from .concept_data import DISPLAY_NUM, MODULE_COLORS, _node_map, get_connected, module_name

_W, _H = 1024, 768

_CONNECTED_DOT_R = 6
_HUE_BAR_W = 4

# Layout constants
_MARGIN = 40
_HEADER_TOP = 24
_FOOTER_H = 48
_ROW_PAD = 12
_REASON_LINES = 2
_TEXT_X = _MARGIN + _CONNECTED_DOT_R * 2 + 10


class ConceptDetailScene(Scene):
    """Full-screen detail panel for a single concept node."""

    def __init__(self, lesson_num: int, strings: Strings, back_scene: Scene | None) -> None:
        self._lesson_num = lesson_num
        self._strings = strings
        self._back_scene = back_scene
        self._done = False

        self._node = _node_map.get(lesson_num)
        self._connections = get_connected(lesson_num, max_count=5)

        self._font_title = get_font_px(24, "semibold")
        self._font_module = get_font_px(13)
        self._font_desc = get_font_px(16)
        self._font_conn_name = get_font_px(15, "medium")
        self._font_conn_reason = get_font_px(14)

    # --- scene protocol ---

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE:
            self._done = True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._done = True

    def update(self, dt: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._back_scene if self._done else None

    # --- drawing ---

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        if self._node is None:
            return
        lang = getattr(self._strings, "language", "pl")
        y = self._draw_header(surface, lang)
        y = self._draw_description(surface, lang, y)
        self._draw_connections(surface, lang, y)
        self._draw_footer(surface, lang)

    def _draw_header(self, surface: pygame.Surface, lang: str) -> int:
        """Draw the number, name and module; returns the y below the header."""
        node = self._node
        assert node is not None
        hue = MODULE_COLORS[node.module]
        on_canvas = readable_on(hue, colors.CANVAS)
        display = DISPLAY_NUM.get(node.lesson_num, node.lesson_num)
        name = (node.name_pl if lang == "pl" else node.name_en).replace("\n", " ")

        num_surf = self._font_title.render(str(display), True, on_canvas)
        surface.blit(num_surf, (_MARGIN + 12, _HEADER_TOP))
        name_x = _MARGIN + 12 + num_surf.get_width() + 14
        name = fit_text(self._font_title, name, _W - _MARGIN - name_x)
        surface.blit(self._font_title.render(name, True, colors.TEXT), (name_x, _HEADER_TOP))
        mod_y = _HEADER_TOP + num_surf.get_height() + 4
        mod_surf = self._font_module.render(module_name(node.module, lang), True, on_canvas)
        surface.blit(mod_surf, (_MARGIN + 12, mod_y))
        bottom = mod_y + mod_surf.get_height()
        pygame.draw.rect(surface, hue, (_MARGIN, _HEADER_TOP, _HUE_BAR_W, bottom - _HEADER_TOP))
        bottom += 16
        pygame.draw.line(surface, colors.LINE, (_MARGIN, bottom), (_W - _MARGIN, bottom), 1)
        return bottom + 16

    def _draw_description(self, surface: pygame.Surface, lang: str, y: int) -> int:
        node = self._node
        assert node is not None
        desc = node.description_pl if lang == "pl" else node.description_en
        for line in wrap_text(desc, self._font_desc, _W - 2 * _MARGIN):
            surface.blit(self._font_desc.render(line, True, colors.TEXT_2), (_MARGIN, y))
            y += self._font_desc.get_linesize()
        return y + 24

    def _draw_connections(self, surface: pygame.Surface, lang: str, y: int) -> None:
        draw_eyebrow(surface, (_MARGIN, y), "Powiązania" if lang == "pl" else "Connections")
        y += 28
        for i, (other, reason_pl, reason_en) in enumerate(self._connections):
            hue = MODULE_COLORS[other.module]
            display = DISPLAY_NUM.get(other.lesson_num, other.lesson_num)
            other_name = (other.name_pl if lang == "pl" else other.name_en).replace("\n", " ")
            reason = reason_pl if lang == "pl" else reason_en

            name_surf = self._font_conn_name.render(
                f"{display}. {other_name}", True, readable_on(hue, colors.CANVAS)
            )
            dot_y = y + name_surf.get_height() // 2
            pygame.draw.circle(surface, hue, (_MARGIN + _CONNECTED_DOT_R, dot_y), _CONNECTED_DOT_R)
            surface.blit(name_surf, (_TEXT_X, y))
            y += name_surf.get_height() + 2

            lines = self._reason_lines(reason)
            for line in lines:
                rendered = self._font_conn_reason.render(line, True, colors.TEXT_2)
                surface.blit(rendered, (_TEXT_X, y))
                y += self._font_conn_reason.get_linesize()

            y += _ROW_PAD
            if i < len(self._connections) - 1:
                pygame.draw.line(surface, colors.LINE, (_MARGIN, y), (_W - _MARGIN, y), 1)
                y += _ROW_PAD

    def _reason_lines(self, reason: str) -> list[str]:
        """The reason wrapped to at most _REASON_LINES lines, the last cut with "…"."""
        reason_w = _W - _MARGIN - _TEXT_X
        lines = wrap_text(reason, self._font_conn_reason, reason_w)
        if len(lines) <= _REASON_LINES:
            return lines
        rest = " ".join(lines[_REASON_LINES - 1 :])
        return [*lines[: _REASON_LINES - 1], fit_text(self._font_conn_reason, rest, reason_w)]

    def _draw_footer(self, surface: pygame.Surface, lang: str) -> None:
        footer_y = _H - _FOOTER_H
        pygame.draw.line(surface, colors.LINE, (0, footer_y), (_W, footer_y), 1)
        if lang == "pl":
            items = [("Backspace", "powrót do sieci pojęć"), ((), "lub kliknij")]
        else:
            items = [("Backspace", "back to the concept network"), ((), "or click")]
        draw_key_hints(surface, (_W // 2, footer_y + _FOOTER_H // 2), items)
