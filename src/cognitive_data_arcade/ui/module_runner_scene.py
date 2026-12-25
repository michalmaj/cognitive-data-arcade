# src/cognitive_data_arcade/ui/module_runner_scene.py
from __future__ import annotations

from dataclasses import dataclass

import pygame

from cognitive_data_arcade.data.lesson_catalogue import MODULES, Lesson, lesson_label
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    KeyItem,
    button_size,
    draw_button,
    draw_eyebrow,
    draw_key_hints,
)

_W, _H = 1024, 768
_TOPBAR_H = 56
_HINTBAR_H = 40
_STEPPER_Y = 220  # stepper, card and mini bar sit centred between the bars
_CARD_W, _CARD_H = 560, 236
_CARD_Y = _STEPPER_Y + 52
_CARD_PAD = 24
_CARD_RADIUS = 12
_MINI_Y = _CARD_Y + _CARD_H + 32
_MINI_H = 24
_TYPE_COLORS: dict[str, colors.RGB] = {
    "arcade": colors.ACCENT_LIGHT,
    "lab": colors.LAB,
    "puzzle": colors.PUZZLE,
}


@dataclass(frozen=True)
class _Copy:
    menu: str
    step: str
    theory: str
    play: str
    hints: tuple[KeyItem, ...]


_COPY = {
    "pl": _Copy(
        menu="Menu",
        step="Krok {n} z {total}",
        theory="Teoria",
        play="Zagraj",
        hints=(
            ("←→", "poprzednia / następna"),
            ("Enter", "zagraj"),
            ("T", "teoria"),
            ("Esc", "menu"),
        ),
    ),
    "en": _Copy(
        menu="Menu",
        step="Step {n} of {total}",
        theory="Theory",
        play="Play",
        hints=(
            ("←→", "previous / next"),
            ("Enter", "play"),
            ("T", "theory"),
            ("Esc", "menu"),
        ),
    ),
}


def _module_lessons(module_idx: int) -> tuple[Lesson, ...]:
    """Return the catalogue lessons of the given module index (0-5)."""
    return MODULES[module_idx].lessons


