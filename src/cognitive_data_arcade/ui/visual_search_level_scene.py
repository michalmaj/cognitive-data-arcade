from __future__ import annotations

import datetime

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.i18n import PL, Strings
from cognitive_data_arcade.engine.pause import PausableGame
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.visual_search.config import SET_SIZES
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.how_to_play_scene import make_how_to_play
from cognitive_data_arcade.ui.level_picker import (
    DIFF_COLORS,
    draw_active_row,
    draw_choice_tile,
    draw_footer,
    draw_play_button,
    draw_row_label,
    draw_title,
    play_button_rect,
)
from cognitive_data_arcade.ui.level_picker import tile_rect as _tile_rect

_ROW1_Y = 180  # mode row y
_ROW2_Y = 360  # difficulty row y

# The game is Polish-only, so its picker is too, whatever the interface language.
_MODES = ("letters", "shapes")
_MODE_LABELS = ("Litery", "Kształty")
_MODE_DESCS = ("X / O  i  T / L", "koła i kwadraty")

_DIFFS = ("easy", "medium", "hard")
_DIFF_LABELS = (PL.level_easy, PL.level_medium, PL.level_hard)


def _elements(n: int) -> str:
    """'n elementów' with the Polish plural: 1 element, 2-4 elementy (not 12-14), else elementów."""
    if n == 1:
        return "1 element"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} elementy"
    return f"{n} elementów"


_DIFF_DESCS = tuple(_elements(SET_SIZES[d]) for d in _DIFFS)


class VisualSearchLevelScene(Scene):
    def __init__(self, pm: ProfileManager, strings: Strings) -> None:
        self._pm = pm
        self._strings = strings
        self._mode_idx: int = 0  # default: Letters
        self._diff_idx: int = 1  # default: Medium
        self._active_row: int = 0  # 0=mode row, 1=difficulty row
        self._hover_mode: int = -1
        self._hover_diff: int = -1
        self._done = False
        self._next: Scene | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            pos = event.pos
            self._hover_mode = -1
            self._hover_diff = -1
            for i in range(len(_MODES)):
                if _tile_rect(i, _ROW1_Y).collidepoint(pos):
                    self._hover_mode = i
            for i in range(len(_DIFFS)):
                if _tile_rect(i, _ROW2_Y).collidepoint(pos):
                    self._hover_diff = i
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if play_button_rect(_ROW2_Y, PL.level_play).collidepoint(pos):
                self._launch()
                return
            for i in range(len(_MODES)):
                if _tile_rect(i, _ROW1_Y).collidepoint(pos):
                    self._mode_idx = i
                    self._active_row = 0
                    return
            for i in range(len(_DIFFS)):
                if _tile_rect(i, _ROW2_Y).collidepoint(pos):
                    self._diff_idx = i
                    self._active_row = 1
                    return
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            from cognitive_data_arcade.ui.menu import LessonMenuScene

            self._next = LessonMenuScene(self._pm, self._strings)
            self._done = True
        elif event.key == pygame.K_UP:
            self._active_row = 0
        elif event.key == pygame.K_DOWN:
            self._active_row = 1
        elif event.key == pygame.K_LEFT:
            if self._active_row == 0:
                self._mode_idx = max(0, self._mode_idx - 1)
            else:
                self._diff_idx = max(0, self._diff_idx - 1)
        elif event.key == pygame.K_RIGHT:
            if self._active_row == 0:
                self._mode_idx = min(len(_MODES) - 1, self._mode_idx + 1)
            else:
                self._diff_idx = min(len(_DIFFS) - 1, self._diff_idx + 1)
        elif event.key == pygame.K_RETURN:
            self._launch()

    def _launch(self) -> None:
        from cognitive_data_arcade.games.visual_search.config import VSConfig
        from cognitive_data_arcade.games.visual_search.game import VisualSearchGame
        from cognitive_data_arcade.games.visual_search.info import get_game_info

        mode = _MODES[self._mode_idx]
        diff = _DIFFS[self._diff_idx]
        cfg = VSConfig(mode=mode, difficulty=diff)

        profile = self._pm.load()
        pid = profile.device_uuid
        sid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = self._pm.paths.generated_data_dir / "visual_search" / f"{sid}.csv"

        inner = VisualSearchGame(cfg, self._pm, self._strings, pid, sid, csv_path)
        game_info = get_game_info(self._strings)
        restart_factory = lambda: VisualSearchLevelScene(self._pm, self._strings)
        pausable = PausableGame(inner, game_info, restart_factory, self._strings, self._pm)
        self._next = make_how_to_play(
            self._pm,
            game_info,
            self._strings,
            back_scene=pausable,
            esc_scene=VisualSearchLevelScene(self._pm, self._strings),
            lesson=11,
        )
        self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next if self._done else None

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_title(surface, "Visual Search Lab")

        draw_row_label(surface, "Tryb bodźców", _ROW1_Y)
        for i, (name, desc) in enumerate(zip(_MODE_LABELS, _MODE_DESCS, strict=True)):
            draw_choice_tile(
                surface,
                _tile_rect(i, _ROW1_Y),
                name,
                desc,
                selected=i == self._mode_idx,
                hovered=i == self._hover_mode,
            )

        draw_row_label(surface, PL.picker_difficulty, _ROW2_Y)
        for i, (name, desc) in enumerate(zip(_DIFF_LABELS, _DIFF_DESCS, strict=True)):
            draw_choice_tile(
                surface,
                _tile_rect(i, _ROW2_Y),
                name,
                desc,
                selected=i == self._diff_idx,
                hovered=i == self._hover_diff,
                name_color=DIFF_COLORS[i],
            )

        draw_active_row(surface, _ROW1_Y if self._active_row == 0 else _ROW2_Y)
        draw_play_button(surface, _ROW2_Y, PL.level_play)
        draw_footer(surface, PL.level_key_hints)
