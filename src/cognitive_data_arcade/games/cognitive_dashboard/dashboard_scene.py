from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.cognitive_dashboard.config import MINI_TRIALS
from cognitive_data_arcade.games.cognitive_dashboard.profile import cognitive_profile
from cognitive_data_arcade.games.cognitive_dashboard.session import DashboardSession, TaskResult
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.analysis_layout import fmt_signed_ms
from cognitive_data_arcade.ui.widgets import (
    button_size,
    draw_button,
    draw_eyebrow,
    draw_key_hints,
    draw_mark,
    key_hints_size,
)

_W, _H = 1024, 768
_FOOTER_Y = _H - 28

# The four task colours mean "which task", so they stay distinct (all from tokens).
_TASK_COLORS = (
    colors.LAB,
    colors.mix(colors.ACCENT_LIGHT, colors.ERROR, 0.5),
    colors.PUZZLE,
    colors.DONE,
)
_TASK_NAMES = ("Reaction Time", "Stroop", "Flanker", "Go/No-Go")

# The dashboard is Polish-only (as before the restyle), so its copy lives here.
_HEADER_HINTS = (("Esc", "pauza"),)
_FOOTER_HINTS = (("←→↑↓", "wybierz"), ("Enter", "zagraj / szczegóły"))
_OVERLAY_HINTS = (("Esc", "zamknij"), ((), "lub kliknij poza panelem"))
_FINISH = ("Zakończ", "Q")
_WHAT_IF = "Co by było gdyby?"
_SYNTHETIC = ("Wygeneruj dane losowe", "S")

_CARD_RADIUS = 10
_CARD_BAR = 4  # height of the task-colour bar along a card's top
_MARK = 24

_TILE_W, _TILE_H = 420, 190
_TILE_GAP = 40
_TILES_LEFT = (_W - 2 * _TILE_W - _TILE_GAP) // 2
_ROW1_Y = 130
_ROW2_Y = _ROW1_Y + _TILE_H + 24
_GRID_RIGHT = _TILES_LEFT + 2 * _TILE_W + _TILE_GAP
_PROFILE_Y = _ROW2_Y + _TILE_H + 22

# What-if slider constants (fixed literary ranges)
_WI_STROOP_MAX = 150.0
_WI_FLANKER_MAX = 100.0


def _card_mark_rect(card: pygame.Rect) -> pygame.Rect:
    """Where a completed task card draws its check: the top-right corner."""
    return pygame.Rect(card.right - 20 - _MARK, card.y + 20, _MARK, _MARK)


def _tile_rect(idx: int) -> pygame.Rect:
    col = idx % 2
    row = idx // 2
    x = _TILES_LEFT + col * (_TILE_W + _TILE_GAP)
    y = _ROW1_Y if row == 0 else _ROW2_Y
    return pygame.Rect(x, y, _TILE_W, _TILE_H)


def _avg_rt(rt_ms: list[float]) -> float:
    valid = [r for r in rt_ms if r > 0]
    return sum(valid) / len(valid) if valid else 0.0


def _accuracy(correct: list[bool]) -> float:
    return 100.0 * sum(correct) / len(correct) if correct else 0.0


def _effect(rt_ms: list[float], condition: list[str], a: str, b: str) -> float:
    a_rts = [r for r, c in zip(rt_ms, condition) if c == a and r > 0]
    b_rts = [r for r, c in zip(rt_ms, condition) if c == b and r > 0]
    if not a_rts or not b_rts:
        return 0.0
    return sum(b_rts) / len(b_rts) - sum(a_rts) / len(a_rts)


def _dim_overlay(surface: pygame.Surface) -> None:
    ov = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 180))
    surface.blit(ov, (0, 0))