class ModuleRunnerScene(Scene):
    def __init__(
        self,
        module_idx: int,
        pm: ProfileManager,
        strings: Strings,
        pending_quiz_lesson: int | None = None,
    ) -> None:
        self._module_idx = module_idx
        self._pm = pm
        from datetime import date

        pm.touch_streak(date.today())
        self._strings = strings
        self._lessons = _module_lessons(module_idx)
        profile = pm.load()
        self._completed: set[int] = set(profile.completed_lessons)
        self._current_step = self._find_current_step(self._completed)
        self._done = False
        self._next: Scene | None = None
        self._menu_rect: pygame.Rect | None = None
        self._zagraj_rect: pygame.Rect | None = None
        self._teoria_rect: pygame.Rect | None = None
        self._step_rects: list[pygame.Rect] = []
        self._mini_bar_rects: list[pygame.Rect] = []
        self._pending_quiz_lesson = pending_quiz_lesson
        if pending_quiz_lesson is None:
            self._refresh_and_check_complete()

    def _find_current_step(self, completed: set[int]) -> int:
        for i, lesson in enumerate(self._lessons):
            if lesson.num not in completed:
                return i
        return len(self._lessons) - 1

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_click(event.pos)
            return
        k = event.key
        if k == pygame.K_ESCAPE:
            self._back_to_menu()
        elif k in (pygame.K_RIGHT, pygame.K_DOWN):
            self._current_step = min(len(self._lessons) - 1, self._current_step + 1)
        elif k in (pygame.K_LEFT, pygame.K_UP):
            self._current_step = max(0, self._current_step - 1)
        elif k == pygame.K_RETURN:
            self._launch_game()
        elif k == pygame.K_t:
            self._launch_teoria()

    def _back_to_menu(self) -> None:
        from cognitive_data_arcade.ui.menu import LessonMenuScene

        self._next = LessonMenuScene(self._pm, self._strings)
        self._done = True

    def _copy(self) -> _Copy:
        return _COPY["pl" if self._strings.language == "pl" else "en"]

    def _handle_click(self, pos: tuple[int, int]) -> None:
        if self._menu_rect and self._menu_rect.collidepoint(pos):
            self._back_to_menu()
            return
        for i, rect in enumerate(self._step_rects):
            if rect.collidepoint(pos):
                self._current_step = i
                return
        for i, rect in enumerate(self._mini_bar_rects):
            if rect.collidepoint(pos):
                self._current_step = i
                return
        if self._zagraj_rect and self._zagraj_rect.collidepoint(pos):
            self._launch_game()
        elif self._teoria_rect and self._teoria_rect.collidepoint(pos):
            self._launch_teoria()

    @staticmethod
    def _step_label(lesson: Lesson) -> str:
        """Mini-bar label: the course number the menu shows (e.g. "05")."""
        return lesson_label(lesson.num)

    def _current_lesson(self) -> Lesson:
        return self._lessons[self._current_step]

    def _launch_game(self) -> None:
        from cognitive_data_arcade.ui.game_launcher import game_factory_for_with_back

        lesson_num = self._current_lesson().num
        back = ModuleRunnerScene(
            self._module_idx,
            self._pm,
            self._strings,
            pending_quiz_lesson=lesson_num,
        )
        scene = game_factory_for_with_back(lesson_num, self._pm, self._strings, back_scene=back)
        if scene is None:
            return
        self._next = scene
        self._done = True

    def _launch_teoria(self) -> None:
        from cognitive_data_arcade.ui.game_launcher import game_factory_for
        from cognitive_data_arcade.ui.lesson_reader import LessonReaderScene

        lesson_num = self._current_lesson().num
        back = ModuleRunnerScene(self._module_idx, self._pm, self._strings)
        self._next = LessonReaderScene(
            lesson_num,
            self._strings,
            back,
            play_factory=game_factory_for(lesson_num, self._pm, self._strings),
        )
        self._done = True

    def _refresh_and_check_complete(self) -> None:
        profile = self._pm.load()
        self._completed = set(profile.completed_lessons)
        self._current_step = self._find_current_step(self._completed)
        lesson_nums = {d.num for d in self._lessons}
        if lesson_nums.issubset(self._completed):
            self._pm.clear_current_module()
            try:
                from cognitive_data_arcade.ui.module_complete_scene import (
                    ModuleCompleteScene,
                )

                self._next = ModuleCompleteScene(self._module_idx, self._pm, self._strings)
                self._done = True
            except ImportError:
                pass

    def update(self, dt_ms: float = 0.0) -> None:
        if self._pending_quiz_lesson is not None:
            lesson_num = self._pending_quiz_lesson
            self._pending_quiz_lesson = None
            from cognitive_data_arcade.data.quiz_data import get_question

            profile = self._pm.load()
            if get_question(lesson_num) and f"L{lesson_num}" not in profile.quiz_results:
                from cognitive_data_arcade.ui.quiz_scene import QuizScene

                back = ModuleRunnerScene(self._module_idx, self._pm, self._strings)
                self._next = QuizScene(lesson_num, self._pm, self._strings, back_scene=back)
                self._done = True
            else:
                self._refresh_and_check_complete()

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        self._draw_topbar(surface)
        self._draw_stepper(surface)
        self._draw_lesson_card(surface)
        self._draw_mini_bar(surface)
        self._draw_hintbar(surface)

    def _draw_topbar(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _W, _TOPBAR_H))
        pygame.draw.line(surface, colors.LINE, (0, _TOPBAR_H), (_W, _TOPBAR_H))

        btn_y = (_TOPBAR_H - BUTTON_H) // 2
        self._menu_rect = draw_button(
            surface, (16, btn_y), self._copy().menu, "secondary", "Esc", keycap_first=True
        )

        done_in_module = sum(1 for d in self._lessons if d.num in self._completed)
        count = get_font_px(15, "medium").render(
            f"{done_in_module} / {len(self._lessons)}", True, colors.DONE
        )
        surface.blit(count, (_W - count.get_width() - 20, (_TOPBAR_H - count.get_height()) // 2))

        font = get_font_px(20, "semibold")
        room = _W - 2 * (self._menu_rect.right + 16)
        name = fit_text(font, MODULES[self._module_idx].title(self._strings.language), room)
        title = font.render(name, True, colors.TEXT)
        surface.blit(
            title, (_W // 2 - title.get_width() // 2, (_TOPBAR_H - title.get_height()) // 2)
        )

    def _draw_stepper(self, surface: pygame.Surface) -> None:
        n = len(self._lessons)
        circle_r = 14
        y = _STEPPER_Y
        x_start = 60
        step_w = (_W - 2 * x_start) // (n - 1) if n > 1 else 0
        font = get_font_px(13, "medium")
        self._step_rects = []

        for i in range(n):
            cx = x_start + i * step_w
            hit = circle_r + 6
            self._step_rects.append(pygame.Rect(cx - hit, y - hit, hit * 2, hit * 2))
            is_done = self._lessons[i].num in self._completed
            is_current = i == self._current_step

            if i < n - 1:
                nx = x_start + (i + 1) * step_w
                line = colors.DONE if is_done else colors.SURFACE_2
                pygame.draw.line(surface, line, (cx + circle_r, y), (nx - circle_r, y), 2)

            if is_done:
                pygame.draw.circle(surface, colors.DONE, (cx, y), circle_r)
                fg = colors.CANVAS
            elif is_current:
                pygame.draw.circle(surface, colors.ACCENT, (cx, y), circle_r)
                pygame.draw.circle(surface, colors.ACCENT_LIGHT, (cx, y), circle_r, 2)
                fg = colors.TEXT
            else:
                pygame.draw.circle(surface, colors.SURFACE_2, (cx, y), circle_r)
                fg = colors.TEXT_3
            num = font.render(str(i + 1), True, fg)
            surface.blit(num, (cx - num.get_width() // 2, y - num.get_height() // 2))

    def _draw_lesson_card(self, surface: pygame.Surface) -> None:
        lesson = self._current_lesson()
        card = pygame.Rect((_W - _CARD_W) // 2, _CARD_Y, _CARD_W, _CARD_H)
        pygame.draw.rect(surface, colors.SURFACE, card, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, colors.ACCENT_BORDER, card, 1, border_radius=_CARD_RADIUS)

        x = card.x + _CARD_PAD
        inner_w = _CARD_W - 2 * _CARD_PAD
        step = self._copy().step.format(n=self._current_step + 1, total=len(self._lessons))
        draw_eyebrow(surface, (x, card.y + 20), step, colors.ACCENT_LIGHT)

        name_font = get_font_px(24, "semibold")
        name = name_font.render(fit_text(name_font, lesson.name, inner_w), True, colors.TEXT)
        surface.blit(name, (x, card.y + 42))

        type_label = {
            "arcade": self._strings.menu_type_arcade,
            "lab": self._strings.menu_type_lab,
            "puzzle": self._strings.menu_type_puzzle,
        }.get(lesson.type, lesson.type)
        type_color = _TYPE_COLORS.get(lesson.type, colors.TEXT_2)
        type_surf = get_font_px(14, "medium").render(type_label, True, type_color)
        surface.blit(type_surf, (x, card.y + 80))

        desc = lesson.desc(self._strings.language)
        first_line = desc.split("\n")[0] if desc else ""
        desc_font = get_font_px(15)
        desc_surf = desc_font.render(fit_text(desc_font, first_line, inner_w), True, colors.TEXT_2)
        surface.blit(desc_surf, (x, card.y + 108))

        btn_y = card.bottom - _CARD_PAD - BUTTON_H
        play, theory = self._copy().play, self._copy().theory
        play_w = button_size(play, "Enter")[0]
        theory_w = button_size(theory, "T")[0]
        play_x = card.right - _CARD_PAD - play_w
        self._zagraj_rect = draw_button(surface, (play_x, btn_y), play, "primary", "Enter")
        theory_x = play_x - 12 - theory_w
        self._teoria_rect = draw_button(surface, (theory_x, btn_y), theory, "secondary", "T")

    def _draw_mini_bar(self, surface: pygame.Surface) -> None:
        n = len(self._lessons)
        cell_w = min(80, (_W - 80) // n)
        total_w = n * cell_w + (n - 1) * 4
        bar_x = (_W - total_w) // 2
        font = get_font_px(13, "medium")
        self._mini_bar_rects = []

        for i, lesson in enumerate(self._lessons):
            cell = pygame.Rect(bar_x + i * (cell_w + 4), _MINI_Y, cell_w, _MINI_H)
            self._mini_bar_rects.append(cell)
            is_done = lesson.num in self._completed
            is_current = i == self._current_step
            if is_current:
                bg, border, fg = colors.ACCENT_BG, colors.ACCENT_LIGHT, colors.TEXT
            elif is_done:
                bg, border, fg = colors.SURFACE, colors.LINE, colors.DONE
            else:
                bg, border, fg = colors.CANVAS, colors.LINE, colors.TEXT_3
            pygame.draw.rect(surface, bg, cell, border_radius=4)
            pygame.draw.rect(surface, border, cell, 1, border_radius=4)
            lbl = font.render(self._step_label(lesson), True, fg)
            surface.blit(
                lbl, (cell.centerx - lbl.get_width() // 2, cell.centery - lbl.get_height() // 2)
            )

    def _draw_hintbar(self, surface: pygame.Surface) -> None:
        top = _H - _HINTBAR_H
        pygame.draw.rect(surface, colors.SURFACE, (0, top, _W, _HINTBAR_H))
        pygame.draw.line(surface, colors.LINE, (0, top), (_W, top))
        draw_key_hints(surface, (_W // 2, top + _HINTBAR_H // 2), self._copy().hints)
