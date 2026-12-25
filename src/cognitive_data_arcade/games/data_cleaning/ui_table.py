# src/cognitive_data_arcade/games/data_cleaning/ui_table.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scrollbar import ScrollBar
from cognitive_data_arcade.games.data_cleaning.generator import DataRow

VISIBLE_ROWS = 15
ROW_H = 28
_COL_X = (0, 110, 190, 260, 360)  # column offsets from x0, one per header
_FLAG_X = 460  # flag marker offset from x0
_TABLE_W = 490  # visual width of table content (used to position scrollbar)
_SCROLLBAR_GAP = 8  # pixels between table content and scrollbar
_CELL_PX = 14
_HEADER_PX = 13


class TableWidget:
    """Scrollable data table with flag-row support."""

    # The column names as the legend shows them.
    HEADERS = ("participant_id", "session", "trial", "rt_ms", "accuracy")

    def __init__(self, rows: list[DataRow], x0: int = 40, y0: int = 100) -> None:
        self._rows = rows
        self._cursor = 0
        self._flagged: set[int] = set()
        self._font = get_font_px(_CELL_PX)
        self._font_header = get_font_px(_HEADER_PX, "medium")
        self.header_rects: list[pygame.Rect] = []
        self._scrollbar = ScrollBar(
            total=len(rows),
            visible=VISIBLE_ROWS,
            x=x0 + _TABLE_W + _SCROLLBAR_GAP,
            y=y0,
            h=VISIBLE_ROWS * ROW_H,
            track=colors.SURFACE_2,
            thumb=colors.TEXT_3,
        )

    @staticmethod
    def row_area(x0: int, y0: int) -> pygame.Rect:
        """Where the visible rows are drawn (including the cursor band's left inset)."""
        return pygame.Rect(x0 - 8, y0, _TABLE_W + 8, VISIBLE_ROWS * ROW_H)

    @property
    def scroll(self) -> int:
        return self._scrollbar.scroll

    @property
    def cursor(self) -> int:
        return self._cursor

    @property
    def flagged(self) -> set[int]:
        return set(self._flagged)

    def handle_keydown(self, key: int) -> str | None:
        """
        Handle a key press.
        Returns 'flagged', 'unflagged', or None (navigation).
        """
        n = len(self._rows)
        if key == pygame.K_UP:
            if self._cursor > 0:
                self._cursor -= 1
                self._sync_scroll()
        elif key == pygame.K_DOWN:
            if self._cursor < n - 1:
                self._cursor += 1
                self._sync_scroll()
        elif key in (pygame.K_SPACE, pygame.K_RETURN):
            idx = self._cursor
            if idx in self._flagged:
                self._flagged.discard(idx)
                return "unflagged"
            else:
                self._flagged.add(idx)
                return "flagged"
        return None

    def set_cursor(self, idx: int) -> None:
        """Move cursor to idx, adjusting scroll to keep the row visible."""
        n = len(self._rows)
        if not (0 <= idx < n):
            return
        self._cursor = idx
        self._sync_scroll()

    def flag_toggle(self, idx: int) -> str:
        """Toggle flag on row idx. Returns 'flagged' or 'unflagged'."""
        if idx in self._flagged:
            self._flagged.discard(idx)
            return "unflagged"
        self._flagged.add(idx)
        return "flagged"

    def handle_wheel(self, dy: int) -> bool:
        """Scroll by dy rows (positive = down). Returns True if scroll changed."""
        return self._scrollbar.handle_wheel(dy)

    def handle_mousedown(self, pos: tuple[int, int]) -> bool:
        """Forward mousedown to scrollbar. Returns True if consumed."""
        return self._scrollbar.handle_mousedown(pos)

    def handle_mousemotion(self, pos: tuple[int, int], buttons: tuple) -> bool:
        """Forward mousemotion to scrollbar (drag). Returns True if scroll changed."""
        return self._scrollbar.handle_mousemotion(pos, buttons)

    def draw(
        self,
        surface: pygame.Surface,
        flagged_override: set[int] | None = None,
        x0: int = 40,
        y0: int = 100,
        hints_visible: bool = True,
    ) -> None:
        flagged = flagged_override if flagged_override is not None else self._flagged
        rows = self._rows
        scroll = self.scroll

        # Column header
        hdr_y = y0 - 28
        self.header_rects = []
        for offset, label in zip(_COL_X, self.HEADERS, strict=True):
            rendered = self._font_header.render(label, True, colors.TEXT_3)
            self.header_rects.append(surface.blit(rendered, (x0 + offset, hdr_y)))
        pygame.draw.line(surface, colors.LINE, (x0, y0 - 6), (x0 + _TABLE_W, y0 - 6), 1)

        for vi in range(VISIBLE_ROWS):
            ri = scroll + vi
            if ri >= len(rows):
                break
            row = rows[ri]
            y = y0 + vi * ROW_H
            active = ri == self._cursor
            is_flagged = ri in flagged

            if active:
                band = pygame.Rect(x0 - 8, y, _TABLE_W + 8, ROW_H)
                pygame.draw.rect(surface, colors.ACCENT_BG, band, border_radius=6)
                color = colors.TEXT
            elif is_flagged and hints_visible:
                color = colors.DONE
            else:
                color = colors.TEXT_2

            rt_str = f"{row.rt_ms:.1f}" if row.rt_ms is not None else "None"
            acc_str = f"{row.accuracy:.2f}" if row.accuracy is not None else "None"
            cells = (str(row.participant_id), str(row.session), str(row.trial), rt_str, acc_str)
            cy = y + ROW_H // 2
            for offset, text in zip(_COL_X, cells, strict=True):
                rendered = self._font.render(text, True, color)
                surface.blit(rendered, (x0 + offset, cy - rendered.get_height() // 2))
            if is_flagged:
                _draw_flag(surface, x0 + _FLAG_X, cy)

        self._scrollbar.draw(surface)

    def _sync_scroll(self) -> None:
        scroll = self._scrollbar.scroll
        if self._cursor < scroll:
            self._scrollbar.scroll_to(self._cursor)
        elif self._cursor >= scroll + VISIBLE_ROWS:
            self._scrollbar.scroll_to(self._cursor - VISIBLE_ROWS + 1)


def _draw_flag(surface: pygame.Surface, x: int, cy: int) -> None:
    """A small PUZZLE flag: a 2 px pole and a filled pennant (drawn, not a glyph)."""
    pygame.draw.line(surface, colors.PUZZLE, (x, cy - 7), (x, cy + 7), 2)
    pygame.draw.polygon(
        surface, colors.PUZZLE, [(x + 1, cy - 7), (x + 11, cy - 3), (x + 1, cy + 1)]
    )
