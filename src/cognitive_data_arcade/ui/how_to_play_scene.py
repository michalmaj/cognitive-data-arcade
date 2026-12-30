"""The shared how-to-play screen shown before a game starts (and from the pause menu).

Layout: an optional "module · lesson" eyebrow, the game title, the description in a
left column, a "Controls" card with one row per key binding on the right, and a
footer with the start button (plus an "Esc back to menu" hint when Esc leads out).
Rects drawn last frame are kept in ``_rects`` / ``_row_rects`` for hit-testing.
"""

from __future__ import annotations

from typing import Literal

import pygame

from cognitive_data_arcade.data.lesson_catalogue import MODULES, lesson_by_num, lesson_label
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.key_labels import display_key, is_key_label
from cognitive_data_arcade.ui.learning_goals import draw_goals, goals_height
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    button_size,
    draw_button,
    draw_eyebrow,
    draw_keycap,
    keycap_size,
    wrap_text,
)

CellKind = Literal["keycap", "text"]

_PAD = 72
_RIGHT = 1024 - _PAD
_EYEBROW_PX = 12
_TITLE_PX = 38
_TITLE_MAX_W = 880
_TITLE_GAP = 10
_COLUMNS_GAP = 28

_ABOUT_X, _ABOUT_W = _PAD, 483
_ABOUT_PX, _ABOUT_LH, _PARA_GAP = 17, 27, 12

_CARD_X, _CARD_W = 595, 357
_CARD_PAD_Y, _CARD_PAD_X = 20, 22
_CARD_RADIUS = 12
_CARD_EYEBROW_GAP = 14
_KEY_MIN_W, _KEY_MAX_W = 44, 130
_KEY_TEXT_PX, _KEY_TEXT_LH = 14, 19
_DESC_PX, _DESC_LH = 16, 22
_DESC_GAP = 14
_ROW_PAD = 7

_FOOT_BOTTOM = 720
_GOALS_GAP = 28  # above the learning goals
_GOALS_ROOMY = 40  # room the full-width block must leave to be chosen
_HINT_PX = 14
_HINT_GAP = 8


