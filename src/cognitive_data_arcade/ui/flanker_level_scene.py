from __future__ import annotations

import dataclasses
import datetime

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import PausableGame
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.flanker.config import (
    DIFFICULTY_EASY,
    DIFFICULTY_HARD,
    DIFFICULTY_MEDIUM,
    FULL,
    QUICK,
    STANDARD,
)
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
from cognitive_data_arcade.ui.menu import LessonMenuScene

_ROW1_Y = 180  # session row y
_ROW2_Y = 360  # difficulty row y


class FlankerLevelScene(Scene):
    def __init__(self, pm: ProfileManager, strings: Strings) -> None:
        self._pm = pm
        self._strings = strings
        self._session_idx: int = 1  # default Standard
        self._diff_idx: int = 1  # default Medium
        self._active_row: int = 0  # 0=session row, 1=difficulty row
        self._hover_session: int = -1
        self._hover_diff: int = -1
        self._done = False
        self._next: Scene | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            pos = event.pos
            self._hover_session = -1
            self._hover_diff = -1
            for i in range(3):
                if _tile_rect(i, _ROW1_Y).collidepoint(pos):
                    self._hover_session = i
                if _tile_rect(i, _ROW2_Y).collidepoint(pos):
                    self._hover_diff = i
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if play_button_rect(_ROW2_Y, self._strings.level_play).collidepoint(pos):
                self._launch()
                return
            for i in range(3):
                if _tile_rect(i, _ROW1_Y).collidepoint(pos):
                    self._session_idx = i
                    self._active_row = 0
                    return
                if _tile_rect(i, _ROW2_Y).collidepoint(pos):
                    self._diff_idx = i
                    self._active_row = 1
                    return
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self._next = LessonMenuScene(self._pm, self._strings)
            self._done = True
        elif event.key == pygame.K_UP:
            self._active_row = 0
        elif event.key == pygame.K_DOWN:
            self._active_row = 1
        elif event.key == pygame.K_LEFT:
            if self._active_row == 0:
                self._session_idx = max(0, self._session_idx - 1)
            else:
                self._diff_idx = max(0, self._diff_idx - 1)
        elif event.key == pygame.K_RIGHT:
            if self._active_row == 0:
                self._session_idx = min(2, self._session_idx + 1)
            else:
                self._diff_idx = min(2, self._diff_idx + 1)
        elif event.key == pygame.K_RETURN:
            self._launch()

    def _launch(self) -> None:
        from cognitive_data_arcade.games.flanker.game import FlankerGame
        from cognitive_data_arcade.games.flanker.info import get_game_info

        session_presets = [QUICK, STANDARD, FULL]
        diff_overrides = [DIFFICULTY_EASY, DIFFICULTY_MEDIUM, DIFFICULTY_HARD]
        config = dataclasses.replace(
            session_presets[self._session_idx], **diff_overrides[self._diff_idx]
        )
        profile = self._pm.load()
        pid = profile.device_uuid
        sid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = self._pm.paths.generated_data_dir / "flanker" / f"{sid}.csv"
        inner = FlankerGame(config, self._pm, self._strings, pid, sid, csv_path)
        game_info = get_game_info(self._strings)
        restart_factory = lambda: FlankerLevelScene(self._pm, self._strings)
        pausable = PausableGame(inner, game_info, restart_factory, self._strings, self._pm)
        self._next = make_how_to_play(
            self._pm,
            game_info,
            self._strings,
            back_scene=pausable,
            esc_scene=FlankerLevelScene(self._pm, self._strings),
            lesson=8,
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
        s = self._strings
        draw_title(surface, "Flanker Arena")

        draw_row_label(surface, s.picker_session, _ROW1_Y)
        session_names = [s.level_quick, s.level_standard, s.level_full]
        session_descs = [f"{c.num_trials} {s.level_trials_suffix}" for c in (QUICK, STANDARD, FULL)]
        for i, (name, desc) in enumerate(zip(session_names, session_descs, strict=True)):
            draw_choice_tile(
                surface,
                _tile_rect(i, _ROW1_Y),
                name,
                desc,
                selected=i == self._session_idx,
                hovered=i == self._hover_session,
            )

        draw_row_label(surface, s.picker_difficulty, _ROW2_Y)
        diff_names = [s.level_easy, s.level_medium, s.level_hard]
        diff_descs = [s.flanker_easy_desc, s.flanker_medium_desc, s.flanker_hard_desc]
        for i, (name, desc) in enumerate(zip(diff_names, diff_descs, strict=True)):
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
        draw_play_button(surface, _ROW2_Y, s.level_play)
        draw_footer(surface, s.level_key_hints)
