from __future__ import annotations

import datetime

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import PausableGame
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.stroop.config import EASY, HARD, MEDIUM
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.how_to_play_scene import make_how_to_play
from cognitive_data_arcade.ui.level_picker import (
    DIFF_COLORS,
    draw_choice_tile,
    draw_footer,
    draw_play_button,
    draw_row_label,
    draw_title,
    play_button_rect,
)
from cognitive_data_arcade.ui.level_picker import tile_rect as _tile_rect
from cognitive_data_arcade.ui.menu import LessonMenuScene

_ROW_Y = 180  # the single row sits where the first row of a two-row picker does


class StroopLevelScene(Scene):
    def __init__(self, pm: ProfileManager, strings: Strings) -> None:
        self._pm = pm
        self._strings = strings
        self._diff_idx: int = 1  # default Medium
        self._done = False
        self._next: Scene | None = None
        self._hover_diff: int = -1  # which tile is hovered (-1 = none)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            self._hover_diff = -1
            for col in range(3):
                if _tile_rect(col, _ROW_Y).collidepoint(event.pos):
                    self._hover_diff = col
                    break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if play_button_rect(_ROW_Y, self._strings.level_play).collidepoint(event.pos):
                self._launch()
                return
            for col in range(3):
                if _tile_rect(col, _ROW_Y).collidepoint(event.pos):
                    self._diff_idx = col
                    break
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self._next = LessonMenuScene(self._pm, self._strings)
            self._done = True
        elif event.key == pygame.K_LEFT:
            self._diff_idx = max(0, self._diff_idx - 1)
        elif event.key == pygame.K_RIGHT:
            self._diff_idx = min(2, self._diff_idx + 1)
        elif event.key == pygame.K_RETURN:
            self._launch()

    def _launch(self) -> None:
        configs = [EASY, MEDIUM, HARD]
        config = configs[self._diff_idx]
        profile = self._pm.load()
        pid = profile.device_uuid
        sid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = self._pm.paths.generated_data_dir / "stroop" / f"{sid}.csv"
        from cognitive_data_arcade.games.stroop.game import StroopGame
        from cognitive_data_arcade.games.stroop.info import get_game_info

        inner = StroopGame(config, self._pm, self._strings, pid, sid, csv_path)
        game_info = get_game_info(self._strings)
        restart_factory = lambda: StroopLevelScene(self._pm, self._strings)
        pausable = PausableGame(inner, game_info, restart_factory, self._strings, self._pm)
        self._next = make_how_to_play(
            self._pm,
            game_info,
            self._strings,
            back_scene=pausable,
            esc_scene=StroopLevelScene(self._pm, self._strings),
            lesson=7,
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
        draw_title(surface, self._strings.stroop_title)
        draw_row_label(surface, self._strings.picker_difficulty, _ROW_Y)
        names = [self._strings.level_easy, self._strings.level_medium, self._strings.level_hard]
        descs = [
            self._strings.stroop_easy_desc,
            self._strings.stroop_medium_desc,
            self._strings.stroop_hard_desc,
        ]
        for i, (name, desc) in enumerate(zip(names, descs, strict=True)):
            draw_choice_tile(
                surface,
                _tile_rect(i, _ROW_Y),
                name,
                desc,
                selected=i == self._diff_idx,
                hovered=i == self._hover_diff,
                name_color=DIFF_COLORS[i],
            )
        draw_play_button(surface, _ROW_Y, self._strings.level_play)
        draw_footer(surface, self._strings.level_key_hints_single)
