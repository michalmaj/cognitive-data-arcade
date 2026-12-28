# src/cognitive_data_arcade/games/anomaly_alert/game.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.anomaly_alert.phase_round import start_session


class AnomalyAlertScene(Scene):
    """Top-level scene: delegates to the currently active phase."""

    def __init__(self, pm=None, strings=None) -> None:
        self._pm = pm
        self._strings = strings
        self._current: Scene = start_session()
        self._summary: Scene | None = None  # handed to the game loop once the session ends

    def handle_event(self, event: pygame.event.Event) -> None:
        self._current.handle_event(event)

    def update(self, dt_ms: float = 0.0) -> None:
        from cognitive_data_arcade.games.anomaly_alert.phase_session_result import (
            PhaseSessionResultScene,
        )
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        if self._summary is not None:
            return
        self._current.update(dt_ms)
        if self._current.is_done():
            nxt = self._current.next_scene()
            if isinstance(nxt, SessionSummaryScene):
                # The summary leads back to the menu: it runs outside this game's pause wrapper.
                self._summary = nxt
            elif nxt is not None:
                if isinstance(nxt, PhaseSessionResultScene):
                    nxt._pm = self._pm
                    nxt._strings = self._strings
                self._current = nxt

    def draw(self, surface: pygame.Surface) -> None:
        self._current.draw(surface)

    def is_done(self) -> bool:
        return self._summary is not None

    def next_scene(self) -> Scene | None:
        return self._summary
