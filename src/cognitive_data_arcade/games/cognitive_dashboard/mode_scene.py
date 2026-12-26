from __future__ import annotations

import pygame

from cognitive_data_arcade.data.lesson_catalogue import lesson_label
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.i18n import PL, Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.cognitive_dashboard.session import DashboardSession
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.level_picker import (
    TILES_X,
    TITLE_Y,
    draw_choice_tile,
    draw_footer,
    draw_play_button,
    draw_row_label,
    draw_title,
    play_button_rect,
)
from cognitive_data_arcade.ui.level_picker import tile_rect as _tile_rect
from cognitive_data_arcade.ui.widgets import draw_eyebrow

_ROW_Y = 180  # one row, as in the other single-row pickers
_N_TILES = 3
_MY_DATA = 0  # "Moje dane" needs saved sessions; without them the tile is disabled

# The dashboard is Polish-only, so its picker is too, whatever the interface language.
_LABELS = ("Moje dane", "Zagraj teraz", "Dane syntetyczne")
_DESCS = ("CSV z poprzednich sesji", "8 prób z każdego zadania", "Losowe, typowe wyniki")
_NO_DATA_DESC = "Brak zapisanych sesji"


class CognitiveDashboardModeScene(Scene):
    def __init__(self, pm: ProfileManager, strings: Strings) -> None:
        self._pm = pm
        self._strings = strings
        self._hover = -1
        self._done = False
        self._next: Scene | None = None

        from cognitive_data_arcade.games.cognitive_dashboard.csv_loader import has_any_csv_data

        self._has_data = has_any_csv_data(pm.paths.generated_data_dir)
        self._selected = _MY_DATA if self._has_data else 1

    def _enabled(self, idx: int) -> bool:
        return idx != _MY_DATA or self._has_data

    def _tile_at(self, pos: tuple[int, int]) -> int:
        for i in range(_N_TILES):
            if _tile_rect(i, _ROW_Y).collidepoint(pos):
                return i
        return -1

    def _step(self, delta: int) -> None:
        """Move the selection by *delta*, wrapping and skipping a disabled tile."""
        idx = self._selected
        for _ in range(_N_TILES):
            idx = (idx + delta) % _N_TILES
            if self._enabled(idx):
                self._selected = idx
                return

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            self._hover = self._tile_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if play_button_rect(_ROW_Y, PL.level_play).collidepoint(event.pos):
                self._launch(self._selected)
                return
            # As in every picker, a tile click only selects; "Graj" or Enter starts.
            idx = self._tile_at(event.pos)
            if idx >= 0 and self._enabled(idx):
                self._selected = idx
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                from cognitive_data_arcade.ui.menu import LessonMenuScene

                self._next = LessonMenuScene(self._pm, self._strings)
                self._done = True
            elif event.key in (pygame.K_LEFT, pygame.K_TAB):
                self._step(-1)
            elif event.key == pygame.K_RIGHT:
                self._step(1)
            elif event.key == pygame.K_RETURN:
                self._launch(self._selected)

    def _launch(self, idx: int) -> None:
        if not self._enabled(idx):
            return
        from cognitive_data_arcade.engine.pause import PausableGame
        from cognitive_data_arcade.games.cognitive_dashboard.config import generate_synthetic
        from cognitive_data_arcade.games.cognitive_dashboard.csv_loader import (
            load_session_from_csv,
        )
        from cognitive_data_arcade.games.cognitive_dashboard.dashboard_scene import (
            CognitiveDashboardScene,
        )
        from cognitive_data_arcade.games.cognitive_dashboard.info import get_game_info

        if idx == _MY_DATA:
            session = load_session_from_csv(self._pm.paths.generated_data_dir)
        elif idx == 1:
            session = DashboardSession()
        else:
            session = generate_synthetic()

        strings, pm = self._strings, self._pm

        def make_dashboard() -> Scene:
            inner = CognitiveDashboardScene(session, strings, pm)
            return PausableGame(inner, get_game_info(strings), make_dashboard, strings, pm)

        self._next = make_dashboard()
        self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def _subtitle_text(self) -> str:
        return f"Lekcja {lesson_label(12)} · porównywanie zadań poznawczych"

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_eyebrow(surface, (TILES_X, TITLE_Y - 24), self._subtitle_text())
        draw_title(surface, "Cognitive Dashboard")

        draw_row_label(surface, "Źródło danych", _ROW_Y)
        for i, (name, desc) in enumerate(zip(_LABELS, _DESCS, strict=True)):
            enabled = self._enabled(i)
            draw_choice_tile(
                surface,
                _tile_rect(i, _ROW_Y),
                name,
                desc if enabled else _NO_DATA_DESC,
                selected=i == self._selected,
                hovered=i == self._hover,
                disabled=not enabled,
            )
        draw_play_button(surface, _ROW_Y, PL.level_play)
        draw_footer(surface, PL.level_key_hints_single)
