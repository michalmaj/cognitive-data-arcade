from __future__ import annotations

import pygame

from cognitive_data_arcade.data.lesson_catalogue import (
    LESSONS,
    MODULES,
    Lesson,
    lesson_label,
    row_of,
)
from cognitive_data_arcade.engine import audio, colors
from cognitive_data_arcade.engine.badges import (
    _MODULE_BADGES,
    load_badge_icon,
    module_complete,
)
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import Strings, get_strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.menu_model import (
    HINTBAR_H,
    ROW_INDENT,
    SIDEBAR_BOTTOM,
    SIDEBAR_W,
    TOPBAR_H,
    SidebarItem,
    clamp_row,
    first_row_of_module,
    jump_module,
    module_of_row,
    sidebar_layout,
    step_row,
)
from cognitive_data_arcade.ui.menu_model import (
    sidebar_item_at as item_at,
)
from cognitive_data_arcade.ui.widgets import (
    CHIP_H,
    KEYCAP_H,
    draw_button,
    draw_chevron,
    draw_chip,
    draw_eyebrow,
    draw_keycap,
    draw_mini_bar,
    keycap_size,
    wrap_text,
)

# ── Layout ──────────────────────────────────────────────────────────────────
_W, _H = 1024, 768
_SIDEBAR_H = SIDEBAR_BOTTOM - TOPBAR_H  # 668

_BRAND_X = 24
_CHIPS_RIGHT = _W - 24  # 1000
_CHIP_GAP = 10
_CHIP_PAD = 12
_CHIP_INNER = 8
_PROGRESS_BAR_W = 70
_SUBTITLE_CLEARANCE = 16

_PANEL_X = 388
_PANEL_W = 588
_PANEL_TOP = 96
_BANNER_H = 44
_DESC_W = 560
_DESC_LINE_H = 26
_TAG_PAD_X, _TAG_PAD_Y = 9, 3

_HINT_X = 20

_CIRCLE_X = 18  # left edge of the 26 px module number circle
_CIRCLE_D = 26
_HEADER_TEXT_X = _CIRCLE_X + _CIRCLE_D + 12  # 56
_ROW_NAME_X = 92
_MARK_X = 316  # chevrons, done ticks and type dots
_MODULE_BAR_W = 60

_TYPE_COLORS: dict[str, tuple[int, int, int]] = {
    "arcade": colors.ACCENT_LIGHT,
    "lab": colors.LAB,
    "puzzle": colors.PUZZLE,
}


def _valid_module(idx: object) -> int | None:
    """*idx* when it is a real module index (stale profile values give None)."""
    if isinstance(idx, int) and not isinstance(idx, bool) and 0 <= idx < len(MODULES):
        return idx
    return None


# Compatibility alias: (internal lesson number, name) in course order. Many per-game
# tests import it; production code uses data/lesson_catalogue.py.
_LESSONS = [(lesson.num, lesson.name) for lesson in LESSONS]