class HowToPlayScene(Scene):
    def __init__(
        self,
        game_info: GameInfo,
        strings: Strings,
        back_scene: Scene | None,
        esc_scene: Scene | None = None,
        *,
        lesson: int | None = None,
    ) -> None:
        self._game_info = game_info
        self._strings = strings
        self._back_scene = back_scene
        self._esc_scene = esc_scene
        self._lesson = lesson
        self._next: Scene | None = None
        self._done = False
        self._rects: dict[str, pygame.Rect] = {}
        self._row_rects: list[pygame.Rect] = []

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            esc = self._rects.get("esc")
            if esc is not None and esc.collidepoint(event.pos):
                self._next = self._esc_scene
            else:
                self._next = self._back_scene
            self._done = True
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self._next = self._esc_scene if self._esc_scene is not None else self._back_scene
            self._done = True
        elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
            self._next = self._back_scene
            self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next if self._done else None

    def _eyebrow_text(self) -> str | None:
        """ "Module 2 · Cognitive experiments · Lesson 06", or None for an unknown lesson."""
        lesson = lesson_by_num(self._lesson)
        if lesson is None:
            return None
        module = MODULES[lesson.module_idx].title(self._strings.language)
        return f"{module} · {self._strings.menu_lesson_prefix} {lesson_label(lesson.num)}"

    def _key_cells(self) -> list[tuple[CellKind, str]]:
        """One cell per binding: a keycap for real keys, accent text for anything else."""
        cells: list[tuple[CellKind, str]] = []
        for label, _ in self._game_info.key_bindings:
            if is_key_label(label):
                cells.append(("keycap", display_key(label)))
            else:
                cells.append(("text", label))
        return cells

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        self._rects = {}
        y = _PAD
        eyebrow = self._eyebrow_text()
        if eyebrow is not None:
            font = get_font_px(_EYEBROW_PX, "medium")
            text = fit_text(font, eyebrow.upper(), _TITLE_MAX_W)
            self._rects["eyebrow"] = draw_eyebrow(surface, (_PAD, y), text)
            y = self._rects["eyebrow"].bottom + _TITLE_GAP

        font_title = get_font_px(_TITLE_PX, "semibold")
        title = fit_text(font_title, self._game_info.title, _TITLE_MAX_W)
        self._rects["title"] = surface.blit(font_title.render(title, True, colors.TEXT), (_PAD, y))

        columns_top = self._rects["title"].bottom + _COLUMNS_GAP
        self._rects["about"] = self._draw_about(surface, columns_top)
        self._rects["card"] = self._draw_card(surface, columns_top)
        goals = self._draw_goals(surface)
        if goals is not None:
            self._rects["goals"] = goals
        self._draw_footer(surface)

    def _draw_goals(self, surface: pygame.Surface) -> pygame.Rect | None:
        """The lesson's learning goals under the columns, or None for an unknown lesson.

        Full width under the lower column when that leaves comfortable room above the
        start button; otherwise (a tall controls card) under the description, at its
        width.
        """
        lesson = lesson_by_num(self._lesson)
        if lesson is None:
            return None
        goals = lesson.goals(self._strings.language)
        if not goals:
            return None
        about, card = self._rects["about"], self._rects["card"]
        start_top = _FOOT_BOTTOM - button_size(*self._button_label())[1]
        x, width = _PAD, _RIGHT - _PAD
        top = max(about.bottom, card.bottom) + _GOALS_GAP
        if top + goals_height(goals, width) > start_top - _GOALS_ROOMY:
            x, width = _ABOUT_X, _ABOUT_W
            top = about.bottom + _GOALS_GAP
        return draw_goals(surface, (x, top), width, self._strings.goals_heading, goals)

    def _draw_about(self, surface: pygame.Surface, top: int) -> pygame.Rect:
        font = get_font_px(_ABOUT_PX)
        y = top
        for i, paragraph in enumerate(self._game_info.description_lines):
            if i:
                y += _PARA_GAP
            for line in wrap_text(paragraph, font, _ABOUT_W):
                rendered = font.render(line, True, colors.TEXT_2)
                surface.blit(rendered, (_ABOUT_X, y + (_ABOUT_LH - rendered.get_height()) // 2))
                y += _ABOUT_LH
        return pygame.Rect(_ABOUT_X, top, _ABOUT_W, y - top)

    def _key_column_width(self, cells: list[tuple[CellKind, str]]) -> int:
        font = get_font_px(_KEY_TEXT_PX, "medium")
        widths = [
            keycap_size(label, _KEY_MIN_W)[0] if kind == "keycap" else font.size(label)[0]
            for kind, label in cells
        ]
        return min(_KEY_MAX_W, max([_KEY_MIN_W, *widths]))

    def _draw_card(self, surface: pygame.Surface, top: int) -> pygame.Rect:
        cells = self._key_cells()
        key_w = self._key_column_width(cells)
        inner_x = _CARD_X + _CARD_PAD_X
        inner_w = _CARD_W - 2 * _CARD_PAD_X
        desc_x = inner_x + key_w + _DESC_GAP
        desc_w = inner_x + inner_w - desc_x
        key_font = get_font_px(_KEY_TEXT_PX, "medium")
        desc_font = get_font_px(_DESC_PX)

        # Lay the rows out first: the card's height depends on them.
        eyebrow_h = get_font_px(_EYEBROW_PX, "medium").get_height()
        y = top + _CARD_PAD_Y + eyebrow_h + _CARD_EYEBROW_GAP
        rows: list[tuple[pygame.Rect, CellKind, list[str], list[str]]] = []
        for (kind, label), (_, desc) in zip(cells, self._game_info.key_bindings):
            key_lines = [label] if kind == "keycap" else wrap_text(label, key_font, key_w)
            desc_lines = wrap_text(desc, desc_font, desc_w)
            key_h = KEYCAP_H if kind == "keycap" else len(key_lines) * _KEY_TEXT_LH
            content_h = max(key_h, len(desc_lines) * _DESC_LH)
            rect = pygame.Rect(inner_x, y, inner_w, content_h + 2 * _ROW_PAD)
            rows.append((rect, kind, key_lines, desc_lines))
            y = rect.bottom
        card = pygame.Rect(_CARD_X, top, _CARD_W, y + _CARD_PAD_Y - top)

        pygame.draw.rect(surface, colors.SURFACE, card, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, colors.LINE, card, 1, border_radius=_CARD_RADIUS)
        draw_eyebrow(surface, (inner_x, top + _CARD_PAD_Y), self._strings.howtoplay_controls)
        for rect, kind, key_lines, desc_lines in rows:
            if kind == "keycap":
                draw_keycap(
                    surface,
                    (inner_x, rect.centery - KEYCAP_H // 2),
                    key_lines[0],
                    min_w=_KEY_MIN_W,
                )
            else:
                self._draw_lines(
                    surface, key_lines, key_font, colors.ACCENT_LIGHT, inner_x, rect, _KEY_TEXT_LH
                )
            self._draw_lines(surface, desc_lines, desc_font, colors.TEXT_2, desc_x, rect, _DESC_LH)
        self._row_rects = [rect for rect, *_ in rows]
        return card

    @staticmethod
    def _draw_lines(
        surface: pygame.Surface,
        lines: list[str],
        font: pygame.font.Font,
        color: colors.RGB,
        x: int,
        row: pygame.Rect,
        line_h: int,
    ) -> None:
        """Draw *lines* at *x*, the block centred vertically in *row*."""
        y = row.centery - len(lines) * line_h // 2
        for line in lines:
            rendered = font.render(line, True, color)
            surface.blit(rendered, (x, y + (line_h - rendered.get_height()) // 2))
            y += line_h

    def _button_label(self) -> tuple[str, str]:
        """(label, keycap) of the footer button.

        Opened from the pause menu (no scene to start), the button goes back to it.
        """
        s = self._strings
        if self._back_scene is None:
            return s.howtoplay_back, "Esc"
        return s.howtoplay_start, s.howtoplay_start_key

    def _draw_footer(self, surface: pygame.Surface) -> None:
        s = self._strings
        label, key = self._button_label()
        w, h = button_size(label, key)
        start = draw_button(surface, (_RIGHT - w, _FOOT_BOTTOM - h), label, "primary", keycap=key)
        self._rects["start"] = start
        if self._esc_scene is None:
            return
        keycap = draw_keycap(surface, (_PAD, start.centery - KEYCAP_H // 2), "Esc")
        hint = get_font_px(_HINT_PX).render(s.howtoplay_back_to_menu, True, colors.TEXT_3)
        text = surface.blit(
            hint, (keycap.right + _HINT_GAP, start.centery - hint.get_height() // 2)
        )
        self._rects["esc"] = keycap.union(text)


def make_how_to_play(
    pm: ProfileManager,
    game_info: GameInfo,
    strings: Strings,
    back_scene: Scene,
    esc_scene: Scene | None = None,
    *,
    lesson: int | None = None,
) -> Scene:
    """Return HowToPlayScene unless the player has disabled intros in Options."""
    if pm.load().seen_intro:
        return back_scene
    return HowToPlayScene(
        game_info, strings, back_scene=back_scene, esc_scene=esc_scene, lesson=lesson
    )
