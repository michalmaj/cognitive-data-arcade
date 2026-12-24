# src/cognitive_data_arcade/games/text_tokenizer/scene.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine, TokenizerState
from cognitive_data_arcade.games.text_tokenizer.phase_frequency import PhaseFrequencyScene
from cognitive_data_arcade.games.text_tokenizer.phase_ngrams import PhaseNgramsScene
from cognitive_data_arcade.games.text_tokenizer.phase_tokenizer import PhaseTokenizerScene
from cognitive_data_arcade.games.text_tokenizer.widgets import SharedInputBar, SharedState
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    draw_key_hint,
    draw_segmented,
    key_hint_size,
    segmented_layout,
)

_W, _H = 1024, 768
_INPUT_BAR_H = 48
_NAV_H = 44  # fits the segmented tabs (35 px)
_PHASE_H = _H - _INPUT_BAR_H - _NAV_H  # 676
_EDGE = 12

_TAB_NAMES = ["1 · Tokenizer", "2 · N-gramy", "3 · Częstotliwość"]
_N_TABS = len(_TAB_NAMES)
_TAB_HINT_KEYS = ["←", "→"]
_TAB_HINT = "zmień fazę"

_SUMMARY_TITLE_PX = 20
_SUMMARY_BODY_PX = 16
_SUMMARY_HINT_PX = 13
_SUMMARY_PAD = 28


class TextTokenizerLabScene(Scene):
    def __init__(self, pm=None, strings=None) -> None:
        self._pm = pm
        self._strings = strings
        self._done = False
        self._next: Scene | None = None
        self._tab = 0
        self._tab_switches: int = 0
        self._show_summary: bool = False
        self._summary_timer: float = 0.0
        self._session_start_ms: int = pygame.time.get_ticks()
        self._tabs_visited: set = {self._tab}
        self._compute_count: int = 0

        self._state = SharedState()
        self._engine = TokenizerEngine()
        self._result: TokenizerState = self._recompute()

        self._input_bar = SharedInputBar(self._state)
        self._phases: list[Scene] = [
            PhaseTokenizerScene(self._state),
            PhaseNgramsScene(self._state),
            PhaseFrequencyScene(self._state),
        ]
        self._tab_rects: list[pygame.Rect] = []

    def current_tab(self) -> int:
        return self._tab

    def _recompute(self) -> TokenizerState:
        return self._engine.process(
            self._state.text,
            self._state.lowercase,
            self._state.rm_punct,
            self._state.rm_stops,
            self._state.lang,
            self._state.ngram_n,
        )

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._show_summary:
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                self._summary_timer = 10_001
                self._done = True
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q:
                self._show_summary = True
                self._summary_timer = 0.0
                return
            if event.key == pygame.K_RIGHT:
                self._tab = (self._tab + 1) % _N_TABS
                self._tab_switches += 1
                self._tabs_visited.add(self._tab)
                return
            if event.key == pygame.K_LEFT:
                self._tab = (self._tab - 1) % _N_TABS
                self._tab_switches += 1
                self._tabs_visited.add(self._tab)
                return

        # Tab bar click (coords in input-bar space, tab rects are within nav area)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self._tab_rects):
                adjusted_pos = (event.pos[0], event.pos[1] - _INPUT_BAR_H)
                if rect.collidepoint(adjusted_pos):
                    if i != self._tab:
                        self._tab_switches += 1
                    self._tab = i
                    return

        # Input bar (original coordinates)
        changed = self._input_bar.handle_event(event)

        # Phase events (offset y by input bar + nav height)
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            adj = _offset_mouse(event, dy=-(_INPUT_BAR_H + _NAV_H))
            self._phases[self._tab].handle_event(adj)
        elif not changed:
            self._phases[self._tab].handle_event(event)

        if changed:
            self._compute_count += 1
        self._result = self._recompute()

    def update(self, dt_ms: float = 0.0) -> None:
        if self._show_summary:
            self._summary_timer += dt_ms
            if self._summary_timer >= 10_000:
                self._done = True
            return
        self._phases[self._tab].update(dt_ms)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        if self._done and self._next is None and self._pm is not None:
            self._next = self._build_next_scene()
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)

        # Input bar (top 48px)
        self._input_bar.draw(surface)

        # Nav bar (below the input bar)
        nav_surf = pygame.Surface((_W, _NAV_H))
        nav_surf.fill(colors.CANVAS)
        pygame.draw.line(nav_surf, colors.LINE, (0, _NAV_H - 1), (_W, _NAV_H - 1))

        track, segments = segmented_layout(_TAB_NAMES, (_EDGE, 0))
        track.centery = _NAV_H // 2
        segments = [seg.move(0, track.top) for seg in segments]
        draw_segmented(nav_surf, track, segments, _TAB_NAMES, self._tab)
        self._tab_rects = segments

        hint_w, _ = key_hint_size(_TAB_HINT_KEYS, _TAB_HINT)
        draw_key_hint(
            nav_surf, (_W - _EDGE - hint_w, (_NAV_H - KEYCAP_H) // 2), _TAB_HINT_KEYS, _TAB_HINT
        )
        surface.blit(nav_surf, (0, _INPUT_BAR_H))

        # Phase content
        phase_surf = pygame.Surface((_W, _PHASE_H))
        phase_surf.fill(colors.CANVAS)
        self._phases[self._tab].draw(phase_surf, self._result)
        surface.blit(phase_surf, (0, _INPUT_BAR_H + _NAV_H))

        if self._show_summary:
            self._draw_summary(surface)

    def _draw_summary(self, surface: pygame.Surface) -> None:
        w, h = surface.get_width(), surface.get_height()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((*colors.CANVAS, 200))
        surface.blit(overlay, (0, 0))

        elapsed_s = (pygame.time.get_ticks() - self._session_start_ms) // 1000
        mins, secs = divmod(elapsed_s, 60)
        visited = len(self._tabs_visited)

        body = get_font_px(_SUMMARY_BODY_PX)
        lines = [
            (
                "Text Tokenizer Lab — podsumowanie",
                get_font_px(_SUMMARY_TITLE_PX, "semibold"),
                colors.TEXT,
            ),
            (f"Czas sesji: {mins} min {secs} s", body, colors.TEXT_2),
            (f"Odwiedzone zakładki: {visited} z 3", body, colors.TEXT_2),
            (f"Obliczenia: {self._compute_count}", body, colors.TEXT_2),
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
            task_name="text_tokenizer_lab",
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


def _offset_mouse(event: pygame.event.Event, dy: int) -> pygame.event.Event:
    d = dict(event.__dict__)
    if "pos" in d:
        x, y = d["pos"]
        d["pos"] = (x, y + dy)
    return pygame.event.Event(event.type, d)
