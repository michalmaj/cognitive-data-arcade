# src/cognitive_data_arcade/games/distribution_playground/scene.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.distribution_playground.phase_a import PhaseAScene
from cognitive_data_arcade.games.distribution_playground.phase_b import PhaseBScene
from cognitive_data_arcade.games.distribution_playground.phase_c import PhaseCScene
from cognitive_data_arcade.ui.phase_bar import (
    BAR_H,
    SUMMARY_HINT,
    draw_phase_bar,
    finish_at,
    release_event,
    summary_lines,
    tab_at,
)
from cognitive_data_arcade.ui.widgets import draw_summary_panel

_PHASE_NAMES = ("Eksploracja", "Zgadywanie", "Porównanie")
_TITLE = "Distribution Playground"
_SUMMARY_MS = 10_000


class DistributionPlaygroundScene(Scene):
    def __init__(self, pm, strings) -> None:
        self._pm = pm
        self._strings = strings
        self._phase_switches: int = 0
        self._done: bool = False
        self._next: Scene | None = None
        self._phase = 1  # 1-indexed
        self._phases: list[Scene] = [PhaseAScene(), PhaseBScene(), PhaseCScene()]
        self._show_summary: bool = False
        self._summary_timer: float = 0.0
        self._session_start_ms: int = pygame.time.get_ticks()
        self._phases_visited: set = {self._phase}

    def current_phase(self) -> int:
        return self._phase

    def _active(self) -> Scene:
        return self._phases[self._phase - 1]

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._show_summary:
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                self._summary_timer = _SUMMARY_MS + 1
                self._done = True
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RIGHT:
                self._switch_to(self._phase % 3 + 1)
                return
            if event.key == pygame.K_LEFT:
                self._switch_to((self._phase - 2) % 3 + 1)
                return
            if event.key == pygame.K_q:
                self._finish()
                return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and event.pos[1] < BAR_H:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                tab = tab_at(_PHASE_NAMES, event.pos)
                if tab is not None:
                    self._switch_to(tab + 1)
                elif finish_at(_PHASE_NAMES, event.pos):
                    self._finish()
            return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            adjusted = _offset_mouse_event(event, dy=-BAR_H)
            self._active().handle_event(adjusted)
        else:
            self._active().handle_event(event)

    def _switch_to(self, phase: int) -> None:
        """Open 1-based *phase*; a drag left in the phase being closed ends there."""
        if phase == self._phase:
            return
        self._active().handle_event(release_event())
        self._phase = phase
        self._phase_switches += 1
        self._phases_visited.add(phase)

    def _finish(self) -> None:
        self._show_summary = True
        self._summary_timer = 0.0

    def update(self, dt_ms: float) -> None:
        if self._show_summary:
            self._summary_timer += dt_ms
            if self._summary_timer >= _SUMMARY_MS:
                self._done = True
            return
        self._active().update(dt_ms)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        if self._done and self._next is None:
            self._next = self._build_next_scene()
        return self._next

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, 30 + self._phase_switches * 5)
        session = SessionResult(
            task_name="distribution_playground",
            participant_id=self._pm.load().device_uuid,
            session_id="sandbox_session",
            total_trials=3,
            correct_trials=min(3, self._phase_switches),
            avg_reaction_time_ms=0.0,
            min_reaction_time_ms=0.0,
            max_reaction_time_ms=0.0,
            arcade_points_earned=ap,
            science_points_earned=0,
        )
        profile_before = self._pm.load()
        badge_engine = BadgeEngine()
        new_badge_ids = badge_engine.evaluate(session, profile_before)
        self._pm.add_ap(ap)
        for bid in new_badge_ids:
            self._pm.award_badge(bid)
        profile_after = self._pm.load()
        return SessionSummaryScene(
            session=session,
            new_badge_ids=new_badge_ids,
            profile_before=profile_before,
            profile_after=profile_after,
            strings=self._strings,
            profile_manager=self._pm,
        )

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        inner = pygame.Surface((surface.get_width(), surface.get_height() - BAR_H))
        inner.fill(colors.CANVAS)
        self._active().draw(inner, offset_y=0)
        surface.blit(inner, (0, BAR_H))
        draw_phase_bar(surface, _PHASE_NAMES, self._phase - 1)
        if self._show_summary:
            elapsed = pygame.time.get_ticks() - self._session_start_ms
            draw_summary_panel(
                surface,
                f"{_TITLE} — podsumowanie",
                summary_lines(elapsed, len(self._phases_visited)),
                SUMMARY_HINT,
            )


def _offset_mouse_event(event: pygame.event.Event, dy: int) -> pygame.event.Event:
    d = dict(event.__dict__)
    if "pos" in d:
        x, y = d["pos"]
        d["pos"] = (x, y + dy)
    return pygame.event.Event(event.type, d)
