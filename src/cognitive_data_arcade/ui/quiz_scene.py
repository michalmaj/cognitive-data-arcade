"""QuizScene — checkpoint multiple-choice question shown after a lesson."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.data.lesson_catalogue import lesson_label
from cognitive_data_arcade.data.quiz_data import get_question
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    KeyItem,
    draw_key_hints,
    draw_keycap,
    wrap_text,
)

_TOPBAR_H = 52
_PAD = 60
_QUESTION_W = 900
_OPTION_H = 52
_OPTION_GAP = 12
_OPTION_RADIUS = 10
_OPTION_PAD_Y = 12
_OPTION_TEXT_X = 56  # option text starts after the keycap
_OPTION_MAX_LINES = 2
_FOOTER_FROM_BOTTOM = 32


class QuizScene(Scene):
    """Single multiple-choice checkpoint question for lesson_num."""

    def __init__(
        self,
        lesson_num: int,
        pm: ProfileManager,
        strings: Strings,
        back_scene: Scene,
    ) -> None:
        self._lesson_num = lesson_num
        self._pm = pm
        self._strings = strings
        self._back = back_scene
        self._done = False
        self._next: Scene | None = None
        self._question = get_question(lesson_num)
        self._selected: int | None = None
        self._answered = False

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if self._answered:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                self._next = self._back
                self._done = True
            return
        if event.key == pygame.K_ESCAPE:
            self._next = self._back
            self._done = True
        elif event.key == pygame.K_1:
            self._selected = 0
        elif event.key == pygame.K_2:
            self._selected = 1
        elif event.key == pygame.K_3:
            self._selected = 2
        elif event.key in (pygame.K_RETURN, pygame.K_y) and self._selected is not None:
            self._confirm()

    def _confirm(self) -> None:
        correct = self._selected == self._question["correct"]
        self._pm.record_quiz_result(self._lesson_num, correct)
        self._answered = True
        self._next = self._back
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def _header_text(self) -> str:
        num = lesson_label(self._lesson_num)
        if self._strings.language == "pl":
            return f"Lekcja {num} — pytanie kontrolne"
        return f"Lesson {num} — checkpoint"

    def _footer_items(self) -> list[KeyItem]:
        pl = self._strings.language == "pl"
        if self._answered:
            return [("Spacja" if pl else "Space", "dalej" if pl else "continue")]
        if self._selected is not None:
            return [
                ("Enter", "potwierdź" if pl else "confirm"),
                ("1–3", "zmień" if pl else "change"),
            ]
        return [("1–3", "wybierz" if pl else "choose"), ("Esc", "pomiń" if pl else "skip")]

    def _option_colors(self, i: int) -> tuple[colors.RGB, colors.RGB, int]:
        """(fill, border, border width) of option *i*."""
        correct = self._question["correct"] if self._question else None
        if self._answered:
            if i == correct:
                return colors.mix(colors.DONE, colors.SURFACE, 0.85), colors.DONE, 2
            if i == self._selected:
                return colors.mix(colors.ERROR, colors.SURFACE, 0.85), colors.ERROR, 2
        elif i == self._selected:
            return colors.ACCENT_BG, colors.ACCENT_LIGHT, 2
        return colors.SURFACE, colors.LINE, 1

    @staticmethod
    def _option_lines(text: str, font: pygame.font.Font, max_w: int) -> list[str]:
        """The option wrapped to at most two lines; a longer one ends with "…"."""
        lines = wrap_text(text, font, max_w)
        if len(lines) > _OPTION_MAX_LINES:
            rest = " ".join(lines[_OPTION_MAX_LINES - 1 :])
            lines = [*lines[: _OPTION_MAX_LINES - 1], fit_text(font, rest, max_w)]
        return lines

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w, h = surface.get_size()
        if self._question is None:
            return
        is_pl = self._strings.language == "pl"

        pygame.draw.rect(surface, colors.SURFACE, (0, 0, w, _TOPBAR_H))
        pygame.draw.line(surface, colors.LINE, (0, _TOPBAR_H), (w, _TOPBAR_H))
        hdr = get_font_px(15, "medium").render(self._header_text(), True, colors.TEXT_2)
        surface.blit(hdr, (32, (_TOPBAR_H - hdr.get_height()) // 2))

        q_font = get_font_px(20, "semibold")
        y = _TOPBAR_H + 32
        for line in wrap_text(self._question["q_pl" if is_pl else "q_en"], q_font, _QUESTION_W):
            q = q_font.render(line, True, colors.TEXT)
            surface.blit(q, (w // 2 - q.get_width() // 2, y))
            y += q_font.get_linesize() + 2

        opt_font = get_font_px(16)
        y += 28
        card_w = w - 2 * _PAD
        line_h = opt_font.get_linesize()
        for i, opt in enumerate(self._question["options_pl" if is_pl else "options_en"]):
            lines = self._option_lines(opt, opt_font, card_w - _OPTION_TEXT_X - 16)
            height = max(_OPTION_H, 2 * _OPTION_PAD_Y + len(lines) * line_h)
            rect = pygame.Rect(_PAD, y, card_w, height)
            fill, border, width = self._option_colors(i)
            pygame.draw.rect(surface, fill, rect, border_radius=_OPTION_RADIUS)
            pygame.draw.rect(surface, border, rect, width, border_radius=_OPTION_RADIUS)
            draw_keycap(surface, (rect.x + 16, rect.centery - KEYCAP_H // 2), str(i + 1))
            text_y = rect.centery - len(lines) * line_h // 2
            for line in lines:
                text = opt_font.render(line, True, colors.TEXT)
                surface.blit(text, (rect.x + _OPTION_TEXT_X, text_y))
                text_y += line_h
            y += height + _OPTION_GAP

        draw_key_hints(surface, (w // 2, h - _FOOTER_FROM_BOTTOM), self._footer_items())
