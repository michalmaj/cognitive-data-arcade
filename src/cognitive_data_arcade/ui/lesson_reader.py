"""The lesson reader: theory, notes and tasks shown one slide at a time.

Layout: a 64 px top bar ("Esc Menu", the lesson title, section tabs with slide counts
and a Contents button), a 3 px progress bar, a 660 px reading column (tasks get a
card), and a 72 px footer with Back / Next (and Play) buttons around the section's
dots. Rects of the clickable parts and of what was drawn are kept in ``_rects``.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable

import pygame

from cognitive_data_arcade.data.lesson_catalogue import lesson_by_num, lesson_label
from cognitive_data_arcade.engine import audio, colors, display
from cognitive_data_arcade.engine.colors import (
    DIM as _DIM,
)
from cognitive_data_arcade.engine.colors import (
    ORANGE as _ORANGE,
)
from cognitive_data_arcade.engine.colors import (
    WHITE as _WHITE,
)
from cognitive_data_arcade.engine.fonts import fit_text, get_font, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    button_size,
    draw_button,
    draw_eyebrow,
    draw_hamburger,
    draw_keycap,
    keycap_size,
    wrap_text,
)

_SECTIONS = ("theory", "notes", "tasks")
_W = 1024

# Top bar
_TOP_H = 64
_TOP_MID = _TOP_H // 2
_EDGE = 24
_TOP_PX = 14
_TITLE_PX = 16
_GAP = 8
_TITLE_MARGIN = 24
_SEG_PAD = 3
_SEG_PAD_Y, _SEG_PAD_X = 6, 14
_SEG_GAP = 2
_SEG_RADIUS = 9
_SEG_INNER_RADIUS = 7
_SEG_COUNT_GAP = 4
_SEG_COUNT_PX = 13
_BTN_PAD_Y, _BTN_PAD_X = 7, 11
_BTN_RADIUS = 9
_HAMBURGER_W, _HAMBURGER_H = 14, 10
_HAMBURGER_GAP = 6
_TABS_TO_CONTENTS = 10
_PROGRESS_H = 3

# Reading column
_COL_X, _COL_W = 182, 660
_TOP_NORMAL, _TOP_TIGHT = 163, 99
_FOOT_TOP = 696
_FIT_BOTTOM = _FOOT_TOP - 16
_EYEBROW_PX = 12
_EYEBROW_GAP = 16
_TEXT_PX, _TASK_PX, _SMALL_PX = 20, 19, 18
_LINE_H = {_TEXT_PX: 33, _TASK_PX: 31, _SMALL_PX: 30}
_CARD_PAD_Y, _CARD_PAD_X = 22, 26
_CARD_EYEBROW_GAP = 12
_CARD_RADIUS = 12

# Footer
_FOOT_MID = _FOOT_TOP + (768 - _FOOT_TOP) // 2
_PLAY_GAP = 12
_DOT, _PILL_W, _DOT_GAP = 7, 18, 6
_MAX_DOTS = 12
_COUNTER_PX = 13

# Table of contents (restyled in its own step)
_LEFT = 40
_DIVIDER_Y = 58
_TOC_PANEL_W = 330
_TOC_SECTION_H = 40
_TOC_ITEM_H = 32
_TOC_PAD = 14
_TOC_PANEL_BG = (14, 14, 38, 235)
_TOC_HOVER_BG = (40, 40, 80)
_TOC_ACTIVE_BG = (55, 40, 100)
_TOC_TEXT_INDENT = 22  # space for "  · " prefix in pixels


def _load_content(lesson_num: int, lang: str) -> list[tuple[str, str]]:
    try:
        mod = importlib.import_module(f"cognitive_data_arcade.lessons.lesson_{lesson_num:02d}")
    except ImportError:
        return []
    data = getattr(mod, "CONTENT", {})
    lang_data = data.get(lang) or data.get("pl") or {}
    slides: list[tuple[str, str]] = []
    for section in _SECTIONS:
        for text in lang_data.get(section, []):
            slides.append((section, text))
    return slides


def _fit_text(font: pygame.font.Font, text: str, max_px: int) -> str:
    """Truncate *text* so that font.size(result)[0] <= max_px, adding '…' if needed."""
    text = text.replace("\n", " ")
    if font.size(text)[0] <= max_px:
        return text
    while text and font.size(text + "…")[0] > max_px:
        text = text[:-1]
    return text.rstrip() + "…"


class LessonReaderScene(Scene):
    def __init__(
        self,
        lesson_num: int,
        strings: Strings,
        back_scene: Scene | None,
        play_factory: Callable[[], Scene] | None = None,
    ) -> None:
        self._lesson_num = lesson_num
        self._strings = strings
        self._back = back_scene
        self._play_factory = play_factory
        self._done = False
        self._next: Scene | None = None
        self._slides = _load_content(lesson_num, strings.language)
        self._idx = 0
        self._font_toc = get_font(20)

        # TOC state
        self._toc_open = False
        self._toc_item_rects: list[tuple[int, pygame.Rect]] = []

        # What the last draw produced (the fixed chrome is laid out right away).
        self._rects: dict[str, pygame.Rect] = {}
        self._dot_rects: list[pygame.Rect] = []
        self._counter_text: str | None = None
        self._text_px = _TEXT_PX
        self._layout_cache: dict[tuple[str, bool], tuple[int, int]] = {}
        self._tab_rects: dict[str, pygame.Rect] = {}
        self._toc_btn_rect = pygame.Rect(0, 0, 0, 0)
        self._title_parts: tuple[str, str, int] = ("", "", 0)
        self._layout_chrome()

    # --- layout -------------------------------------------------------------

    def _section_label(self, section: str) -> str:
        return {
            "theory": self._strings.lesson_theory,
            "notes": self._strings.lesson_notes,
            "tasks": self._strings.lesson_tasks,
        }.get(section, section)

    def _section_count(self, section: str) -> int:
        return sum(1 for s, _ in self._slides if s == section)

    def _layout_chrome(self) -> None:
        """Place the top bar and footer controls; they never move between slides."""
        s = self._strings
        font = get_font_px(_TOP_PX)
        font_medium = get_font_px(_TOP_PX, "medium")
        font_count = get_font_px(_SEG_COUNT_PX)

        esc = pygame.Rect((_EDGE, _TOP_MID - KEYCAP_H // 2), keycap_size("Esc"))
        menu_w, menu_h = font.size(s.reader_menu)
        menu_text = pygame.Rect(esc.right + _GAP, _TOP_MID - menu_h // 2, menu_w, menu_h)
        self._rects["menu"] = esc.union(menu_text)

        contents_w = (
            2 * _BTN_PAD_X + _HAMBURGER_W + _HAMBURGER_GAP + font.size(s.reader_contents)[0]
        )
        contents_h = 2 * _BTN_PAD_Y + font.get_height()
        self._toc_btn_rect = pygame.Rect(0, 0, contents_w, contents_h)
        self._toc_btn_rect.midright = (_W - _EDGE, _TOP_MID)
        self._rects["contents"] = self._toc_btn_rect

        seg_h = 2 * _SEG_PAD_Y + font.get_height()
        seg_widths = [
            2 * _SEG_PAD_X
            + font_medium.size(self._section_label(sec))[0]
            + _SEG_COUNT_GAP
            + font_count.size(str(self._section_count(sec)))[0]
            for sec in _SECTIONS
        ]
        tabs_w = 2 * _SEG_PAD + sum(seg_widths) + _SEG_GAP * (len(_SECTIONS) - 1)
        tabs = pygame.Rect(0, 0, tabs_w, seg_h + 2 * _SEG_PAD)
        tabs.midright = (self._toc_btn_rect.left - _TABS_TO_CONTENTS, _TOP_MID)
        self._rects["tabs"] = tabs
        x = tabs.left + _SEG_PAD
        for sec, seg_w in zip(_SECTIONS, seg_widths):
            self._tab_rects[sec] = pygame.Rect(x, tabs.top + _SEG_PAD, seg_w, seg_h)
            x += seg_w + _SEG_GAP

        self._layout_title(self._rects["menu"].right + _TITLE_MARGIN, tabs.left - _TITLE_MARGIN)

        back_w, back_h = button_size(s.reader_back, "←", keycap_first=True)
        self._rects["back"] = pygame.Rect(_EDGE, _FOOT_MID - back_h // 2, back_w, back_h)
        next_w, next_h = button_size(s.reader_next, "→")
        self._rects["next"] = pygame.Rect(
            _W - _EDGE - next_w, _FOOT_MID - next_h // 2, next_w, next_h
        )
        if self._play_factory is not None:
            play_w, play_h = button_size(s.label_play_game, "Enter")
            self._rects["play"] = pygame.Rect(
                self._rects["next"].left - _PLAY_GAP - play_w,
                _FOOT_MID - play_h // 2,
                play_w,
                play_h,
            )

    def _layout_title(self, left: int, right: int) -> None:
        """Centre "Lekcja 03  Name" on the screen, or in the gap left by the tabs."""
        lesson = lesson_by_num(self._lesson_num)
        prefix = f"{self._strings.menu_lesson_prefix} {lesson_label(self._lesson_num)}"
        name = lesson.name if lesson is not None else ""
        font_prefix = get_font_px(_TOP_PX)
        font_name = get_font_px(_TITLE_PX, "semibold")
        prefix_w = font_prefix.size(prefix)[0]
        total = prefix_w + _GAP + font_name.size(name)[0]
        x = _W // 2 - total // 2
        if x < left or x + total > right:
            name = fit_text(font_name, name, max(0, right - left - prefix_w - _GAP))
            total = prefix_w + _GAP + font_name.size(name)[0]
            x = (left + right) // 2 - total // 2
        h = max(font_prefix.get_height(), font_name.get_height())
        self._rects["title"] = pygame.Rect(x, _TOP_MID - h // 2, total, h)
        self._title_parts = (prefix, name, x)

    def _block_height(self, text: str, task: bool, px: int) -> int:
        font = get_font_px(px)
        eyebrow_h = get_font_px(_EYEBROW_PX, "medium").get_height()
        if task:
            lines = wrap_text(text, font, _COL_W - 2 * _CARD_PAD_X)
            return 2 * _CARD_PAD_Y + eyebrow_h + _CARD_EYEBROW_GAP + len(lines) * _LINE_H[px]
        lines = wrap_text(text, font, _COL_W)
        return eyebrow_h + _EYEBROW_GAP + len(lines) * _LINE_H[px]

    def _slide_layout(self, text: str, task: bool) -> tuple[int, int]:
        """(top y, text px): less top padding first, then 18 px, if the slide is long."""
        key = (text, task)
        if key not in self._layout_cache:
            px = _TASK_PX if task else _TEXT_PX
            layout = (_TOP_TIGHT, _SMALL_PX)
            for top in (_TOP_NORMAL, _TOP_TIGHT):
                if top + self._block_height(text, task, px) <= _FIT_BOTTOM:
                    layout = (top, px)
                    break
            self._layout_cache[key] = layout
        return self._layout_cache[key]

    def _position(self) -> tuple[str, int, int]:
        """(section, position inside the section from 1, slides in the section)."""
        section = self._slides[self._idx][0]
        names = [s for s, _ in self._slides]
        return section, names[: self._idx + 1].count(section), names.count(section)

    def _eyebrow_text(self) -> str:
        section, pos, total = self._position()
        if section == "tasks":
            return self._strings.reader_task_fmt.format(pos=pos, total=total)
        return self._strings.reader_position_fmt.format(
            section=self._section_label(section), pos=pos, total=total
        )

    # --- navigation ---------------------------------------------------------

    def _jump_to_section(self, section: str) -> None:
        for i, (s, _) in enumerate(self._slides):
            if s == section:
                if self._slides[self._idx][0] != section:
                    audio.play_sfx("navigate")
                self._idx = i
                return

    def _step(self, delta: int) -> None:
        prev = self._slides[self._idx][0]
        self._idx = (self._idx + delta) % len(self._slides)
        if self._slides[self._idx][0] != prev:
            audio.play_sfx("navigate")

    def handle_event(self, event: pygame.event.Event) -> None:
        if not self._slides:
            self._done = True
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_click(event.pos)
            return

        if event.type != pygame.KEYDOWN:
            return
        key = event.key

        if key == pygame.K_t:
            self._toc_open = not self._toc_open
            return

        if key == pygame.K_ESCAPE:
            if self._toc_open:
                self._toc_open = False
                return
            self._next = self._back
            self._done = True
            return

        if self._toc_open:
            return

        if key == pygame.K_RETURN and self._play_factory is not None:
            self._next = self._play_factory()
            self._done = True
        elif key in (pygame.K_SPACE, pygame.K_RIGHT):
            self._step(1)
        elif key in (pygame.K_LEFT, pygame.K_BACKSPACE):
            self._step(-1)

    def _handle_click(self, pos: tuple[int, int]) -> None:
        """One action per click: the open contents, a control, else half-screen paging."""
        if self._toc_open:
            for slide_idx, rect in self._toc_item_rects:
                if rect.collidepoint(pos):
                    if slide_idx != self._idx:
                        audio.play_sfx("navigate")
                    self._idx = slide_idx
                    self._toc_open = False
                    return
            self._toc_open = False
            return

        if self._toc_btn_rect.collidepoint(pos):
            self._toc_open = True
            return
        if self._rects["menu"].collidepoint(pos):
            self._next = self._back
            self._done = True
            return
        for section, rect in self._tab_rects.items():
            if rect.collidepoint(pos):
                self._jump_to_section(section)
                return
        if self._rects["back"].collidepoint(pos):
            self._step(-1)
            return
        if self._rects["next"].collidepoint(pos):
            self._step(1)
            return
        play = self._rects.get("play")
        if play is not None and play.collidepoint(pos) and self._play_factory is not None:
            self._next = self._play_factory()
            self._done = True
            return
        self._step(1 if pos[0] >= display.CANVAS_SIZE[0] // 2 else -1)

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next if self._done else None

    # --- drawing ------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w, _h = surface.get_size()

        if not self._slides:
            return

        section, text = self._slides[self._idx]
        self._draw_top_bar(surface, section)
        self._draw_progress(surface)
        self._draw_slide(surface, section, text)
        self._draw_footer(surface)

        # TOC dropdown panel (drawn last — on top of everything)
        if self._toc_open:
            self._draw_toc_panel(surface, w)

    def _draw_top_bar(self, surface: pygame.Surface, section: str) -> None:
        s = self._strings
        font = get_font_px(_TOP_PX)
        pygame.draw.line(surface, colors.LINE, (0, _TOP_H - 1), (_W - 1, _TOP_H - 1))

        menu = self._rects["menu"]
        esc = draw_keycap(surface, (menu.left, _TOP_MID - KEYCAP_H // 2), "Esc")
        label = font.render(s.reader_menu, True, colors.TEXT_2)
        surface.blit(label, (esc.right + _GAP, _TOP_MID - label.get_height() // 2))

        prefix, name, x = self._title_parts
        prefix_surf = font.render(prefix, True, colors.TEXT_3)
        surface.blit(prefix_surf, (x, _TOP_MID - prefix_surf.get_height() // 2))
        name_surf = get_font_px(_TITLE_PX, "semibold").render(name, True, colors.TEXT)
        surface.blit(
            name_surf,
            (x + prefix_surf.get_width() + _GAP, _TOP_MID - name_surf.get_height() // 2),
        )

        self._draw_tabs(surface, section)
        self._draw_contents_button(surface)

    def _draw_tabs(self, surface: pygame.Surface, active: str) -> None:
        tabs = self._rects["tabs"]
        pygame.draw.rect(surface, colors.SURFACE, tabs, border_radius=_SEG_RADIUS)
        pygame.draw.rect(surface, colors.LINE, tabs, 1, border_radius=_SEG_RADIUS)
        font_count = get_font_px(_SEG_COUNT_PX)
        for section, rect in self._tab_rects.items():
            on = section == active
            if on:
                pygame.draw.rect(surface, colors.ACCENT, rect, border_radius=_SEG_INNER_RADIUS)
            font = get_font_px(_TOP_PX, "medium" if on else "regular")
            label = font.render(
                self._section_label(section), True, colors.TEXT if on else colors.TEXT_2
            )
            x = rect.left + _SEG_PAD_X
            surface.blit(label, (x, rect.centery - label.get_height() // 2))
            count = font_count.render(
                str(self._section_count(section)), True, colors.TEXT if on else colors.TEXT_3
            )
            x += label.get_width() + _SEG_COUNT_GAP
            surface.blit(count, (x, rect.centery - count.get_height() // 2))

    def _draw_contents_button(self, surface: pygame.Surface) -> None:
        btn = self._toc_btn_rect
        bg, border = (
            (colors.ACCENT_BG, colors.ACCENT_BORDER)
            if self._toc_open
            else (colors.SURFACE, colors.LINE)
        )
        pygame.draw.rect(surface, bg, btn, border_radius=_BTN_RADIUS)
        pygame.draw.rect(surface, border, btn, 1, border_radius=_BTN_RADIUS)
        icon = pygame.Rect(
            btn.left + _BTN_PAD_X, btn.centery - _HAMBURGER_H // 2, _HAMBURGER_W, _HAMBURGER_H
        )
        draw_hamburger(surface, icon, colors.TEXT_2)
        label = get_font_px(_TOP_PX).render(self._strings.reader_contents, True, colors.TEXT_2)
        surface.blit(label, (icon.right + _HAMBURGER_GAP, btn.centery - label.get_height() // 2))

    def _draw_progress(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, colors.SURFACE_2, (0, _TOP_H, _W, _PROGRESS_H))
        fill = pygame.Rect(0, _TOP_H, round(_W * (self._idx + 1) / len(self._slides)), _PROGRESS_H)
        pygame.draw.rect(surface, colors.ACCENT_LIGHT, fill)
        self._rects["progress"] = fill

    def _draw_slide(self, surface: pygame.Surface, section: str, text: str) -> None:
        task = section == "tasks"
        top, px = self._slide_layout(text, task)
        self._text_px = px
        font = get_font_px(px)
        line_h = _LINE_H[px]
        if task:
            lines = wrap_text(text, font, _COL_W - 2 * _CARD_PAD_X)
            eyebrow_h = get_font_px(_EYEBROW_PX, "medium").get_height()
            card_h = 2 * _CARD_PAD_Y + eyebrow_h + _CARD_EYEBROW_GAP + len(lines) * line_h
            card = pygame.Rect(_COL_X, top, _COL_W, card_h)
            pygame.draw.rect(surface, colors.ACCENT_BG, card, border_radius=_CARD_RADIUS)
            pygame.draw.rect(surface, colors.ACCENT_BORDER, card, 1, border_radius=_CARD_RADIUS)
            x = _COL_X + _CARD_PAD_X
            eyebrow = draw_eyebrow(
                surface, (x, top + _CARD_PAD_Y), self._eyebrow_text(), colors.ACCENT_LIGHT
            )
            y = eyebrow.bottom + _CARD_EYEBROW_GAP
            self._rects["text"] = card
        else:
            x = _COL_X
            eyebrow = draw_eyebrow(surface, (x, top), self._eyebrow_text())
            y = eyebrow.bottom + _EYEBROW_GAP
            lines = wrap_text(text, font, _COL_W)
            self._rects["text"] = pygame.Rect(_COL_X, y, _COL_W, len(lines) * line_h)
        self._rects["eyebrow"] = eyebrow
        for line in lines:
            if line:
                rendered = font.render(line, True, colors.READING)
                surface.blit(rendered, (x, y + (line_h - rendered.get_height()) // 2))
            y += line_h

    def _draw_footer(self, surface: pygame.Surface) -> None:
        s = self._strings
        pygame.draw.line(surface, colors.LINE, (0, _FOOT_TOP), (_W - 1, _FOOT_TOP))
        draw_button(
            surface, self._rects["back"].topleft, s.reader_back, "secondary", "←", keycap_first=True
        )
        draw_button(surface, self._rects["next"].topleft, s.reader_next, "primary", "→")
        if "play" in self._rects:
            draw_button(
                surface, self._rects["play"].topleft, s.label_play_game, "secondary", "Enter"
            )

        _section, pos, total = self._position()
        if total > _MAX_DOTS:
            self._dot_rects = []
            self._counter_text = f"{pos} / {total}"
            rendered = get_font_px(_COUNTER_PX).render(self._counter_text, True, colors.TEXT_3)
            self._rects["dots"] = surface.blit(
                rendered, rendered.get_rect(center=(_W // 2, _FOOT_MID))
            )
            return
        self._counter_text = None
        width = _PILL_W + (total - 1) * (_DOT + _DOT_GAP)
        x = _W // 2 - width // 2
        self._dot_rects = []
        for i in range(total):
            on = i == pos - 1
            dot = pygame.Rect(x, _FOOT_MID - _DOT // 2, _PILL_W if on else _DOT, _DOT)
            color = colors.ACCENT_LIGHT if on else colors.SURFACE_2
            pygame.draw.rect(surface, color, dot, border_radius=_DOT // 2)
            self._dot_rects.append(dot)
            x = dot.right + _DOT_GAP
        self._rects["dots"] = self._dot_rects[0].unionall(self._dot_rects[1:])

    def _draw_toc_panel(self, surface: pygame.Surface, w: int) -> None:
        panel_x = w - _TOC_PANEL_W - _LEFT
        item_y = _DIVIDER_Y + _TOC_PAD

        # Calculate total panel height
        total_h = _TOC_PAD
        for s in _SECTIONS:
            items = [i for i, (sec, _) in enumerate(self._slides) if sec == s]
            if items:
                total_h += _TOC_SECTION_H + len(items) * _TOC_ITEM_H
        total_h += _TOC_PAD

        panel_rect = pygame.Rect(
            panel_x - _TOC_PAD, _DIVIDER_Y, _TOC_PANEL_W + _TOC_PAD * 2, total_h
        )

        # Semi-transparent panel background
        panel_surf = pygame.Surface((panel_rect.w, panel_rect.h), pygame.SRCALPHA)
        panel_surf.fill(_TOC_PANEL_BG)
        surface.blit(panel_surf, (panel_rect.x, panel_rect.y))
        pygame.draw.rect(surface, _DIM, panel_rect, 1, border_radius=6)

        self._toc_item_rects = []
        mouse_pos = display.mouse_pos()

        # Max pixel width available for preview text (panel minus bullet indent and right pad)
        max_text_px = _TOC_PANEL_W - _TOC_TEXT_INDENT - _TOC_PAD

        for s in _SECTIONS:
            items = [(i, txt) for i, (sec, txt) in enumerate(self._slides) if sec == s]
            if not items:
                continue

            # Section heading
            sec_label = f"  {self._section_label(s)}  ({len(items)})"
            sec_surf = self._font_toc.render(sec_label, True, _ORANGE)
            surface.blit(sec_surf, (panel_x, item_y + 8))
            item_y += _TOC_SECTION_H

            for slide_idx, txt in items:
                item_rect = pygame.Rect(
                    panel_x - _TOC_PAD, item_y, _TOC_PANEL_W + _TOC_PAD, _TOC_ITEM_H
                )

                is_active = slide_idx == self._idx
                is_hovered = item_rect.collidepoint(mouse_pos)

                if is_active:
                    pygame.draw.rect(surface, _TOC_ACTIVE_BG, item_rect)
                elif is_hovered:
                    pygame.draw.rect(surface, _TOC_HOVER_BG, item_rect)

                color = _ORANGE if is_active else _WHITE
                preview = _fit_text(self._font_toc, txt, max_text_px)
                preview_surf = self._font_toc.render(f"  · {preview}", True, color)
                surface.blit(preview_surf, (panel_x, item_y + 6))
                self._toc_item_rects.append((slide_idx, item_rect))
                item_y += _TOC_ITEM_H
