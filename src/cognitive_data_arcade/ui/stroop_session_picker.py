from __future__ import annotations

import contextlib
import csv
import datetime
from dataclasses import dataclass
from pathlib import Path

import pygame

from cognitive_data_arcade.data.lesson_catalogue import lesson_label
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.analysis_layout import fmt_ms, fmt_pct, fmt_signed_ms
from cognitive_data_arcade.ui.session_list import (
    HIST_X,
    Column,
    draw_session_list,
    hit_row,
    scroll_to,
)
from cognitive_data_arcade.ui.stroop_analysis_scene import STROOP_LESSON
from cognitive_data_arcade.ui.widgets import draw_eyebrow, draw_key_hints

_N_BINS = 8
_FOOTER_Y = 740


@dataclass
class _SessionEntry:
    csv_path: Path
    date_str: str
    avg_rt: float
    stroop_effect: float  # incongruent_avg − congruent_avg (ms)
    accuracy: float
    n_trials: int
    n_correct: int
    bins: list[float]


class StroopSessionPickerScene(Scene):
    def __init__(
        self,
        sessions_dir: Path,
        strings: Strings,
        profile_manager: ProfileManager,
    ) -> None:
        self._sessions_dir = sessions_dir
        self._strings = strings
        self._pm = profile_manager
        self._selected = 0
        self._first = 0  # index of the topmost visible session
        self._done = False
        self._next: Scene | None = None
        pygame.font.init()
        self._font_title = get_font_px(24, "semibold")
        self._font_empty = get_font_px(16)
        self._sessions = self._load_sessions()

    # ── data loading ──────────────────────────────────────────────────────────

    def _load_sessions(self) -> list[_SessionEntry]:
        if not self._sessions_dir.exists():
            return []
        paths = sorted(
            self._sessions_dir.glob("*.csv"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        entries: list[_SessionEntry] = []
        for path in paths:
            with contextlib.suppress(Exception):
                entries.append(self._parse(path))
        return entries

    def _parse(self, path: Path) -> _SessionEntry:
        with path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            raise ValueError("empty")
        rts_by_cond: dict[str, list[float]] = {
            "congruent": [],
            "neutral": [],
            "incongruent": [],
        }
        all_rts: list[float] = []
        n_trials = len(rows)
        n_correct = sum(1 for r in rows if str(r["correct"]).lower() in ("true", "1"))
        for r in rows:
            try:
                rt = float(r["reaction_time_ms"])
            except (KeyError, ValueError):
                continue
            if rt > 0:
                all_rts.append(rt)
                cond = r.get("condition", "")
                if cond in rts_by_cond:
                    rts_by_cond[cond].append(rt)
        avg_rt = sum(all_rts) / len(all_rts) if all_rts else float("nan")
        accuracy = n_correct / n_trials if n_trials else 0.0
        cong = rts_by_cond["congruent"]
        incong = rts_by_cond["incongruent"]
        cong_avg = sum(cong) / len(cong) if cong else float("nan")
        incong_avg = sum(incong) / len(incong) if incong else float("nan")
        stroop_effect = incong_avg - cong_avg  # propagates nan correctly
        date_str = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d")
        return _SessionEntry(
            csv_path=path,
            date_str=date_str,
            avg_rt=avg_rt,
            stroop_effect=stroop_effect,
            accuracy=accuracy,
            n_trials=n_trials,
            n_correct=n_correct,
            bins=self._bins(all_rts),
        )

    def _bins(self, rts: list[float]) -> list[float]:
        if not rts:
            return [0.0] * _N_BINS
        lo, hi = min(rts), max(rts)
        if lo == hi:
            return [1.0] + [0.0] * (_N_BINS - 1)
        span = hi - lo
        counts = [0] * _N_BINS
        for rt in rts:
            idx = min(int((rt - lo) / span * _N_BINS), _N_BINS - 1)
            counts[idx] += 1
        peak = max(counts) or 1
        return [c / peak for c in counts]

    # ── Scene interface ───────────────────────────────────────────────────────

    def _select(self, idx: int) -> None:
        """Select session *idx* (clamped) and scroll so its row is visible."""
        n = len(self._sessions)
        self._selected = min(max(0, idx), max(0, n - 1))
        self._first = scroll_to(self._selected, self._first, n)

    def handle_event(self, event: pygame.event.Event) -> None:
        n = len(self._sessions)
        if event.type == pygame.MOUSEMOTION:
            idx = hit_row(event.pos, self._first, n)
            if idx is not None:
                self._selected = idx
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            idx = hit_row(event.pos, self._first, n)
            if idx is not None:
                self._selected = idx
                self._open_analysis()
            return
        if event.type == pygame.MOUSEWHEEL:
            self._select(self._selected - event.y)
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_UP:
            self._select(self._selected - 1)
        elif event.key == pygame.K_DOWN:
            self._select(self._selected + 1)
        elif event.key == pygame.K_RETURN and self._sessions:
            self._open_analysis()
        elif event.key == pygame.K_ESCAPE:
            self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        if not self._done:
            return None
        if self._next is not None:
            # The analysis comes back to this picker, so the hand-off is one-shot: a picker
            # left done would send the game loop straight back to the analysis.
            nxt, self._next, self._done = self._next, None, False
            return nxt
        from cognitive_data_arcade.ui.menu import LessonMenuScene

        return LessonMenuScene(self._pm, self._strings)

    # ── private helpers ───────────────────────────────────────────────────────

    def _open_analysis(self) -> None:
        from cognitive_data_arcade.analytics.stroop_analysis import (
            build_stroop_chart,
            load_session,
            session_stats,
        )
        from cognitive_data_arcade.ui.analysis_layout import chart_colors, render_chart
        from cognitive_data_arcade.ui.stroop_analysis_scene import StroopAnalysisScene

        s = self._strings
        entry = self._sessions[self._selected]
        df = load_session(entry.csv_path)
        stats = session_stats(df)
        # The chart lists the conditions bottom to top: incongruent, neutral, congruent.
        congruent, neutral, incongruent = chart_colors(3)
        fig = build_stroop_chart(
            df,
            labels=(s.cond_incongruent, s.cond_neutral, s.cond_congruent),
            xlabel=s.chart_mean_rt_axis,
            colors=(incongruent, neutral, congruent),
        )
        chart = render_chart(fig)
        self._next = StroopAnalysisScene(chart, stats, self._strings, back_scene=self)
        self._done = True

    # ── draw ─────────────────────────────────────────────────────────────────

    def _columns(self) -> list[Column]:
        s = self._strings
        return [
            Column(s.col_date, 40),
            Column(s.col_mean_rt, 200),
            Column(s.label_stroop_effect, 360),
            Column(s.col_accuracy, 540),
            Column(s.col_distribution, HIST_X),
        ]

    def _cells(self, entry: _SessionEntry) -> list[str]:
        return [
            entry.date_str,
            fmt_ms(entry.avg_rt),
            fmt_signed_ms(entry.stroop_effect),
            fmt_pct(entry.accuracy),
        ]

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w, h = surface.get_size()
        s = self._strings
        eyebrow = s.analysis_eyebrow_fmt.format(
            num=lesson_label(STROOP_LESSON), game=s.stroop_title
        )
        draw_eyebrow(surface, (24, 24), eyebrow)
        surface.blit(self._font_title.render(s.stroop_picker_title, True, colors.TEXT), (24, 44))
        if not self._sessions:
            msg = self._font_empty.render(s.stroop_picker_no_sessions, True, colors.TEXT_2)
            surface.blit(msg, msg.get_rect(center=(w // 2, h // 2)))
            draw_key_hints(surface, (w // 2, _FOOTER_Y), s.session_list_key_hints[-1:])
            return
        draw_session_list(
            surface,
            self._columns(),
            [self._cells(e) for e in self._sessions],
            [e.bins for e in self._sessions],
            self._selected,
            self._first,
        )
        draw_key_hints(surface, (w // 2, _FOOTER_Y), s.session_list_key_hints)
