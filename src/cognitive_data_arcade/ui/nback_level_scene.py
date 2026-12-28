from __future__ import annotations

import datetime

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import PausableGame
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.nback.config import (
    NBACK_1,
    NBACK_2,
    NBACK_3,
    NBACK_ADAPTIVE,
)
from cognitive_data_arcade.games.nback.game import NBackGame
from cognitive_data_arcade.games.nback.info import get_game_info
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.how_to_play_scene import make_how_to_play
from cognitive_data_arcade.ui.level_picker import (
    draw_choice_tile,
    draw_footer,
    draw_play_button,
    draw_row_label,
    draw_title,
    play_button_rect,
    tile_rect,
)
from cognitive_data_arcade.ui.menu import LessonMenuScene

_NUM_OPTIONS = 4
_ROW_Y = 180  # the single row sits where the first row of a two-row picker does


class NBackLevelScene(Scene):
    def __init__(self, profile_manager: ProfileManager, strings: Strings) -> None:
        self._pm = profile_manager
        self._strings = strings
        self._selected = 0
        self._hover = -1
        self._done = False
        self._next: Scene | None = None

    def _tile_at(self, pos: tuple[int, int]) -> int:
        for i in range(_NUM_OPTIONS):
            if tile_rect(i, _ROW_Y).collidepoint(pos):
                return i
        return -1

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            self._hover = self._tile_at(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if play_button_rect(_ROW_Y, self._strings.level_play).collidepoint(event.pos):
                self._launch()
                return
            idx = self._tile_at(event.pos)
            if idx >= 0:
                self._selected = idx  # a click selects; the button or Enter starts
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self._next = LessonMenuScene(self._pm, self._strings)
            self._done = True
        elif event.key in (pygame.K_UP, pygame.K_LEFT):
            self._selected = max(0, self._selected - 1)
        elif event.key in (pygame.K_DOWN, pygame.K_RIGHT):
            self._selected = min(_NUM_OPTIONS - 1, self._selected + 1)
        elif event.key == pygame.K_RETURN:
            self._launch()

    def _launch(self) -> None:
        configs = [NBACK_1, NBACK_2, NBACK_3, NBACK_ADAPTIVE]
        config = configs[self._selected]
        profile = self._pm.load()
        pid = profile.device_uuid
        sid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = self._pm.paths.generated_data_dir / "nback" / f"{sid}.csv"
        inner = NBackGame(config, self._pm, self._strings, pid, sid, csv_path)
        game_info = get_game_info(self._strings)
        restart_factory = lambda: NBackLevelScene(self._pm, self._strings)
        pausable = PausableGame(inner, game_info, restart_factory, self._strings, self._pm)
        self._next = make_how_to_play(
            self._pm,
            game_info,
            self._strings,
            back_scene=pausable,
            esc_scene=NBackLevelScene(self._pm, self._strings),
            lesson=10,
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
        draw_title(surface, s.nback_level_title)
        draw_row_label(surface, s.picker_difficulty, _ROW_Y)
        names = [s.nback_level_1, s.nback_level_2, s.nback_level_3, s.nback_level_adaptive]
        for i, (name, desc) in enumerate(zip(names, s.nback_level_descs, strict=True)):
            draw_choice_tile(
                surface,
                tile_rect(i, _ROW_Y),
                name,
                desc,
                selected=i == self._selected,
                hovered=i == self._hover,
            )
        draw_play_button(surface, _ROW_Y, s.level_play)
        draw_footer(surface, s.level_key_hints_single)
