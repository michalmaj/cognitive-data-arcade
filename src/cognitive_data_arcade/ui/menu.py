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
from cognitive_data_arcade.engine.fonts import get_font, get_font_medium, get_font_px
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
    item_at,
    jump_module,
    module_of_row,
    sidebar_layout,
    step_row,
)
from cognitive_data_arcade.ui.widgets import draw_chevron, draw_mini_bar

# ── Layout ──────────────────────────────────────────────────────────────────
_W, _H = 1024, 768
_SIDEBAR_H = SIDEBAR_BOTTOM - TOPBAR_H  # 668
_PANEL_X = SIDEBAR_W + 1  # 341
_PANEL_W = _W - _PANEL_X  # 683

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

        audio.play_music("menu")
        pygame.font.init()
        self._font_topbar_title = get_font_medium(28)
        self._font_topbar_sub = get_font(16)
        self._font_header_name = get_font_px(15, "medium")
        self._font_header_num = get_font_px(13, "medium")
        self._font_caption = get_font_px(12)
        self._font_row_num = get_font_px(13)
        self._font_row_name = get_font_px(15)
        self._font_tick = get_font_px(14)
        self._font_run = get_font_px(13)
        self._font_panel_module = get_font(14)
        self._font_panel_badge = get_font(15)
        self._font_panel_title = get_font_medium(38)
        self._font_panel_desc = get_font(18)
        self._font_btn = get_font_medium(18)
        self._font_hintbar = get_font(14)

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

        title = self._font_topbar_title.render("Cognitive Data Arcade", True, colors.TEXT)
        ty = (TOPBAR_H - title.get_height()) // 2
        surface.blit(title, (28, ty))

        sub = self._font_topbar_sub.render(self._strings.menu_topbar_subtitle, True, colors.TEXT_3)
        surface.blit(sub, (28 + title.get_width() + 14, ty + 2))

        badge_txt = self._font_topbar_sub.render(self._strings.menu_lang_badge, True, colors.TEXT_3)
        bw = badge_txt.get_width() + 18
        bh = badge_txt.get_height() + 8
        bx = _W - bw - 20
        by = (TOPBAR_H - bh) // 2
        pygame.draw.rect(surface, colors.SURFACE, (bx, by, bw, bh), border_radius=4)
        pygame.draw.rect(surface, colors.LINE, (bx, by, bw, bh), 1, border_radius=4)
        surface.blit(badge_txt, (bx + 9, by + 4))

        done_count = len(self._completed)
        prog_txt = self._font_topbar_sub.render(
            f"{done_count} / {len(LESSONS)}", True, colors.DONE if done_count else colors.TEXT_3
        )
        px = bx - prog_txt.get_width() - 20
        py = (TOPBAR_H - prog_txt.get_height()) // 2
        surface.blit(prog_txt, (px, py))

        profile = self._pm.load()
        # Laid out right to left: language badge, progress, streak chip, continue hint.
        left_x = px
        if profile.streak_days > 0:
            streak_surf = self._font_topbar_sub.render(
                f"★ {profile.streak_days}d", True, colors.ACCENT_LIGHT
            )
            left_x = px - streak_surf.get_width() - 16
            surface.blit(streak_surf, (left_x, (TOPBAR_H - streak_surf.get_height()) // 2))

        midx = profile.current_module_idx
        if isinstance(midx, int) and 0 <= midx < len(MODULES):
            lang = self._strings.language
            mname = MODULES[midx].title(lang)
            hint_txt = f"Kontynuuj: {mname}" if lang == "pl" else f"Continue: {mname}"
            hint_surf = self._font_topbar_sub.render(hint_txt, True, colors.ACCENT)
            surface.blit(hint_surf, (left_x - hint_surf.get_width() - 24, py))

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
        done = sum(1 for lesson in module.lessons if lesson.num in self._completed)
        total = len(module.lessons)
        if is_open:
            caption_text = self._strings.menu_module_progress_fmt.format(done=done, total=total)
        else:
            caption_text = f"{done} / {total}"
        caption = self._font_caption.render(caption_text, True, colors.TEXT_3)
        block_h = name.get_height() + 2 + caption.get_height()
        name_y = cy - block_h // 2
        surface.blit(name, (_HEADER_TEXT_X, name_y))
        cap_y = name_y + name.get_height() + 2
        surface.blit(caption, (_HEADER_TEXT_X, cap_y))
        if is_open:
            bar = pygame.Rect(
                _HEADER_TEXT_X + caption.get_width() + 8,
                cap_y + caption.get_height() // 2 - 3,
                _MODULE_BAR_W,
                6,
            )
            draw_mini_bar(surface, bar, done / total)

        draw_chevron(surface, (_MARK_X, cy), "down" if is_open else "right", colors.TEXT_3)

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

    # ── Panel (rewritten in Task 6) ─────────────────────────────────────────

    def _draw_panel(self, surface: pygame.Surface) -> None:
        lesson = LESSONS[self._selected]
        lang = self._strings.language

        x0 = _PANEL_X + 36
        y = TOPBAR_H + max(20, (_SIDEBAR_H - 200) // 2)

        mod_label = MODULES[lesson.module_idx].title(lang)
        mod_surf = self._font_panel_module.render(mod_label, True, colors.TEXT_3)
        surface.blit(mod_surf, (x0, y))
        y += mod_surf.get_height() + 10

        badge = f"{self._strings.menu_lesson_prefix} {lesson_label(lesson.num)}"
        bl_surf = self._font_panel_badge.render(badge, True, colors.TEXT_3)
        bw = bl_surf.get_width() + 18
        bh = bl_surf.get_height() + 8
        pygame.draw.rect(surface, colors.SURFACE, (x0, y, bw, bh), border_radius=4)
        pygame.draw.rect(surface, colors.LINE, (x0, y, bw, bh), 1, border_radius=4)
        surface.blit(bl_surf, (x0 + 9, y + 4))
        y += bh + 16

        title_surf = self._font_panel_title.render(lesson.name, True, colors.TEXT)
        surface.blit(title_surf, (x0, y))
        y += title_surf.get_height() + 14

        for line in lesson.desc(lang).split("\n"):
            line_surf = self._font_panel_desc.render(line, True, colors.TEXT_2)
            surface.blit(line_surf, (x0, y))
            y += line_surf.get_height() + 3
        y += 14

        self._play_btn_rect = self._draw_panel_button(
            surface, x0, y, self._strings.label_play_game, primary=True
        )
        self._teoria_btn_rect = self._draw_panel_button(
            surface,
            x0 + self._play_btn_rect.width + 10,
            y,
            self._strings.label_theory_lesson,
            primary=False,
            disabled=not self._teoria_available(),
        )

    def _draw_panel_button(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        label: str,
        primary: bool,
        disabled: bool = False,
    ) -> pygame.Rect:
        if disabled:
            txt_color = colors.TEXT_3
        else:
            txt_color = colors.TEXT if primary else colors.ACCENT_LIGHT
        txt = self._font_btn.render(label, True, txt_color)
        rect = pygame.Rect(x, y, txt.get_width() + 44, 40)
        bg = colors.ACCENT if primary and not disabled else colors.SURFACE
        pygame.draw.rect(surface, bg, rect, border_radius=6)
        if not primary:
            pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=6)
        surface.blit(txt, (x + 22, y + (rect.h - txt.get_height()) // 2))
        return rect

    def _draw_hintbar(self, surface: pygame.Surface) -> None:
        by = _H - HINTBAR_H
        pygame.draw.line(surface, colors.LINE, (0, by), (_W, by))
        x = 20
        for item in self._strings.menu_hintbar_items:
            surf = self._font_hintbar.render(item, True, colors.TEXT_3)
            surface.blit(surf, (x, by + (HINTBAR_H - surf.get_height()) // 2))
            x += surf.get_width() + 20
