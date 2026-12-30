# src/cognitive_data_arcade/games/you_were_the_dataset/game.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
from cognitive_data_arcade.games.you_were_the_dataset.profile_loader import check_prerequisites


class YouWereTheDatasetScene(Scene):
    """Top-level scene: delegates to the current stage; "Zagraj ponownie" restarts here."""

    def __init__(self, pm, strings) -> None:
        self._pm = pm
        self._strings = strings
        self._summary: Scene | None = None  # handed to the game loop once the session ends
        self._current: Scene = self._first_phase()

    def _first_phase(self) -> Scene:
        """A fresh session: the reveal when all five games have data, else the checklist."""
        state = GameState()
        # The reveal reads pm from the state to load the real profile.
        state._pm = self._pm  # type: ignore[attr-defined]
        state._strings = self._strings  # type: ignore[attr-defined]
        data_dir = self._pm.paths.generated_data_dir if self._pm is not None else None
        prereqs = check_prerequisites(data_dir) if data_dir else {}
        if data_dir and all(prereqs.values()):
            from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import (
                PhaseRevealScene,
            )

            return PhaseRevealScene(state)
        from cognitive_data_arcade.games.you_were_the_dataset.phase_prerequisite import (
            PhasePrerequisiteScene,
        )

        return PhasePrerequisiteScene(state, self._build_game_factories(), _data_dir=data_dir)

    def _build_game_factories(self) -> dict:
        pm, strings = self._pm, self._strings
        factories: dict = {}
        if pm is None or strings is None:
            return factories  # test / synthetic mode — no factories needed

        def _make_rt():
            from cognitive_data_arcade.ui.session_picker import SessionPickerScene

            return SessionPickerScene(pm.paths.generated_data_dir / "reaction_time", strings, pm)

        def _make_stroop():
            from cognitive_data_arcade.ui.stroop_level_scene import StroopLevelScene

            return StroopLevelScene(pm, strings)

        def _make_flanker():
            from cognitive_data_arcade.ui.flanker_level_scene import FlankerLevelScene

            return FlankerLevelScene(pm, strings)

        def _make_gono():
            from cognitive_data_arcade.ui.gono_level_scene import GoNoGoLevelScene

            return GoNoGoLevelScene(pm, strings)

        def _make_nback():
            from cognitive_data_arcade.ui.nback_level_scene import NBackLevelScene

            return NBackLevelScene(pm, strings)

        factories["reaction_time"] = _make_rt
        factories["stroop"] = _make_stroop
        factories["flanker"] = _make_flanker
        factories["gono"] = _make_gono
        factories["nback"] = _make_nback
        return factories

    def handle_event(self, event: pygame.event.Event) -> None:
        self._current.handle_event(event)

    def update(self, dt_ms: float = 0.0) -> None:
        from cognitive_data_arcade.games.you_were_the_dataset.phase_result import PhaseResultScene
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        if self._summary is not None:
            return
        self._current.update(dt_ms)
        if self._current.is_done():
            nxt = self._current.next_scene()
            if isinstance(nxt, SessionSummaryScene):
                self._summary = nxt
            elif nxt is not None:
                if isinstance(nxt, PhaseResultScene):
                    nxt._pm = self._pm
                    nxt._strings = self._strings
                    nxt._restart = self._first_phase
                self._current = nxt

    def draw(self, surface: pygame.Surface) -> None:
        self._current.draw(surface)

    def is_done(self) -> bool:
        return self._summary is not None

    def next_scene(self) -> Scene | None:
        return self._summary
