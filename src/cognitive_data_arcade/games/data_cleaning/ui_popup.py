# src/cognitive_data_arcade/games/data_cleaning/ui_popup.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import EN, Strings
from cognitive_data_arcade.games.data_cleaning.generator import DataRow
from cognitive_data_arcade.ui.widgets import KEYCAP_H, draw_key_hints, draw_keycap

_BOX_W = 600
_PAD = 24
_OPTION_H = 44
_OPTION_GAP = 8
_RADIUS = 12
_OPTION_RADIUS = 9
_FIX_ORDER = ("delete", "median", "fix_format", "keep")


class DecisionPopup:
    """
    Modal popup showing one flagged row and asking the student what to do.
    has_format_fix=True replaces 'median' with 'fix_format' in the choice list.
    """

    def __init__(self, row: DataRow, *, has_format_fix: bool, strings: Strings = EN) -> None:
        self._row = row
        self._strings = strings
        if has_format_fix:
            self._choices = ["delete", "fix_format", "keep"]
        else:
            self._choices = ["delete", "median", "keep"]
        self._cursor = 0
        self._font_body = get_font_px(16)
        self._font_row = get_font_px(14)

    def handle_keydown(self, key: int) -> str | None:
        """
        Process a key press.
        Returns the chosen fix string when ENTER is pressed, otherwise None.
        """
        n = len(self._choices)
        if key == pygame.K_UP:
            if self._cursor > 0:
                self._cursor -= 1
        elif key == pygame.K_DOWN:
            if self._cursor < n - 1:
                self._cursor += 1
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
            idx = key - pygame.K_1
            if idx < n:
                self._cursor = idx
        elif key == pygame.K_RETURN:
            return self._choices[self._cursor]
        return None

    def _labels(self) -> list[str]:
        """The label of each offered fix, in the order they are listed."""
        names = dict(zip(_FIX_ORDER, self._strings.dq_fix_labels, strict=True))
        return [names[choice] for choice in self._choices]

    def draw(self, surface: pygame.Surface) -> pygame.Rect:
        """Draw the popup centred on *surface*; returns the panel rect."""
        w, h = surface.get_size()
        n = len(self._choices)
        box_h = _PAD + 18 + 16 + n * (_OPTION_H + _OPTION_GAP) + 8 + 20 + _PAD
        box = pygame.Rect(0, 0, _BOX_W, box_h)
        box.center = (w // 2, h // 2)

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((*colors.CANVAS, 160))
        surface.blit(overlay, (0, 0))
        pygame.draw.rect(surface, colors.SURFACE, box, border_radius=_RADIUS)
        pygame.draw.rect(surface, colors.LINE, box, 1, border_radius=_RADIUS)

        row = self._row
        info = self._strings.dq_row_fmt.format(
            pid=row.participant_id,
            session=row.session,
            trial=row.trial,
            rt=f"{row.rt_ms:.1f}" if row.rt_ms is not None else "None",
            acc=f"{row.accuracy:.2f}" if row.accuracy is not None else "None",
        )
        info = fit_text(self._font_row, info, _BOX_W - 2 * _PAD)
        surface.blit(self._font_row.render(info, True, colors.TEXT_2), (box.x + _PAD, box.y + _PAD))

        y = box.y + _PAD + 18 + 16
        for j, label in enumerate(self._labels()):
            rect = pygame.Rect(box.x + _PAD, y, _BOX_W - 2 * _PAD, _OPTION_H)
            selected = j == self._cursor
            fill = colors.ACCENT_BG if selected else colors.SURFACE_2
            border = colors.ACCENT_LIGHT if selected else colors.LINE
            pygame.draw.rect(surface, fill, rect, border_radius=_OPTION_RADIUS)
            pygame.draw.rect(surface, border, rect, 1, border_radius=_OPTION_RADIUS)
            cap = draw_keycap(surface, (rect.x + 12, rect.centery - KEYCAP_H // 2), str(j + 1))
            text = fit_text(self._font_body, label, rect.right - cap.right - 24)
            rendered = self._font_body.render(text, True, colors.TEXT)
            surface.blit(rendered, (cap.right + 12, rect.centery - rendered.get_height() // 2))
            y += _OPTION_H + _OPTION_GAP

        draw_key_hints(surface, (box.centerx, box.bottom - _PAD - 10), self._strings.dq_popup_hints)
        return box

    @property
    def cursor(self) -> int:
        return self._cursor
