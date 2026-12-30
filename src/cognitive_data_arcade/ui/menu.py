from __future__ import annotations

import pygame

from cognitive_data_arcade.data.act_content import ACT_INTROS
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
from cognitive_data_arcade.engine.scrollbar import ScrollBar
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.learning_goals import draw_goals
from cognitive_data_arcade.ui.menu_model import (
    ALL_MODULES,
    HINTBAR_H,
    ROW_INDENT,
    SIDEBAR_BOTTOM,
    SIDEBAR_W,
    STRIP_H,
    TOPBAR_H,
    TREE_H,
    TREE_TOP,
    Focus,
    TreeItem,
    centred_scroll,
    clamp_row,
    content_height,
    item_at,
    item_for,
    module_of_row,
    press_left,
    press_right,
    sanitize_expanded,
    screen_rect,
    scroll_to_show,
    step_focus,
    tree_items,
    visible_focus,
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
_GOALS_GAP = 32  # between the Play/Theory buttons and the learning goals
_TAG_PAD_X, _TAG_PAD_Y = 9, 3

_HINT_X = 20

_STRIP_X = 18  # "expand all" / "collapse all" text buttons under the top bar
_STRIP_GAP = 8
_STRIP_PAD_X, _STRIP_PAD_Y = 8, 4
_SCROLLBAR_X = SIDEBAR_W - 6  # 334
_SCROLLBAR_W = 4
_WHEEL_STEP = 40  # px per wheel notch, one lesson row

_EXPAND_ALL_KEYS = (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS)
_COLLAPSE_ALL_KEYS = (pygame.K_MINUS, pygame.K_KP_MINUS)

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
        self,
        profile_manager: ProfileManager,
        strings: Strings,
        selected: int | None = None,
        *,
        focus_module: int | None = None,
    ) -> None:
        self._pm = profile_manager
        self._strings = strings
        profile = self._pm.load()
        if selected is None:
            selected = row_of(profile.last_lesson_num) or 0
        row = clamp_row(selected)
        # Last focused lesson row: what menus rebuilt by other screens are given back.
        self._selected: int = row
        self._completed: set[int] = set(profile.completed_lessons)
        # A menu rebuilt by a screen opened from a focused module header keeps that focus.
        header = _valid_module(focus_module)
        self._expanded: frozenset[int] = self._initial_expanded(
            profile.menu_expanded_modules, row, header_focus=header is not None
        )
        self._focus = Focus("module", header) if header is not None else Focus("lesson", row)
        self._items: list[TreeItem] = tree_items(self._expanded)
        total = content_height(self._items)
        self._scrollbar = ScrollBar(
            total,
            TREE_H,
            _SCROLLBAR_X,
            TREE_TOP,
            TREE_H,
            width=_SCROLLBAR_W,
            track=colors.SURFACE_2,
            thumb=colors.ACCENT_BORDER,
        )
        focused = item_for(self._items, self._focus)  # visible: its module is expanded
        if focused is not None:
            self._scrollbar.scroll_to(centred_scroll(focused.top, focused.height, total))
        self._mouse_pos: tuple[int, int] | None = None
        self._hovered: TreeItem | None = None
        self._hovered_strip: str | None = None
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
        self._font_strip = get_font_px(13)
        self._font_header_name = get_font_px(15, "medium")
        self._font_header_num = get_font_px(13, "medium")
        self._font_caption = get_font_px(12)
        self._font_row_num = get_font_px(13)
        self._font_row_name = get_font_px(15)
        self._font_tick = get_font_px(14)
        self._font_banner = get_font_px(14)
        self._font_banner_title = get_font_px(14, "medium")
        self._font_title = get_font_px(36, "semibold")
        self._font_tag = get_font_px(13)
        self._font_desc = get_font_px(17)
        self._font_hint = get_font_px(13)
        self._strip_rects: dict[str, pygame.Rect] = self._layout_strip()

    # ── Tree state ──────────────────────────────────────────────────────────

    def _initial_expanded(
        self, stored: object, row: int, *, header_focus: bool = False
    ) -> frozenset[int]:
        """The saved expanded modules (sanitised), including *row*'s module if it is focused.

        Nothing saved yet: only *row*'s module, and nothing is written. When the lesson
        *row* is focused, a saved set that hides it gets its module added and saved, so
        the focus is visible; a focused header is always visible, so nothing changes.
        """
        module_idx = module_of_row(row)
        saved = sanitize_expanded(stored)
        if saved is None:
            return frozenset({module_idx})
        if not header_focus and module_idx not in saved:
            saved = saved | {module_idx}
            self._pm.set_menu_expanded(saved)
        return saved

    def _back_menu(self) -> LessonMenuScene:
        """A fresh copy of this menu for screens opened from it to return to."""
        header = self._focus.index if self._focus.kind == "module" else None
        return LessonMenuScene(self._pm, self._strings, self._selected, focus_module=header)

    def _item_rect(self, item: TreeItem) -> pygame.Rect:
        """Where *item* is on screen at the current scroll offset."""
        return screen_rect(item, self._scrollbar.scroll)

    def _focus_module(self) -> int:
        """The module the focus is in (the header itself, or the lesson's module)."""
        if self._focus.kind == "module":
            return self._focus.index
        return module_of_row(self._focus.index)

    def _refresh_hover(self) -> None:
        """Re-resolve what is under the last mouse position (after a scroll or relayout)."""
        pos = self._mouse_pos
        if pos is None:
            self._hovered = None
            self._hovered_strip = None
            return
        self._hovered = item_at(self._items, self._scrollbar.scroll, pos)
        self._hovered_strip = next(
            (key for key, rect in self._strip_rects.items() if rect.collidepoint(pos)), None
        )

    def _scroll_focus_into_view(self) -> None:
        item = item_for(self._items, self._focus)
        if item is not None:
            scroll = scroll_to_show(item.top, item.height, self._scrollbar.scroll)
            self._scrollbar.scroll_to(scroll)
        self._refresh_hover()

    def _set_focus(self, focus: Focus, *, sound: bool = False) -> None:
        """Focus *focus* (a lesson also becomes the selected row) and keep it in view."""
        if focus != self._focus:
            self._focus = focus
            if focus.kind == "lesson":
                self._selected = focus.index
            if sound:
                audio.play_sfx("navigate")
        self._scroll_focus_into_view()

    def _set_expanded(self, expanded: frozenset[int]) -> bool:
        """Expand exactly *expanded*, save it and keep the focus visible; False if unchanged."""
        if expanded == self._expanded:
            return False
        self._expanded = expanded
        self._items = tree_items(expanded)
        self._scrollbar.set_total(content_height(self._items))
        self._focus = visible_focus(self._focus, expanded)
        self._pm.set_menu_expanded(expanded)
        self._scroll_focus_into_view()
        return True

    def _apply_tree_move(self, focus: Focus, expanded: frozenset[int]) -> None:
        """Apply the result of → / ← (new expanded set first, then the new focus)."""
        changed = self._set_expanded(expanded)
        if focus != self._focus:
            self._set_focus(focus)
            changed = True
        if changed:
            audio.play_sfx("navigate")
        self._scroll_focus_into_view()  # even a no-op key brings a scrolled-away focus back

    def _key_set_expanded(self, expanded: frozenset[int]) -> None:
        """+ / −: expand or collapse everything; a no-op still shows the focus."""
        if self._set_expanded(expanded):
            audio.play_sfx("navigate")
        self._scroll_focus_into_view()

    def _strip_enabled(self, key: str) -> bool:
        """False when the strip button would change nothing."""
        if key == "expand_all":
            return self._expanded != ALL_MODULES
        return bool(self._expanded)

    def _layout_strip(self) -> dict[str, pygame.Rect]:
        """Rects of the "expand all" / "collapse all" buttons in the current language."""
        rects: dict[str, pygame.Rect] = {}
        x = _STRIP_X
        for key, label in self._strip_labels().items():
            w, h = self._font_strip.size(label)
            rect = pygame.Rect(x, 0, w + 2 * _STRIP_PAD_X, h + 2 * _STRIP_PAD_Y)
            rect.centery = TOPBAR_H + STRIP_H // 2
            rects[key] = rect
            x = rect.right + _STRIP_GAP
        return rects

    def _strip_labels(self) -> dict[str, str]:
        return {
            "expand_all": self._strings.menu_expand_all,
            "collapse_all": self._strings.menu_collapse_all,
        }

    # ── Events ──────────────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self._handle_key(event)
        elif event.type == pygame.MOUSEMOTION:
            self._mouse_pos = event.pos
            self._scrollbar.handle_mousemotion(event.pos, getattr(event, "buttons", (0, 0, 0)))
            self._refresh_hover()
        elif event.type == pygame.MOUSEWHEEL:
            if self._scrollbar.handle_wheel(-event.y * _WHEEL_STEP):
                self._refresh_hover()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_mouse_click(event)

    def _handle_key(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_ESCAPE:
            self._done = True
        elif event.key == pygame.K_UP:
            self._set_focus(step_focus(self._items, self._focus, -1), sound=True)
        elif event.key == pygame.K_DOWN:
            self._set_focus(step_focus(self._items, self._focus, +1), sound=True)
        elif event.key == pygame.K_RIGHT:
            self._apply_tree_move(*press_right(self._focus, self._expanded))
        elif event.key == pygame.K_LEFT:
            self._apply_tree_move(*press_left(self._focus, self._expanded))
        elif event.key in _EXPAND_ALL_KEYS:
            self._key_set_expanded(ALL_MODULES)
        elif event.key in _COLLAPSE_ALL_KEYS:
            self._key_set_expanded(frozenset())
        elif event.key == pygame.K_RETURN:
            self._activate_focus()
        elif event.key == pygame.K_t:
            if self._focus.kind == "lesson":
                self._open_theory()
        elif event.key == pygame.K_p:
            from cognitive_data_arcade.ui.profile_screen import ProfileScene

            back = self._back_menu()
            self._next = ProfileScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_l:
            new_lang = "en" if self._strings.language == "pl" else "pl"
            self._pm.set_language(new_lang)
            self._strings = get_strings(new_lang)
            self._strip_rects = self._layout_strip()
            self._refresh_hover()
        elif event.key == pygame.K_a:
            from cognitive_data_arcade.ui.session_picker import SessionPickerScene

            sessions_dir = self._pm.paths.generated_data_dir / "reaction_time"
            self._next = SessionPickerScene(sessions_dir, self._strings, self._pm)
            self._done = True
        elif event.key == pygame.K_o:
            from cognitive_data_arcade.ui.options_scene import OptionsScene

            back = self._back_menu()
            self._next = OptionsScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_s:
            from cognitive_data_arcade.ui.syllabus_scene import SyllabusScene

            back = self._back_menu()
            self._next = SyllabusScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_d:
            self._next = self._make_daily_challenge()
            self._done = True
        elif event.key == pygame.K_z:
            self._launch_stroop_picker()

    def _activate_focus(self) -> None:
        """Enter: a module plays the whole module in order, a lesson plays the lesson."""
        if self._focus.kind == "module":
            audio.play_sfx("select")
            self._run_module(self._focus.index)
        else:
            self._launch_selected_game()

    def _handle_mouse_click(self, event: pygame.event.Event) -> None:
        x, y = event.pos
        in_tree = 0 <= x < SIDEBAR_W and TREE_TOP <= y < SIDEBAR_BOTTOM
        if in_tree and self._scrollbar.handle_mousedown(event.pos):
            self._refresh_hover()
            return
        for key, rect in self._strip_rects.items():
            if rect.collidepoint(x, y):
                self._set_expanded(ALL_MODULES if key == "expand_all" else frozenset())
                return
        item = item_at(self._items, self._scrollbar.scroll, event.pos)
        if item is not None:
            self._set_focus(item.focus)
            if item.kind == "module":
                self._set_expanded(self._expanded ^ {item.index})
            return
        if 0 <= x < SIDEBAR_W and TOPBAR_H <= y < SIDEBAR_BOTTOM:
            return  # a gap in the strip, or empty space below the last tree item
        if self._play_btn_rect and self._play_btn_rect.collidepoint(x, y):
            self._activate_focus()  # the lesson's "Play", or the module card's button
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
        back = self._back_menu()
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
        back = self._back_menu()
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

        back = self._back_menu()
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
        self._draw_strip(surface)
        previous_clip = surface.get_clip()
        tree_area = pygame.Rect(0, TREE_TOP, SIDEBAR_W, TREE_H)
        surface.set_clip(tree_area.clip(previous_clip))
        for item in self._items:
            rect = self._item_rect(item)
            if not rect.colliderect(tree_area):
                continue
            if item.kind == "module":
                self._draw_module_header(surface, item, rect)
            else:
                self._draw_lesson_row(surface, item, rect)
        self._scrollbar.draw(surface)
        surface.set_clip(previous_clip)
        pygame.draw.line(
            surface, colors.LINE, (SIDEBAR_W, TOPBAR_H), (SIDEBAR_W, SIDEBAR_BOTTOM - 1)
        )

    def _draw_strip(self, surface: pygame.Surface) -> None:
        """The fixed "expand all" / "collapse all" strip under the top bar."""
        bottom = TOPBAR_H + STRIP_H - 1
        pygame.draw.line(surface, colors.LINE, (0, bottom), (SIDEBAR_W - 1, bottom))
        labels = self._strip_labels()
        for key, rect in self._strip_rects.items():
            enabled = self._strip_enabled(key)
            if enabled and key == self._hovered_strip:
                pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=6)
            color = colors.ACCENT_LIGHT if enabled else colors.TEXT_3
            text = self._font_strip.render(labels[key], True, color)
            surface.blit(text, text.get_rect(center=rect.center))

    def _draw_module_header(
        self, surface: pygame.Surface, item: TreeItem, rect: pygame.Rect
    ) -> None:
        module = MODULES[item.index]
        is_open = item.index in self._expanded
        if item.focus == self._focus:
            pygame.draw.rect(surface, colors.ACCENT_BG, rect)
            pygame.draw.rect(surface, colors.ACCENT, (rect.left, rect.top, 3, rect.h))
        elif item == self._hovered:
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
            current = item.index == self._focus_module()
            fill, fg = (
                (colors.ACCENT, colors.TEXT) if current else (colors.SURFACE_2, colors.TEXT_2)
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

    def _draw_lesson_row(self, surface: pygame.Surface, item: TreeItem, rect: pygame.Rect) -> None:
        lesson: Lesson = LESSONS[item.index]
        focused = item.focus == self._focus
        if focused:
            pygame.draw.rect(surface, colors.ACCENT_BG, rect)
            pygame.draw.rect(surface, colors.ACCENT, (rect.left, rect.top, 3, rect.h))
        elif item == self._hovered:
            pygame.draw.rect(surface, colors.SURFACE, rect)

        cy = rect.centery
        num = self._font_row_num.render(lesson_label(lesson.num), True, colors.TEXT_3)
        surface.blit(num, (ROW_INDENT, cy - num.get_height() // 2))
        name_color = colors.TEXT if focused else colors.TEXT_2
        name = self._font_row_name.render(lesson.name, True, name_color)
        surface.blit(name, (_ROW_NAME_X, cy - name.get_height() // 2))

        if lesson.num in self._completed:
            tick = self._font_tick.render("✓", True, colors.DONE)
            surface.blit(tick, tick.get_rect(center=(_MARK_X, cy)))
        else:
            pygame.draw.circle(surface, _TYPE_COLORS[lesson.type], (_MARK_X, cy), 4)

    # ── Panel ───────────────────────────────────────────────────────────────

    def _draw_panel(self, surface: pygame.Surface) -> None:
        """The lesson panel, or the module card when a module header is focused."""
        rects: dict[str, pygame.Rect] = {}
        y = self._draw_panel_banner(surface, rects)
        if self._focus.kind == "module":
            self._draw_module_card(surface, self._focus.index, y, rects)
        else:
            self._draw_lesson_panel(surface, y, rects)
        self._panel_rects = rects

    def _draw_panel_banner(self, surface: pygame.Surface, rects: dict[str, pygame.Rect]) -> int:
        """The "continue course" banner, when a module is in progress; returns the next y."""
        y = _PANEL_TOP
        self._banner_module = _valid_module(self._pm.load().current_module_idx)
        self._banner_rect = None
        if self._banner_module is not None:
            self._banner_rect = self._draw_banner(surface, y, self._banner_module)
            rects["banner"] = self._banner_rect
            y = self._banner_rect.bottom + 32
        return y

    def _draw_lesson_panel(
        self, surface: pygame.Surface, y: int, rects: dict[str, pygame.Rect]
    ) -> None:
        lesson = LESSONS[self._selected]
        lang = self._strings.language
        x0 = _PANEL_X

        rects["eyebrow"] = draw_eyebrow(surface, (x0, y), MODULES[lesson.module_idx].title(lang))
        y = rects["eyebrow"].bottom + 8
        rects["title"] = self._draw_title(surface, (x0, y), lesson.name)
        y = rects["title"].bottom + 10
        rects["tags"] = self._draw_tags(surface, (x0, y), lesson)
        y = rects["tags"].bottom + 16
        rects["desc"] = self._draw_description(surface, (x0, y), lesson.desc(lang))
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
        rects["goals"] = draw_goals(
            surface,
            (x0, rects["play"].bottom + _GOALS_GAP),
            _DESC_W,
            self._strings.goals_heading,
            lesson.goals(lang),
        )

    def _draw_module_card(
        self, surface: pygame.Surface, module_idx: int, y: int, rects: dict[str, pygame.Rect]
    ) -> None:
        """Module title, lesson count and progress, act description, "play the module"."""
        lang = self._strings.language
        act = ACT_INTROS[module_idx]
        x0 = _PANEL_X

        rects["eyebrow"] = draw_eyebrow(surface, (x0, y), MODULES[module_idx].title(lang))
        y = rects["eyebrow"].bottom + 8
        rects["title"] = self._draw_title(surface, (x0, y), act[f"short_title_{lang}"])
        y = rects["title"].bottom + 10
        rects["tags"] = self._draw_module_tags(surface, (x0, y), module_idx)
        y = rects["tags"].bottom + 16
        rects["desc"] = self._draw_description(surface, (x0, y), act[f"desc_{lang}"])
        y = rects["desc"].bottom + 26

        rects["play"] = draw_button(
            surface, (x0, y), self._strings.menu_play_module, "primary", keycap="Enter"
        )
        self._play_btn_rect = rects["play"]
        self._teoria_btn_rect = None

    def _draw_title(self, surface: pygame.Surface, pos: tuple[int, int], text: str) -> pygame.Rect:
        title = self._font_title.render(
            fit_text(self._font_title, text, _PANEL_W), True, colors.TEXT
        )
        return surface.blit(title, pos)

    def _draw_description(
        self, surface: pygame.Surface, pos: tuple[int, int], text: str
    ) -> pygame.Rect:
        """*text* with its line breaks dropped, re-wrapped to the panel description width."""
        x0, y = pos
        lines = wrap_text(" ".join(text.split()), self._font_desc, _DESC_W)
        desc_w = 0
        for i, line in enumerate(lines):
            surf = self._font_desc.render(line, True, colors.TEXT_2)
            line_y = y + i * _DESC_LINE_H + (_DESC_LINE_H - surf.get_height()) // 2
            surface.blit(surf, (x0, line_y))
            desc_w = max(desc_w, surf.get_width())
        return pygame.Rect(x0, y, desc_w, len(lines) * _DESC_LINE_H)

    def _lessons_label(self, n: int) -> str:
        """ "4 lekcje" / "5 lekcji" (Polish plural), "4 lessons"."""
        few = n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14)
        fmt = self._strings.menu_lessons_few_fmt if few else self._strings.menu_lessons_many_fmt
        return fmt.format(n=n)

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
            rect = self._draw_tag(surface, (x, y), text, color, dot=dot)
            area = area.union(rect) if area.w else rect
            x = rect.right + 8
        return area

    def _draw_module_tags(
        self, surface: pygame.Surface, pos: tuple[int, int], module_idx: int
    ) -> pygame.Rect:
        """Lesson count, then "3 / 6 ukończone" with its mini bar inside one tag."""
        done, total = self._module_progress(module_idx)
        count = self._draw_tag(surface, pos, self._lessons_label(total), colors.TEXT_2)
        progress = self._draw_tag(
            surface,
            (count.right + 8, pos[1]),
            self._module_caption(module_idx),
            colors.TEXT_2,
            bar_fraction=done / total,
        )
        return count.union(progress)

    def _draw_tag(
        self,
        surface: pygame.Surface,
        pos: tuple[int, int],
        text: str,
        color: tuple[int, int, int],
        *,
        dot: tuple[int, int, int] | None = None,
        bar_fraction: float | None = None,
    ) -> pygame.Rect:
        """One outlined tag: optional colour dot, the text, optional 60×6 mini bar."""
        surf = self._font_tag.render(text, True, color)
        dot_w = 8 + 6 if dot is not None else 0
        bar_w = 8 + _MODULE_BAR_W if bar_fraction is not None else 0
        rect = pygame.Rect(
            pos[0],
            pos[1],
            2 * _TAG_PAD_X + dot_w + surf.get_width() + bar_w,
            surf.get_height() + 2 * _TAG_PAD_Y,
        )
        pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=6)
        tx = rect.left + _TAG_PAD_X
        if dot is not None:
            pygame.draw.circle(surface, dot, (tx + 4, rect.centery), 4)
            tx += dot_w
        surface.blit(surf, (tx, rect.top + _TAG_PAD_Y))
        if bar_fraction is not None:
            bar = pygame.Rect(tx + surf.get_width() + 8, rect.centery - 3, _MODULE_BAR_W, 6)
            draw_mini_bar(surface, bar, bar_fraction)
        return rect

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
