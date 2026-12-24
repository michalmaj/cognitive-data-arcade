# src/cognitive_data_arcade/games/word_weight_factory/scene.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.word_weight_factory.corpus import CorpusState
from cognitive_data_arcade.games.word_weight_factory.engine import WeightEngine, WeightMatrix
from cognitive_data_arcade.games.word_weight_factory.step_bow import StepBowScene
from cognitive_data_arcade.games.word_weight_factory.step_corpus import StepCorpusScene
from cognitive_data_arcade.games.word_weight_factory.step_idf import StepIdfScene
from cognitive_data_arcade.games.word_weight_factory.step_tf import StepTfScene
from cognitive_data_arcade.games.word_weight_factory.step_tfidf import StepTfidfScene
from cognitive_data_arcade.games.word_weight_factory.widgets import CorpusPanel
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    draw_key_hint,
    draw_segmented,
    key_hint_size,
    segmented_layout,
)

_W, _H = 1024, 768
_PIPE_H = 48  # pipeline bar height
_PANEL_W = 220  # CorpusPanel width
_STEP_H = _H - _PIPE_H  # 720
_STEP_W = _W - _PANEL_W  # 804
_EDGE = 16

_STEP_NAMES = ["1 · Korpus", "2 · BoW", "3 · TF", "4 · IDF", "5 · TF-IDF"]
_N_STEPS = len(_STEP_NAMES)
_STEP_HINT_KEYS = ["←", "→"]
_STEP_HINT = "zmień krok"

_SUMMARY_TITLE_PX = 20
_SUMMARY_BODY_PX = 16
_SUMMARY_HINT_PX = 13
_SUMMARY_PAD = 28


