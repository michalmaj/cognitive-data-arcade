# src/cognitive_data_arcade/ui/module_complete_scene.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.data.act_content import ACT_BRIDGES
from cognitive_data_arcade.data.home_prompts import HOME_PROMPTS
from cognitive_data_arcade.data.lesson_catalogue import MODULES
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.badges import _MODULE_BADGES, load_badge_icon
from cognitive_data_arcade.engine.fonts import get_font_px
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
    eyebrow_size,
    wrap_text,
)

_W, _H = 1024, 768
_NUM_MODULES = len(MODULES)
_BADGE_Y = 196  # badge circle centre; the block below it sits centred on the canvas
_BADGE_R = 52
_BTN_GAP = 12
_BRIDGE_W = 760
_PROMPT_W = 640
_PROMPT_PAD = 28
_PROMPT_RADIUS = 12
_OVERLAY_ALPHA = 200


class ModuleCompleteScene(Scene):
    def __init__(self, module_idx: int, pm: ProfileManager, strings: Strings) -> None:
        self._module_idx = module_idx
        self._pm = pm
        self._strings = strings
        pm.clear_current_module()
        profile = pm.load()
        self._total_lessons_done = len(profile.completed_lessons)
        self._badge = _MODULE_BADGES[module_idx]
        self._icon = load_badge_icon(self._badge, size=72)
        self._done = False
        self._next: Scene | None = None
        self._next_btn_rect: pygame.Rect | None = None
        self._menu_btn_rect: pygame.Rect | None = None
        self._home_btn_rect: pygame.Rect | None = None
        self._show_home_prompt = False

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_click(event.pos)
            return
        if event.type != pygame.KEYDOWN:
            return
        k = event.key
        if self._show_home_prompt:
            # The prompt covers the buttons: Esc, Enter or Space close it, nothing else.
            if k in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self._show_home_prompt = False
            return
        if k == pygame.K_ESCAPE:
            self._go_menu()
        elif k == pygame.K_RETURN:
            if self._module_idx < _NUM_MODULES - 1:
                self._go_next_module()
            else:
                self._go_menu()

    def _handle_click(self, pos: tuple[int, int]) -> None:
        if self._show_home_prompt:
            # The prompt covers the buttons: a click closes it, never hits them.
            self._show_home_prompt = False
            return
        if self._menu_btn_rect and self._menu_btn_rect.collidepoint(pos):
            self._go_menu()
        elif self._next_btn_rect and self._next_btn_rect.collidepoint(pos):
            self._go_next_module()
        elif self._home_btn_rect and self._home_btn_rect.collidepoint(pos):
            self._show_home_prompt = not self._show_home_prompt

    def _go_menu(self) -> None:
        from cognitive_data_arcade.ui.menu import LessonMenuScene

        self._next = LessonMenuScene(self._pm, self._strings)
        self._done = True

    def _go_next_module(self) -> None:
        from cognitive_data_arcade.ui.act_intro_scene import make_act_intro
        from cognitive_data_arcade.ui.module_runner_scene import ModuleRunnerScene

        next_idx = self._module_idx + 1
        self._pm.set_current_module(next_idx)
        runner = ModuleRunnerScene(next_idx, self._pm, self._strings)
        self._next = make_act_intro(self._pm, next_idx, self._strings, back_scene=runner)
        self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def _is_last(self) -> bool:
        return self._module_idx >= _NUM_MODULES - 1

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        cx = _W // 2
        pl = self._strings.language == "pl"

        pygame.draw.circle(
            surface, colors.mix(colors.DONE, colors.CANVAS, 0.8), (cx, _BADGE_Y), _BADGE_R
        )
        pygame.draw.circle(surface, colors.DONE, (cx, _BADGE_Y), _BADGE_R, 2)
        if self._icon:
            surface.blit(self._icon, (cx - 36, _BADGE_Y - 36))

        y = _BADGE_Y + _BADGE_R + 24
        eyebrow = "Moduł ukończony" if pl else "Module complete"
        draw_eyebrow(surface, (cx - eyebrow_size(eyebrow)[0] // 2, y), eyebrow, colors.DONE)
        y += 22
        y = (
            self._centred(
                surface,
                MODULES[self._module_idx].title(self._strings.language),
                get_font_px(28, "semibold"),
                colors.TEXT,
                y,
            )
            + 10
        )
        badge_name = self._badge.name_pl if pl else self._badge.name_en
        unlocked = f"{badge_name} — " + ("odblokowana!" if pl else "unlocked!")
        y = self._centred(surface, unlocked, get_font_px(16), colors.ACCENT_LIGHT, y) + 4
        total = f"{self._total_lessons_done} / 31 " + ("lekcji ogólnie" if pl else "lessons total")
        y = self._centred(surface, total, get_font_px(14), colors.TEXT_3, y) + 24

        self._draw_buttons(surface, y, pl)
        y += BUTTON_H + _BTN_GAP
        home = (
            "Co zrobić przed kolejnymi zajęciami?" if pl else "What to do before the next session?"
        )
        home_w = button_size(home)[0]
        self._home_btn_rect = draw_button(surface, (cx - home_w // 2, y), home, "secondary")
        y += BUTTON_H + 20

        bridge_font = get_font_px(15)
        bridge = ACT_BRIDGES[self._module_idx]["text_pl" if pl else "text_en"]
        for paragraph in bridge.split("\n"):
            for line in wrap_text(paragraph.strip(), bridge_font, _BRIDGE_W):
                y = self._centred(surface, line, bridge_font, colors.TEXT_2, y) + 4

        if self._show_home_prompt and self._module_idx in HOME_PROMPTS:
            self._draw_home_prompt(surface, pl)

    @staticmethod
    def _centred(
        surface: pygame.Surface, text: str, font: pygame.font.Font, color: colors.RGB, y: int
    ) -> int:
        """Blit *text* centred at *y*; return the y below it."""
        rendered = font.render(text, True, color)
        surface.blit(rendered, (_W // 2 - rendered.get_width() // 2, y))
        return y + font.get_linesize()

    def _draw_buttons(self, surface: pygame.Surface, y: int, pl: bool) -> None:
        cx = _W // 2
        if self._is_last():
            w = button_size("Menu", "Enter")[0]
            self._menu_btn_rect = draw_button(surface, (cx - w // 2, y), "Menu", "primary", "Enter")
            self._next_btn_rect = None
            return
        label = f"Moduł {self._module_idx + 2}" if pl else f"Module {self._module_idx + 2}"
        menu_w = button_size("Menu", "Esc")[0]
        next_w = button_size(label, "Enter")[0]
        x = cx - (menu_w + _BTN_GAP + next_w) // 2
        self._menu_btn_rect = draw_button(
            surface, (x, y), "Menu", "secondary", "Esc", keycap_first=True
        )
        self._next_btn_rect = draw_button(
            surface, (x + menu_w + _BTN_GAP, y), label, "primary", "Enter"
        )

    def _draw_home_prompt(self, surface: pygame.Surface, pl: bool) -> None:
        sw, sh = surface.get_size()
        dim = pygame.Surface((sw, sh), pygame.SRCALPHA)
        dim.fill((*colors.CANVAS, _OVERLAY_ALPHA))
        surface.blit(dim, (0, 0))

        title_font = get_font_px(18, "semibold")
        line_font = get_font_px(15)
        inner_w = _PROMPT_W - 2 * _PROMPT_PAD
        lines = [
            wrapped
            for line in HOME_PROMPTS[self._module_idx]["pl" if pl else "en"].split("\n")
            for wrapped in wrap_text(line.strip(), line_font, inner_w)
        ]
        line_h = line_font.get_linesize() + 6
        hints: list[KeyItem] = [
            ("Esc", "zamknij" if pl else "close"),
            ((), "lub kliknij" if pl else "or click"),
        ]
        height = _PROMPT_PAD + title_font.get_linesize() + 16 + len(lines) * line_h + 52
        panel = pygame.Rect((sw - _PROMPT_W) // 2, (sh - height) // 2, _PROMPT_W, height)
        pygame.draw.rect(surface, colors.SURFACE, panel, border_radius=_PROMPT_RADIUS)
        pygame.draw.rect(surface, colors.LINE, panel, 1, border_radius=_PROMPT_RADIUS)

        title = "Przed kolejnymi zajęciami" if pl else "Before the next session"
        surface.blit(
            title_font.render(title, True, colors.TEXT),
            (panel.x + _PROMPT_PAD, panel.y + _PROMPT_PAD),
        )
        y = panel.y + _PROMPT_PAD + title_font.get_linesize() + 16
        for line in lines:
            surface.blit(line_font.render(line, True, colors.TEXT_2), (panel.x + _PROMPT_PAD, y))
            y += line_h
        draw_key_hints(surface, (panel.centerx, panel.bottom - 28), hints)