class CognitiveDashboardScene(Scene):
    # ── Detail-panel geometry ──────────────────────────────────────
    _DP_W, _DP_H = 680, 400
    _DP_X = (_W - _DP_W) // 2
    _DP_Y = (_H - _DP_H) // 2

    # ── What-if-panel geometry ─────────────────────────────────────
    _WI_W, _WI_H = 720, 500
    _WI_X = (_W - _WI_W) // 2
    _WI_Y = (_H - _WI_H) // 2
    _WI_TRACK_W = 360
    _WI_TRACK_X = _WI_X + 220  # slider track left edge
    _WI_STROOP_Y = _WI_Y + 76
    _WI_FLANKER_Y = _WI_Y + 160
    _WI_FA_Y = _WI_Y + 244  # label row
    _WI_FA_BTN_Y = _WI_Y + 278  # buttons row (separate from label)

    def __init__(
        self,
        session: DashboardSession,
        strings: Strings,
        pm: ProfileManager,
    ) -> None:
        self._session = session
        self._strings = strings
        self._pm = pm
        self._selected = 0
        self._done = False
        self._next: Scene | None = None

        # A: detail panel
        self._detail_idx: int | None = None

        # C: what-if overlay
        self._show_what_if = False
        self._wi_stroop: float = 60.0
        self._wi_flanker: float = 40.0
        self._wi_fa: int = 0
        self._dragging: str | None = None  # "stroop" | "flanker"

        # Session completion routing
        self._session_done: bool = False
        self._next_cache: Scene | None = None

    # ── helpers ────────────────────────────────────────────────────

    def show_synthetic_button(self) -> bool:
        s = self._session
        return s.rt is None and s.stroop is None and s.flanker is None and s.gonogo is None

    def _task_result(self, idx: int) -> TaskResult | None:
        return [
            self._session.rt,
            self._session.stroop,
            self._session.flanker,
            self._session.gonogo,
        ][idx]

    def _open_what_if(self) -> None:
        self._show_what_if = True
        s = self._session
        if s.stroop:
            self._wi_stroop = max(
                0.0, _effect(s.stroop.rt_ms, s.stroop.condition, "congruent", "incongruent")
            )
        if s.flanker:
            self._wi_flanker = max(
                0.0, _effect(s.flanker.rt_ms, s.flanker.condition, "congruent", "incongruent")
            )
        if s.gonogo:
            self._wi_fa = sum(
                1 for c, ok in zip(s.gonogo.condition, s.gonogo.correct) if c == "nogo" and not ok
            )

    def _finish_rect(self) -> pygame.Rect:
        """The primary "Zakończ" button, right of the profile block."""
        w, h = button_size(*_FINISH)
        return pygame.Rect(_GRID_RIGHT - w, _PROFILE_Y + 20, w, h)

    def _wi_btn_rect(self) -> pygame.Rect:
        """The secondary "Co by było gdyby?" button, under "Zakończ"."""
        w, h = button_size(_WHAT_IF)
        return pygame.Rect(_GRID_RIGHT - w, self._finish_rect().bottom + 10, w, h)

    def _synth_rect(self) -> pygame.Rect:
        """The secondary synthetic-data button, centred under the empty grid."""
        w, h = button_size(*_SYNTHETIC)
        return pygame.Rect(_W // 2 - w // 2, _PROFILE_Y + 20, w, h)

    def _fill_synthetic(self) -> None:
        from cognitive_data_arcade.games.cognitive_dashboard.config import generate_synthetic

        synth = generate_synthetic()
        self._session.rt = synth.rt
        self._session.stroop = synth.stroop
        self._session.flanker = synth.flanker
        self._session.gonogo = synth.gonogo
        self._session.synthetic = True

    def _fa_btn_rect(self, val: int) -> pygame.Rect:
        return pygame.Rect(self._WI_TRACK_X + val * 52, self._WI_FA_BTN_Y, 44, 32)

    # ── scene protocol ─────────────────────────────────────────────

    def _launch_task(self, idx: int) -> None:
        from cognitive_data_arcade.engine.pause import PausableGame
        from cognitive_data_arcade.games.cognitive_dashboard.info import get_game_info
        from cognitive_data_arcade.games.cognitive_dashboard.mini_tasks import (
            MiniFlankerScene,
            MiniGoNoGoScene,
            MiniRTScene,
            MiniStroopScene,
        )

        s = self._session
        pm, strings = self._pm, self._strings

        def back() -> Scene:
            def make_dash() -> Scene:
                inner = CognitiveDashboardScene(s, strings, pm)
                return PausableGame(inner, get_game_info(strings), make_dash, strings, pm)

            return make_dash()

        scene_factories = [
            lambda: MiniRTScene(s, back),
            lambda: MiniStroopScene(s, back),
            lambda: MiniFlankerScene(s, back),
            lambda: MiniGoNoGoScene(s, back),
        ]

        def make_pausable() -> Scene:
            inner = scene_factories[idx]()
            return PausableGame(inner, get_game_info(strings), make_pausable, strings, pm)

        self._next = make_pausable()
        self._done = True

    def handle_event(self, event: pygame.event.Event) -> None:
        # ── Detail panel open — intercept all input ────────────────
        if self._detail_idx is not None:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self._detail_idx = None
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                panel = pygame.Rect(self._DP_X, self._DP_Y, self._DP_W, self._DP_H)
                if not panel.collidepoint(event.pos):
                    self._detail_idx = None
            return

        # ── What-if overlay open ───────────────────────────────────
        if self._show_what_if:
            self._handle_what_if_event(event)
            return

        # ── Normal dashboard events ────────────────────────────────
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                self._selected = max(0, self._selected - 1)
            elif event.key == pygame.K_RIGHT:
                self._selected = min(3, self._selected + 1)
            elif event.key == pygame.K_UP:
                self._selected = max(0, self._selected - 2)
            elif event.key == pygame.K_DOWN:
                self._selected = min(3, self._selected + 2)
            elif event.key == pygame.K_RETURN:
                result = self._task_result(self._selected)
                if result is not None:
                    self._detail_idx = self._selected
                else:
                    self._launch_task(self._selected)
            elif event.key == pygame.K_s and self.show_synthetic_button():
                self._fill_synthetic()
            elif event.key == pygame.K_q and self._session.is_complete():
                self._session_done = True
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._session.is_complete() and self._finish_rect().collidepoint(event.pos):
                self._session_done = True
                return
            if self.show_synthetic_button() and self._synth_rect().collidepoint(event.pos):
                self._fill_synthetic()
                return
            if self._session.is_complete() and self._wi_btn_rect().collidepoint(event.pos):
                self._open_what_if()
                return
            for i in range(4):
                if _tile_rect(i).collidepoint(event.pos):
                    self._selected = i
                    result = self._task_result(i)
                    if result is not None:
                        self._detail_idx = i
                    else:
                        self._launch_task(i)
                    return

    def _handle_what_if_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._show_what_if = False
            self._dragging = None
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            # FA count buttons
            for val in range(3):
                if self._fa_btn_rect(val).collidepoint(pos):
                    self._wi_fa = val
                    return
            # Slider tracks
            for name, slider_y in [("stroop", self._WI_STROOP_Y), ("flanker", self._WI_FLANKER_Y)]:
                track = pygame.Rect(self._WI_TRACK_X, slider_y + 8, self._WI_TRACK_W, 12)
                if track.collidepoint(pos):
                    self._dragging = name
                    self._apply_slider(name, pos[0])
                    return
            # Click outside panel → close
            if not pygame.Rect(self._WI_X, self._WI_Y, self._WI_W, self._WI_H).collidepoint(pos):
                self._show_what_if = False
                self._dragging = None
        elif event.type == pygame.MOUSEMOTION and self._dragging:
            self._apply_slider(self._dragging, event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._dragging = None

    def _apply_slider(self, name: str, mouse_x: int) -> None:
        t = max(0.0, min(1.0, (mouse_x - self._WI_TRACK_X) / self._WI_TRACK_W))
        if name == "stroop":
            self._wi_stroop = t * _WI_STROOP_MAX
        else:
            self._wi_flanker = t * _WI_FLANKER_MAX

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done or self._session_done

    def next_scene(self) -> Scene | None:
        if self._session_done:
            if self._next_cache is None:
                self._next_cache = self._build_next_scene()
            return self._next_cache
        return self._next

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        tasks = [
            self._session.rt,
            self._session.stroop,
            self._session.flanker,
            self._session.gonogo,
        ]
        completed = sum(1 for t in tasks if t is not None)
        ap = completed * 20
        if not self._session.synthetic:
            ap += 20  # bonus for real data
        ap = min(100, ap)

        session = SessionResult(
            task_name="cognitive_dashboard",
            participant_id=self._pm.load().device_uuid,
            session_id="dashboard_session",
            total_trials=4,
            correct_trials=min(completed, 4),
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

    # ── draw ───────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        title = get_font_px(24, "semibold").render("Cognitive Dashboard", True, colors.TEXT)
        surface.blit(title, (_TILES_LEFT, 64))
        hints_w, _ = key_hints_size(_HEADER_HINTS)
        header_y = 64 + title.get_height() // 2
        draw_key_hints(surface, (_GRID_RIGHT - hints_w // 2, header_y), _HEADER_HINTS)

        for i in range(4):
            self._draw_tile(surface, i)

        if self._session.is_complete():
            self._draw_profile(surface)
        elif self.show_synthetic_button():
            label, key = _SYNTHETIC
            draw_button(surface, self._synth_rect().topleft, label, "secondary", key)

        # Overlays are drawn last, on top of everything, with their own key hints.
        if self._detail_idx is None and not self._show_what_if:
            draw_key_hints(surface, (_W // 2, _FOOTER_Y), _FOOTER_HINTS)
            return
        _dim_overlay(surface)
        if self._detail_idx is not None:
            self._draw_detail_panel(surface, self._detail_idx)
        else:
            self._draw_what_if_panel(surface)
        draw_key_hints(surface, (_W // 2, _FOOTER_Y), _OVERLAY_HINTS)

    @staticmethod
    def _draw_card(
        surface: pygame.Surface,
        rect: pygame.Rect,
        bar: colors.RGB | None,
        radius: int,
        outline: colors.RGB = colors.LINE,
        outline_w: int = 1,
    ) -> None:
        """A SURFACE card with an optional colour bar along its rounded top edge."""
        pygame.draw.rect(surface, colors.SURFACE, rect, border_radius=radius)
        if bar is not None:
            previous = surface.get_clip()
            surface.set_clip(previous.clip(pygame.Rect(rect.x, rect.y, rect.w, _CARD_BAR)))
            pygame.draw.rect(surface, bar, rect, border_radius=radius)
            surface.set_clip(previous)
        pygame.draw.rect(surface, outline, rect, outline_w, border_radius=radius)

    # ── tile drawing ───────────────────────────────────────────────

    def _draw_tile(self, surface: pygame.Surface, idx: int) -> None:
        rect = _tile_rect(idx)
        result = self._task_result(idx)
        if idx == self._selected:
            self._draw_card(surface, rect, _TASK_COLORS[idx], _CARD_RADIUS, colors.ACCENT_LIGHT, 2)
        else:
            self._draw_card(surface, rect, _TASK_COLORS[idx], _CARD_RADIUS)

        name = get_font_px(18, "semibold").render(_TASK_NAMES[idx], True, colors.TEXT)
        surface.blit(name, (rect.x + 20, rect.y + 22))

        if result is None:
            body = f"{MINI_TRIALS} prób · jeszcze nie zagrane"
            surface.blit(
                get_font_px(15).render(body, True, colors.TEXT_2), (rect.x + 20, rect.y + 60)
            )
            action = "Enter lub klik — zagraj"
        else:
            draw_mark(surface, _card_mark_rect(rect), True)
            self._draw_tile_metrics(surface, rect, idx, result)
            action = "Enter lub klik — szczegóły"
        caption = get_font_px(13).render(action, True, colors.TEXT_3)
        surface.blit(caption, (rect.x + 20, rect.bottom - 20 - caption.get_height()))

    def _draw_tile_metrics(
        self, surface: pygame.Surface, rect: pygame.Rect, idx: int, result: TaskResult
    ) -> None:
        rows = [
            ("śr. czas:", f"{_avg_rt(result.rt_ms):.0f} ms"),
            ("dokładność:", f"{_accuracy(result.correct):.0f}%"),
        ]
        if idx == 1:
            eff = _effect(result.rt_ms, result.condition, "congruent", "incongruent")
            rows.append(("efekt Stroopa:", fmt_signed_ms(eff)))
        elif idx == 2:
            eff = _effect(result.rt_ms, result.condition, "congruent", "incongruent")
            rows.append(("efekt flankera:", fmt_signed_ms(eff)))
        elif idx == 3:
            fa = sum(1 for c, ok in zip(result.condition, result.correct) if c == "nogo" and not ok)
            rows.append(("fałszywe alarmy:", str(fa)))

        label_font, value_font = get_font_px(15), get_font_px(15, "semibold")
        y = rect.y + 60
        for label, value in rows:
            lbl = label_font.render(label, True, colors.TEXT_2)
            surface.blit(lbl, (rect.x + 20, y))
            val = value_font.render(value, True, colors.TEXT)
            surface.blit(val, (rect.x + 20 + lbl.get_width() + 6, y))
            y += 26

    def _draw_profile(self, surface: pygame.Surface) -> None:
        draw_eyebrow(surface, (_TILES_LEFT, _PROFILE_Y), "Wyniki tej sesji")
        font = get_font_px(15)
        for i, line in enumerate(cognitive_profile(self._session)):
            txt = font.render(line, True, colors.TEXT_2)
            surface.blit(txt, (_TILES_LEFT, _PROFILE_Y + 22 + i * 22))
        label, key = _FINISH
        draw_button(surface, self._finish_rect().topleft, label, "primary", key)
        draw_button(surface, self._wi_btn_rect().topleft, _WHAT_IF, "secondary")

    # ── Detail panel (A) ───────────────────────────────────────────

    def _draw_detail_panel(self, surface: pygame.Surface, idx: int) -> None:
        result = self._task_result(idx)
        if result is None:
            return

        px, py, pw, ph = self._DP_X, self._DP_Y, self._DP_W, self._DP_H
        self._draw_card(surface, pygame.Rect(px, py, pw, ph), _TASK_COLORS[idx], 12)
        draw_eyebrow(surface, (px + 24, py + 20), "Próba po próbie")
        title = get_font_px(20, "semibold").render(_TASK_NAMES[idx], True, colors.TEXT)
        surface.blit(title, (px + 24, py + 38))

        # Chart area
        chart_x = px + 48
        chart_y = py + 86
        chart_w = pw - 120
        chart_h = 220
        base = chart_y + chart_h
        small = get_font_px(13)

        valid_rts = [r for r in result.rt_ms if r > 0]
        max_rt = max(valid_rts, default=800.0)
        max_rt = max(max_rt * 1.1, 200.0)  # 10% headroom above tallest bar

        n = len(result.rt_ms)
        slot_w = chart_w // n
        bar_w = max(8, slot_w - 6)

        # Axes
        pygame.draw.line(surface, colors.LINE, (chart_x, base), (chart_x + chart_w, base), 1)
        pygame.draw.line(surface, colors.LINE, (chart_x, chart_y), (chart_x, base), 1)

        # Average RT line
        if valid_rts:
            avg = sum(valid_rts) / len(valid_rts)
            avg_y = base - int(avg / max_rt * chart_h)
            pygame.draw.line(
                surface, colors.TEXT_2, (chart_x, avg_y), (chart_x + chart_w, avg_y), 1
            )
            avg_lbl = small.render(f"śr. {avg:.0f}", True, colors.TEXT_2)
            surface.blit(avg_lbl, (chart_x + chart_w + 6, avg_y - avg_lbl.get_height() // 2))

        color_fn = self._bar_color_fn(idx)

        for i, (rt, cond, ok) in enumerate(zip(result.rt_ms, result.condition, result.correct)):
            bx = chart_x + i * slot_w + (slot_w - bar_w) // 2
            color = color_fn(cond, rt, ok)

            if rt <= 0:
                # A stub where no key was pressed (a timeout, a miss or a withheld no-go)
                stub_h = 10
                by = base - stub_h
                pygame.draw.rect(surface, color, (bx, by, bar_w, stub_h), border_radius=2)
                tag = small.render("brak", True, color)
                surface.blit(tag, (bx + bar_w // 2 - tag.get_width() // 2, by - tag.get_height()))
            else:
                bar_h = max(4, int(rt / max_rt * chart_h))
                by = base - bar_h
                pygame.draw.rect(surface, color, (bx, by, bar_w, bar_h), border_radius=2)
                if bar_h > 28:
                    val = small.render(f"{rt:.0f}", True, colors.CANVAS)
                    surface.blit(val, (bx + bar_w // 2 - val.get_width() // 2, by + 4))

            num = small.render(str(i + 1), True, colors.TEXT_3)
            surface.blit(num, (bx + bar_w // 2 - num.get_width() // 2, base + 4))

        self._draw_detail_legend(surface, idx, px + 24, py + ph - 40)

    def _bar_color_fn(self, idx: int):
        """Return a callable (cond, rt, ok) -> RGB for bar colouring."""
        if idx == 0:  # RT: an answer in time, or none
            return lambda cond, rt, ok: colors.ACCENT_LIGHT if ok else colors.TEXT_3
        if idx in (1, 2):  # Stroop, Flanker: congruent vs incongruent, as in their analyses
            return lambda cond, rt, ok: colors.ACCENT_LIGHT if cond == "congruent" else colors.LAB
        # Go/No-Go: correct (hit, correct rejection) vs wrong (miss, false alarm)
        return lambda cond, rt, ok: colors.DONE if ok else colors.ERROR

    def _draw_detail_legend(self, surface: pygame.Surface, idx: int, x: int, y: int) -> None:
        legend: list[tuple[colors.RGB, str]]
        if idx == 0:
            legend = [(colors.ACCENT_LIGHT, "odpowiedź"), (colors.TEXT_3, "brak odpowiedzi")]
        elif idx in (1, 2):
            legend = [(colors.ACCENT_LIGHT, "zgodne"), (colors.LAB, "niezgodne")]
        else:
            legend = [
                (colors.DONE, "trafienie / poprawne odrzucenie"),
                (colors.ERROR, "pominięcie / fałszywy alarm"),
            ]
        font = get_font_px(13)
        for color, label in legend:
            pygame.draw.rect(surface, color, (x, y + 3, 12, 12), border_radius=2)
            text = font.render(label, True, colors.TEXT_2)
            surface.blit(text, (x + 18, y + 9 - text.get_height() // 2))
            x += 18 + text.get_width() + 24

    # ── What-if panel (C) ──────────────────────────────────────────

    def _draw_what_if_panel(self, surface: pygame.Surface) -> None:
        px, py, pw, ph = self._WI_X, self._WI_Y, self._WI_W, self._WI_H
        self._draw_card(surface, pygame.Rect(px, py, pw, ph), None, 12)
        draw_eyebrow(surface, (px + 24, py + 20), _WHAT_IF)
        intro = "Przesuń suwaki i zobacz, jak zmieniłyby się wyniki."
        surface.blit(get_font_px(15).render(intro, True, colors.TEXT_2), (px + 24, py + 40))

        # Real session values for markers
        s = self._session
        real_stroop = (
            max(0.0, _effect(s.stroop.rt_ms, s.stroop.condition, "congruent", "incongruent"))
            if s.stroop
            else None
        )
        real_flanker = (
            max(0.0, _effect(s.flanker.rt_ms, s.flanker.condition, "congruent", "incongruent"))
            if s.flanker
            else None
        )
        real_fa = (
            sum(1 for c, ok in zip(s.gonogo.condition, s.gonogo.correct) if c == "nogo" and not ok)
            if s.gonogo
            else None
        )

        # Sliders
        self._draw_slider(
            surface,
            "stroop",
            "Efekt Stroopa",
            self._WI_STROOP_Y,
            self._wi_stroop,
            _WI_STROOP_MAX,
            real_stroop,
        )
        self._draw_slider(
            surface,
            "flanker",
            "Efekt flankera",
            self._WI_FLANKER_Y,
            self._wi_flanker,
            _WI_FLANKER_MAX,
            real_flanker,
        )

        # Go/No-Go false alarms — label on its own line, choices on the row below
        fa_lbl = get_font_px(13, "medium").render("Fałszywe alarmy (Go/No-Go)", True, colors.TEXT_2)
        surface.blit(fa_lbl, (px + 24, self._WI_FA_Y + 6))
        chip_font = get_font_px(15, "semibold")
        for val in range(3):
            btn = self._fa_btn_rect(val)
            if val == self._wi_fa:
                pygame.draw.rect(surface, colors.ACCENT_BG, btn, border_radius=6)
                pygame.draw.rect(surface, colors.ACCENT_LIGHT, btn, 2, border_radius=6)
                num = chip_font.render(str(val), True, colors.TEXT)
            else:
                pygame.draw.rect(surface, colors.SURFACE_2, btn, border_radius=6)
                num = chip_font.render(str(val), True, colors.TEXT_2)
            surface.blit(num, num.get_rect(center=btn.center))
        if real_fa is not None:
            note = get_font_px(13).render(f"Twój wynik: {real_fa}", True, colors.PUZZLE)
            note_y = self._fa_btn_rect(0).centery - note.get_height() // 2
            surface.blit(note, (self._WI_TRACK_X + 3 * 52 + 10, note_y))

        # Separator
        sep_y = self._WI_FA_BTN_Y + 48
        pygame.draw.line(surface, colors.LINE, (px + 24, sep_y), (px + pw - 24, sep_y), 1)

        # Hypothetical profile
        prof_y = sep_y + 16
        draw_eyebrow(surface, (px + 24, prof_y), "Jak by się zmieniły wyniki")
        font = get_font_px(15)
        for i, line in enumerate(
            self._hypothetical_profile(self._wi_stroop, self._wi_flanker, self._wi_fa)
        ):
            surface.blit(font.render(line, True, colors.TEXT), (px + 24, prof_y + 22 + i * 24))

    def _draw_slider(
        self,
        surface: pygame.Surface,
        name: str,
        label: str,
        y: int,
        value: float,
        max_val: float,
        real_val: float | None,
    ) -> None:
        """An EDA-style slider: SURFACE_2 track, ACCENT fill and thumb, PUZZLE "your result"."""
        ty = y + 13  # track centre, inside the click area of `_handle_what_if_event`
        lbl = get_font_px(13, "medium").render(label, True, colors.TEXT_2)
        surface.blit(lbl, (self._WI_X + 24, ty - lbl.get_height() // 2))

        tx, tw = self._WI_TRACK_X, self._WI_TRACK_W
        pygame.draw.rect(surface, colors.SURFACE_2, (tx, ty - 2, tw, 4), border_radius=2)
        fill_w = int(value / max_val * tw)
        if fill_w > 0:
            pygame.draw.rect(surface, colors.ACCENT, (tx, ty - 2, fill_w, 4), border_radius=2)

        # The real session value: a PUZZLE tick on the track (kept on the track when larger)
        if real_val is not None:
            mx = tx + int(min(real_val, max_val) / max_val * tw)
            pygame.draw.line(surface, colors.PUZZLE, (mx, ty - 12), (mx, ty + 12), 2)
            rl = get_font_px(13).render(f"Twój wynik: {real_val:.0f} ms", True, colors.PUZZLE)
            rlx = max(tx, min(mx - rl.get_width() // 2, tx + tw - rl.get_width()))
            surface.blit(rl, (rlx, ty + 16))

        pygame.draw.circle(surface, colors.ACCENT, (tx + fill_w, ty), 8)
        val_lbl = get_font_px(15).render(f"{value:.0f} ms", True, colors.TEXT)
        surface.blit(val_lbl, (tx + tw + 14, ty - val_lbl.get_height() // 2))

    @staticmethod
    def _hypothetical_profile(stroop_eff: float, flanker_eff: float, fa: int) -> list[str]:
        return [
            f"Efekt Stroopa: {stroop_eff:+.0f} ms",
            f"Efekt flankera: {flanker_eff:+.0f} ms",
            f"Fałszywe alarmy: {fa}",
        ]