class WordWeightFactoryScene(Scene):
    def __init__(self, pm=None, strings=None) -> None:
        self._pm = pm
        self._strings = strings
        self._done = False
        self._next: Scene | None = None
        self._step = 0
        self._tab_switches: int = 0
        self._show_summary: bool = False
        self._summary_timer: float = 0.0
        self._session_start_ms: int = pygame.time.get_ticks()
        self._steps_visited: set = {self._step}

        self._state = CorpusState()
        self._engine = WeightEngine()
        self._matrix = self._recompute()

        self._corpus_panel = CorpusPanel(self._state)
        self._steps: list[Scene] = [
            StepCorpusScene(self._state),
            StepBowScene(self._state),
            StepTfScene(self._state),
            StepIdfScene(self._state),
            StepTfidfScene(self._state),
        ]
        self._step_label_rects: list[pygame.Rect] = []

    # ------------------------------------------------------------------
    def _recompute(self) -> WeightMatrix:
        docs_list = self._state.active_docs()
        return self._engine.process(
            docs=[text for _, text in docs_list],
            titles=[title for title, _ in docs_list],
            lowercase=self._state.lowercase,
            rm_punct=self._state.rm_punct,
            rm_stops=self._state.rm_stops,
            lang=self._state.lang,
        )

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        if self._show_summary:
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                self._summary_timer = 10_001
                self._done = True
            return

        # Pipeline step navigation keys (only when not in custom text input)
        if event.type == pygame.KEYDOWN and not self._corpus_panel.is_custom_active():
            if event.key == pygame.K_q:
                self._show_summary = True
                self._summary_timer = 0.0
                return
            if event.key == pygame.K_RIGHT:
                self._step = (self._step + 1) % _N_STEPS
                self._tab_switches += 1
                self._steps_visited.add(self._step)
                return
            if event.key == pygame.K_LEFT:
                self._step = (self._step - 1) % _N_STEPS
                self._tab_switches += 1
                self._steps_visited.add(self._step)
                return

        # Pipeline bar label click
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self._step_label_rects):
                if rect.collidepoint(event.pos):
                    if i != self._step:
                        self._tab_switches += 1
                    self._step = i
                    return

        # CorpusPanel (in panel-local coords: y offset by -_PIPE_H, x unchanged)
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            panel_event = _offset_mouse(event, dx=0, dy=-_PIPE_H)
            consumed = self._corpus_panel.handle_event(panel_event)
            if consumed:
                self._matrix = self._recompute()
                return
        elif event.type == pygame.KEYDOWN:
            consumed = self._corpus_panel.handle_event(event)
            if consumed:
                self._matrix = self._recompute()
                return

        # Current step scene (offset: y -= _PIPE_H, x -= _PANEL_W)
        if event.type in (
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEBUTTONUP,
            pygame.MOUSEMOTION,
            pygame.MOUSEWHEEL,
        ):
            step_event = _offset_mouse(event, dx=-_PANEL_W, dy=-_PIPE_H)
            self._steps[self._step].handle_event(step_event)
        else:
            self._steps[self._step].handle_event(event)

        self._matrix = self._recompute()

    # ------------------------------------------------------------------
    def update(self, dt_ms: float = 0.0) -> None:
        if self._show_summary:
            self._summary_timer += dt_ms
            if self._summary_timer >= 10_000:
                self._done = True
            return
        self._steps[self._step].update(dt_ms)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        if self._done and self._next is None and self._pm is not None:
            self._next = self._build_next_scene()
        return self._next

    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)

        # -- Pipeline bar (top 48 px) ------------------------------------------
        pipe_surf = pygame.Surface((_W, _PIPE_H))
        pipe_surf.fill(colors.CANVAS)
        pygame.draw.line(pipe_surf, colors.LINE, (0, _PIPE_H - 1), (_W, _PIPE_H - 1))

        track, segments = segmented_layout(_STEP_NAMES, (_EDGE, 0))
        track.centery = _PIPE_H // 2
        segments = [seg.move(0, track.top) for seg in segments]
        draw_segmented(pipe_surf, track, segments, _STEP_NAMES, self._step)
        self._step_label_rects = segments

        hint_w, _ = key_hint_size(_STEP_HINT_KEYS, _STEP_HINT)
        draw_key_hint(
            pipe_surf,
            (_W - _EDGE - hint_w, (_PIPE_H - KEYCAP_H) // 2),
            _STEP_HINT_KEYS,
            _STEP_HINT,
        )
        surface.blit(pipe_surf, (0, 0))

        # -- Content area (below pipeline bar) --------------------------------
        content_surf = pygame.Surface((_W, _STEP_H))
        content_surf.fill(colors.CANVAS)

        # Left panel (CorpusPanel)
        panel_surf = pygame.Surface((_PANEL_W, _STEP_H))
        self._corpus_panel.draw(panel_surf)
        content_surf.blit(panel_surf, (0, 0))

        # Step scene
        step_surf = pygame.Surface((_STEP_W, _STEP_H))
        self._steps[self._step].draw(step_surf, self._matrix)
        content_surf.blit(step_surf, (_PANEL_W, 0))

        surface.blit(content_surf, (0, _PIPE_H))

        # Draw CorpusPanel tooltip on top of everything (screen coords)
        self._corpus_panel.draw_tooltip(surface, _PIPE_H)

        if self._show_summary:
            self._draw_summary(surface)

    def _draw_summary(self, surface: pygame.Surface) -> None:
        w, h = surface.get_width(), surface.get_height()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((*colors.CANVAS, 200))
        surface.blit(overlay, (0, 0))

        elapsed_s = (pygame.time.get_ticks() - self._session_start_ms) // 1000
        mins, secs = divmod(elapsed_s, 60)
        visited = len(self._steps_visited)

        lines = [
            (
                "Word Weight Factory — podsumowanie",
                get_font_px(_SUMMARY_TITLE_PX, "semibold"),
                colors.TEXT,
            ),
            (f"Czas sesji: {mins} min {secs} s", get_font_px(_SUMMARY_BODY_PX), colors.TEXT_2),
            (f"Odwiedzone kroki: {visited} z 5", get_font_px(_SUMMARY_BODY_PX), colors.TEXT_2),
            ("", None, colors.TEXT_3),
            (
                "Naciśnij dowolny klawisz lub kliknij",
                get_font_px(_SUMMARY_HINT_PX),
                colors.TEXT_3,
            ),
        ]
        content_h = sum(font.get_height() + 10 if font else 12 for _, font, _ in lines) - 10
        panel = pygame.Rect(0, 0, 560, content_h + 2 * _SUMMARY_PAD)
        panel.center = (w // 2, h // 2)
        pygame.draw.rect(surface, colors.SURFACE, panel, border_radius=12)
        pygame.draw.rect(surface, colors.LINE, panel, 1, border_radius=12)

        y = panel.top + _SUMMARY_PAD
        for text, font, color in lines:
            if font is None:
                y += 12
                continue
            rendered = font.render(text, True, color)
            surface.blit(rendered, (panel.centerx - rendered.get_width() // 2, y))
            y += font.get_height() + 10

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, 30 + self._tab_switches * 5)
        session = SessionResult(
            task_name="word_weight_factory",
            participant_id=self._pm.load().device_uuid,
            session_id="sandbox_session",
            total_trials=3,
            correct_trials=min(3, self._tab_switches),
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


def _offset_mouse(event: pygame.event.Event, dx: int = 0, dy: int = 0) -> pygame.event.Event:
    d = dict(event.__dict__)
    if "pos" in d:
        x, y = d["pos"]
        d["pos"] = (x + dx, y + dy)
    return pygame.event.Event(event.type, d)