class LessonMenuScene(Scene):
    def __init__(
        self, profile_manager: ProfileManager, strings: Strings, selected: int | None = None
    ) -> None:
        self._pm = profile_manager
        self._strings = strings
        profile = self._pm.load()
        if selected is None:
            selected = row_of(profile.last_lesson_num) or 0
        self._selected: int = clamp_row(selected)
        self._completed: set[int] = set(profile.completed_lessons)
        self._mouse_pos: tuple[int, int] | None = None
        self._hovered: SidebarItem | None = None
        self._layout: list[SidebarItem] = sidebar_layout(self.expanded_module)
        self._next: Scene | None = None
        self._done = False
        self._play_btn_rect: pygame.Rect | None = None
        self._teoria_btn_rect: pygame.Rect | None = None
        self._banner_rect: pygame.Rect | None = None
        self._banner_module: int | None = None
        self._topbar_rects: dict[str, pygame.Rect] = {}
        self._panel_rects: dict[str, pygame.Rect] = {}
        self._hint_rects: list[pygame.Rect] = []

        audio.play_music("menu")
        pygame.font.init()
        self._font_brand = get_font_px(22, "semibold")
        self._font_subtitle = get_font_px(14)
        self._font_chip = get_font_px(13)
        self._font_header_name = get_font_px(15, "medium")
        self._font_header_num = get_font_px(13, "medium")
        self._font_caption = get_font_px(12)
        self._font_row_num = get_font_px(13)
        self._font_row_name = get_font_px(15)
        self._font_tick = get_font_px(14)
        self._font_run = get_font_px(13)
        self._font_banner = get_font_px(14)
        self._font_banner_title = get_font_px(14, "medium")
        self._font_title = get_font_px(36, "semibold")
        self._font_tag = get_font_px(13)
        self._font_desc = get_font_px(17)
        self._font_hint = get_font_px(13)

    @property
    def expanded_module(self) -> int:
        """The module whose lessons are listed: the one holding the selected row."""
        return module_of_row(self._selected)

    def _select(self, row: int, *, sound: bool = False) -> None:
        """Select *row*, rebuild the sidebar and re-resolve hover under the last mouse pos."""
        if row == self._selected:
            return
        self._selected = row
        self._layout = sidebar_layout(self.expanded_module)
        self._hovered = item_at(self._layout, self._mouse_pos) if self._mouse_pos else None
        if sound:
            audio.play_sfx("navigate")

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self._handle_key(event)
        elif event.type == pygame.MOUSEMOTION:
            self._mouse_pos = event.pos
            self._hovered = item_at(self._layout, event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_mouse_click(event)

    def _handle_key(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_ESCAPE:
            self._done = True
        elif event.key == pygame.K_UP:
            self._select(step_row(self._selected, -1), sound=True)
        elif event.key == pygame.K_DOWN:
            self._select(step_row(self._selected, +1), sound=True)
        elif event.key == pygame.K_LEFT:
            self._select(jump_module(self._selected, -1, self._completed), sound=True)
        elif event.key == pygame.K_RIGHT:
            self._select(jump_module(self._selected, +1, self._completed), sound=True)
        elif event.key == pygame.K_RETURN:
            self._launch_selected_game()
        elif event.key == pygame.K_t:
            self._open_theory()
        elif event.key == pygame.K_p:
            from cognitive_data_arcade.ui.profile_screen import ProfileScene

            back = LessonMenuScene(self._pm, self._strings, self._selected)
            self._next = ProfileScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_l:
            new_lang = "en" if self._strings.language == "pl" else "pl"
            self._pm.set_language(new_lang)
            self._strings = get_strings(new_lang)
        elif event.key == pygame.K_a:
            from cognitive_data_arcade.ui.session_picker import SessionPickerScene

            sessions_dir = self._pm.paths.generated_data_dir / "reaction_time"
            self._next = SessionPickerScene(sessions_dir, self._strings, self._pm)
            self._done = True
        elif event.key == pygame.K_o:
            from cognitive_data_arcade.ui.options_scene import OptionsScene

            back = LessonMenuScene(self._pm, self._strings, self._selected)
            self._next = OptionsScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_s:
            from cognitive_data_arcade.ui.syllabus_scene import SyllabusScene

            back = LessonMenuScene(self._pm, self._strings, self._selected)
            self._next = SyllabusScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_d:
            self._next = self._make_daily_challenge()
            self._done = True
        elif event.key == pygame.K_z:
            self._launch_stroop_picker()

    def _handle_mouse_click(self, event: pygame.event.Event) -> None:
        item = item_at(self._layout, event.pos)
        if item is not None:
            if item.kind == "lesson":
                self._select(item.index)
            elif item.kind == "header":
                if item.index != self.expanded_module:
                    self._select(first_row_of_module(item.index, self._completed))
            else:
                self._run_module(item.index)
            return
        x, y = event.pos
        if 0 <= x < SIDEBAR_W and TOPBAR_H <= y < SIDEBAR_BOTTOM:
            return  # a gap between sidebar items
        if self._play_btn_rect and self._play_btn_rect.collidepoint(x, y):
            audio.play_sfx("select")
            self._launch_selected_game()
        elif self._teoria_btn_rect and self._teoria_btn_rect.collidepoint(x, y):
            self._open_theory()
        elif (
            self._banner_rect
            and self._banner_module is not None
            and self._banner_rect.collidepoint(x, y)
        ):
            self._run_module(self._banner_module)

    def _run_module(self, module_idx: int) -> None:
        """Play the whole module in order: act intro (first time), then the runner."""
        from cognitive_data_arcade.ui.act_intro_scene import make_act_intro
        from cognitive_data_arcade.ui.module_runner_scene import ModuleRunnerScene

        self._pm.set_current_module(module_idx)
        runner = ModuleRunnerScene(module_idx, self._pm, self._strings)
        self._next = make_act_intro(self._pm, module_idx, self._strings, back_scene=runner)
        self._done = True

    def _open_theory(self) -> None:
        if not self._teoria_available():
            return
        from cognitive_data_arcade.ui.lesson_reader import LessonReaderScene

        lesson_num = LESSONS[self._selected].num
        back = LessonMenuScene(self._pm, self._strings, self._selected)
        self._next = LessonReaderScene(
            lesson_num,
            self._strings,
            back,
            play_factory=self._game_factory_for(lesson_num),
        )
        self._done = True

    def _launch_selected_game(self) -> None:
        from cognitive_data_arcade.ui.game_launcher import game_factory_for_with_back

        audio.play_sfx("select")
        lesson_num = LESSONS[self._selected].num
        back = LessonMenuScene(self._pm, self._strings, self._selected)
        scene = game_factory_for_with_back(lesson_num, self._pm, self._strings, back_scene=back)
        if scene is not None:
            self._next = scene
            self._done = True

    def _teoria_available(self) -> bool:
        from cognitive_data_arcade.engine.lesson_registry import lesson_available

        lesson_num = LESSONS[self._selected].num
        return lesson_available(lesson_num)

    def _game_factory_for(self, lesson_num: int):
        from cognitive_data_arcade.ui.game_launcher import game_factory_for

        return game_factory_for(lesson_num, self._pm, self._strings)

    def _make_daily_challenge(self) -> Scene:
        from cognitive_data_arcade.engine.pause import GameInfo, PausableGame
        from cognitive_data_arcade.ui.daily_challenge_scene import DailyChallengeScene

        back = LessonMenuScene(self._pm, self._strings, self._selected)
        is_pl = self._strings.language == "pl"
        game_info = GameInfo(
            title=self._strings.daily_title,
            description_lines=[self._strings.daily_subtitle],
            key_bindings=[
                ("A/B/C/D", "wybierz odpowiedź" if is_pl else "select answer"),
                ("Enter", "potwierdź" if is_pl else "confirm"),
                ("Spacja", "dalej" if is_pl else "next"),
            ],
        )

        def _factory() -> Scene:
            return PausableGame(
                DailyChallengeScene(self._pm, self._strings, back),
                game_info,
                _factory,
                self._strings,
                self._pm,
            )

        return _factory()

    def _launch_stroop_picker(self) -> None:
        from cognitive_data_arcade.ui.stroop_session_picker import (
            StroopSessionPickerScene,
        )

        sessions_dir = self._pm.paths.generated_data_dir / "stroop"
        self._next = StroopSessionPickerScene(sessions_dir, self._strings, self._pm)
        self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        self._draw_topbar(surface)
        self._draw_sidebar(surface)
        self._draw_panel(surface)
        self._draw_hintbar(surface)

    def _draw_topbar(self, surface: pygame.Surface) -> None:
        pygame.draw.line(surface, colors.LINE, (0, TOPBAR_H - 1), (_W, TOPBAR_H - 1))
        rects: dict[str, pygame.Rect] = {}
        profile = self._pm.load()
        chip_y = (TOPBAR_H - CHIP_H) // 2

        # Chips, right to left: language, progress, streak.
        right = _CHIPS_RIGHT
        lang_text = self._font_chip.render(self._strings.menu_lang_badge, True, colors.TEXT_2)
        key_w = keycap_size("L")[0]
        lang_w = 2 * _CHIP_PAD + lang_text.get_width() + _CHIP_INNER + key_w
        rects["lang"] = pygame.Rect(right - lang_w, chip_y, lang_w, CHIP_H)
        draw_chip(surface, rects["lang"])
        cx = rects["lang"].left + _CHIP_PAD
        surface.blit(lang_text, (cx, rects["lang"].centery - lang_text.get_height() // 2))
        draw_keycap(
            surface,
            (cx + lang_text.get_width() + _CHIP_INNER, rects["lang"].centery - KEYCAP_H // 2),
            "L",
        )
        right = rects["lang"].left - _CHIP_GAP

        done = len(self._completed)
        prog_text = self._font_chip.render(f"{done} / {len(LESSONS)}", True, colors.TEXT_2)
        prog_w = 2 * _CHIP_PAD + prog_text.get_width() + _CHIP_INNER + _PROGRESS_BAR_W
        rects["progress"] = pygame.Rect(right - prog_w, chip_y, prog_w, CHIP_H)
        draw_chip(surface, rects["progress"])
        cx = rects["progress"].left + _CHIP_PAD
        cy = rects["progress"].centery
        surface.blit(prog_text, (cx, cy - prog_text.get_height() // 2))
        bar = pygame.Rect(cx + prog_text.get_width() + _CHIP_INNER, cy - 3, _PROGRESS_BAR_W, 6)
        draw_mini_bar(surface, bar, done / len(LESSONS))
        right = rects["progress"].left - _CHIP_GAP

        streak = profile.streak_days
        if isinstance(streak, int) and streak > 0:
            label = (
                self._strings.menu_streak_one
                if streak == 1
                else self._strings.menu_streak_many.format(n=streak)
            )
            streak_text = self._font_chip.render(label, True, colors.TEXT_2)
            streak_w = 2 * _CHIP_PAD + 8 + _CHIP_INNER + streak_text.get_width()
            rects["streak"] = pygame.Rect(right - streak_w, chip_y, streak_w, CHIP_H)
            draw_chip(surface, rects["streak"])
            cx = rects["streak"].left + _CHIP_PAD
            cy = rects["streak"].centery
            pygame.draw.circle(surface, colors.PUZZLE, (cx + 4, cy), 4)
            surface.blit(streak_text, (cx + 8 + _CHIP_INNER, cy - streak_text.get_height() // 2))
            right = rects["streak"].left - _CHIP_GAP

        # Brand and subtitle, left; the subtitle gives way to the chips.
        leftmost_chip = right + _CHIP_GAP
        brand = self._font_brand.render("Cognitive Data Arcade", True, colors.TEXT)
        rects["brand"] = surface.blit(brand, (_BRAND_X, (TOPBAR_H - brand.get_height()) // 2))
        sub_x = rects["brand"].right + 12
        sub_max = max(0, leftmost_chip - _SUBTITLE_CLEARANCE - sub_x)
        sub_text = fit_text(self._font_subtitle, self._strings.menu_topbar_subtitle, sub_max)
        sub = self._font_subtitle.render(sub_text, True, colors.TEXT_3)
        rects["subtitle"] = surface.blit(sub, (sub_x, (TOPBAR_H - sub.get_height()) // 2 + 2))
        self._topbar_rects = rects

    # ── Sidebar ─────────────────────────────────────────────────────────────

    def _draw_sidebar(self, surface: pygame.Surface) -> None:
        expanded = self.expanded_module
        for item in self._layout:
            if item.kind == "header":
                self._draw_module_header(surface, item, expanded)
            elif item.kind == "lesson":
                self._draw_lesson_row(surface, item)
            else:
                self._draw_run_button(surface, item)
        pygame.draw.line(
            surface, colors.LINE, (SIDEBAR_W, TOPBAR_H), (SIDEBAR_W, SIDEBAR_BOTTOM - 1)
        )

    def _draw_module_header(
        self, surface: pygame.Surface, item: SidebarItem, expanded: int
    ) -> None:
        rect = item.rect
        module = MODULES[item.index]
        is_open = item.index == expanded
        if item == self._hovered:
            pygame.draw.rect(surface, colors.SURFACE, rect)
        pygame.draw.line(
            surface, colors.LINE, (rect.left, rect.bottom - 1), (rect.right - 1, rect.bottom - 1)
        )

        cy = rect.centery
        icon = (
            load_badge_icon(_MODULE_BADGES[item.index], size=_CIRCLE_D)
            if module_complete(item.index, self._completed)
            else None
        )
        if icon is not None:
            surface.blit(icon, (_CIRCLE_X, cy - _CIRCLE_D // 2))
        else:
            fill, fg = (
                (colors.ACCENT, colors.TEXT) if is_open else (colors.SURFACE_2, colors.TEXT_2)
            )
            centre = (_CIRCLE_X + _CIRCLE_D // 2, cy)
            pygame.draw.circle(surface, fill, centre, _CIRCLE_D // 2)
            num = self._font_header_num.render(str(item.index + 1), True, fg)
            surface.blit(num, num.get_rect(center=centre))

        lang = self._strings.language
        name = self._font_header_name.render(module.name(lang), True, colors.TEXT)
        done, total = self._module_progress(item.index)
        caption = self._font_caption.render(self._module_caption(item.index), True, colors.TEXT_3)
        block_h = name.get_height() + 2 + caption.get_height()
        name_y = cy - block_h // 2
        surface.blit(name, (_HEADER_TEXT_X, name_y))
        cap_y = name_y + name.get_height() + 2
        surface.blit(caption, (_HEADER_TEXT_X, cap_y))
        bar = pygame.Rect(
            _HEADER_TEXT_X + caption.get_width() + 8,
            cap_y + caption.get_height() // 2 - 3,
            _MODULE_BAR_W,
            6,
        )
        draw_mini_bar(surface, bar, done / total)

        draw_chevron(surface, (_MARK_X, cy), "down" if is_open else "right", colors.TEXT_3)

    def _module_progress(self, module_idx: int) -> tuple[int, int]:
        lessons = MODULES[module_idx].lessons
        return sum(1 for lesson in lessons if lesson.num in self._completed), len(lessons)

    def _module_caption(self, module_idx: int) -> str:
        """Header caption, e.g. "3 / 5 ukończone", shown on every module header."""
        done, total = self._module_progress(module_idx)
        return self._strings.menu_module_progress_fmt.format(done=done, total=total)

    def _draw_lesson_row(self, surface: pygame.Surface, item: SidebarItem) -> None:
        rect = item.rect
        lesson: Lesson = LESSONS[item.index]
        selected = item.index == self._selected
        if selected:
            pygame.draw.rect(surface, colors.ACCENT_BG, rect)
            pygame.draw.rect(surface, colors.ACCENT, (rect.left, rect.top, 3, rect.h))
        elif item == self._hovered:
            pygame.draw.rect(surface, colors.SURFACE, rect)

        cy = rect.centery
        num = self._font_row_num.render(lesson_label(lesson.num), True, colors.TEXT_3)
        surface.blit(num, (ROW_INDENT, cy - num.get_height() // 2))
        name_color = colors.TEXT if selected else colors.TEXT_2
        name = self._font_row_name.render(lesson.name, True, name_color)
        surface.blit(name, (_ROW_NAME_X, cy - name.get_height() // 2))

        if lesson.num in self._completed:
            tick = self._font_tick.render("✓", True, colors.DONE)
            surface.blit(tick, tick.get_rect(center=(_MARK_X, cy)))
        else:
            pygame.draw.circle(surface, _TYPE_COLORS[lesson.type], (_MARK_X, cy), 4)

    def _draw_run_button(self, surface: pygame.Surface, item: SidebarItem) -> None:
        rect = item.rect
        fill = colors.SURFACE_2 if item == self._hovered else colors.SURFACE
        pygame.draw.rect(surface, fill, rect, border_radius=8)
        pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=8)
        label = "▶ " + self._strings.menu_run_module_fmt.format(n=item.index + 1)
        text = self._font_run.render(label, True, colors.ACCENT_LIGHT)
        surface.blit(text, text.get_rect(center=rect.center))

    # ── Lesson panel ────────────────────────────────────────────────────────

    def _draw_panel(self, surface: pygame.Surface) -> None:
        lesson = LESSONS[self._selected]
        lang = self._strings.language
        rects: dict[str, pygame.Rect] = {}
        x0, y = _PANEL_X, _PANEL_TOP

        self._banner_module = _valid_module(self._pm.load().current_module_idx)
        self._banner_rect = None
        if self._banner_module is not None:
            self._banner_rect = self._draw_banner(surface, y, self._banner_module)
            rects["banner"] = self._banner_rect
            y = self._banner_rect.bottom + 32

        rects["eyebrow"] = draw_eyebrow(surface, (x0, y), MODULES[lesson.module_idx].title(lang))
        y = rects["eyebrow"].bottom + 8

        title_text = fit_text(self._font_title, lesson.name, _PANEL_W)
        title = self._font_title.render(title_text, True, colors.TEXT)
        rects["title"] = surface.blit(title, (x0, y))
        y = rects["title"].bottom + 10

        rects["tags"] = self._draw_tags(surface, (x0, y), lesson)
        y = rects["tags"].bottom + 16

        desc = " ".join(lesson.desc(lang).split())
        lines = wrap_text(desc, self._font_desc, _DESC_W)
        desc_w = 0
        for i, line in enumerate(lines):
            surf = self._font_desc.render(line, True, colors.TEXT_2)
            line_y = y + i * _DESC_LINE_H + (_DESC_LINE_H - surf.get_height()) // 2
            surface.blit(surf, (x0, line_y))
            desc_w = max(desc_w, surf.get_width())
        rects["desc"] = pygame.Rect(x0, y, desc_w, len(lines) * _DESC_LINE_H)
        y = rects["desc"].bottom + 26

        rects["play"] = draw_button(
            surface, (x0, y), self._strings.label_play_game, "primary", keycap="Enter"
        )
        rects["theory"] = draw_button(
            surface,
            (rects["play"].right + 12, y),
            self._strings.label_theory_lesson,
            "secondary" if self._teoria_available() else "disabled",
            keycap="T",
        )
        self._play_btn_rect = rects["play"]
        self._teoria_btn_rect = rects["theory"]
        self._panel_rects = rects

    def _draw_banner(self, surface: pygame.Surface, y: int, module_idx: int) -> pygame.Rect:
        """The "continue course" banner for the module the student is playing through."""
        rect = pygame.Rect(_PANEL_X, y, _PANEL_W, _BANNER_H)
        pygame.draw.rect(surface, colors.ACCENT_BG, rect, border_radius=10)
        pygame.draw.rect(surface, colors.ACCENT_BORDER, rect, 1, border_radius=10)
        label = self._font_banner.render(self._strings.menu_continue_label, True, colors.TEXT_2)
        surface.blit(label, (rect.left + 16, rect.centery - label.get_height() // 2))
        arrow = self._font_banner.render("▶", True, colors.ACCENT_LIGHT)
        arrow_x = rect.right - 16 - arrow.get_width()
        surface.blit(arrow, (arrow_x, rect.centery - arrow.get_height() // 2))
        title_x = rect.left + 16 + label.get_width() + 6
        title_text = fit_text(
            self._font_banner_title,
            MODULES[module_idx].title(self._strings.language),
            arrow_x - 12 - title_x,
        )
        title = self._font_banner_title.render(title_text, True, colors.TEXT)
        surface.blit(title, (title_x, rect.centery - title.get_height() // 2))
        return rect

    def _draw_tags(
        self, surface: pygame.Surface, pos: tuple[int, int], lesson: Lesson
    ) -> pygame.Rect:
        """Lesson number, type (with its colour dot) and, when done, the completed tag."""
        type_label = {
            "arcade": self._strings.menu_type_arcade,
            "lab": self._strings.menu_type_lab,
            "puzzle": self._strings.menu_type_puzzle,
        }[lesson.type]
        tags: list[tuple[str, tuple[int, int, int], tuple[int, int, int] | None]] = [
            (f"{self._strings.menu_lesson_prefix} {lesson_label(lesson.num)}", colors.TEXT_2, None),
            (type_label, colors.TEXT_2, _TYPE_COLORS[lesson.type]),
        ]
        if lesson.num in self._completed:
            tags.append((self._strings.menu_tag_done, colors.DONE, None))

        x, y = pos
        area = pygame.Rect(x, y, 0, 0)
        for text, color, dot in tags:
            surf = self._font_tag.render(text, True, color)
            dot_w = 8 + 6 if dot is not None else 0
            rect = pygame.Rect(
                x, y, 2 * _TAG_PAD_X + dot_w + surf.get_width(), surf.get_height() + 2 * _TAG_PAD_Y
            )
            pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=6)
            tx = rect.left + _TAG_PAD_X
            if dot is not None:
                pygame.draw.circle(surface, dot, (tx + 4, rect.centery), 4)
                tx += dot_w
            surface.blit(surf, (tx, rect.top + _TAG_PAD_Y))
            area = area.union(rect) if area.w else rect
            x = rect.right + 8
        return area

    # ── Hint bar ────────────────────────────────────────────────────────────

    def _draw_hintbar(self, surface: pygame.Surface) -> None:
        top = _H - HINTBAR_H
        pygame.draw.rect(surface, colors.CANVAS, (0, top, _W, HINTBAR_H))
        pygame.draw.line(surface, colors.LINE, (0, top), (_W, top))
        cy = top + HINTBAR_H // 2
        x = _HINT_X
        rects: list[pygame.Rect] = []
        for key, label in self._strings.menu_hintbar_items:
            cap = draw_keycap(surface, (x, cy - KEYCAP_H // 2), key)
            text = self._font_hint.render(label, True, colors.TEXT_3)
            text_rect = surface.blit(text, (cap.right + 6, cy - text.get_height() // 2))
            rects.append(cap.union(text_rect))
            x = text_rect.right + 18
        self._hint_rects = rects
