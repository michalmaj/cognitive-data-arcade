from __future__ import annotations

from pathlib import Path

import pygame

from cognitive_data_arcade.data.lesson_catalogue import lesson_label
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.chart import mpl_color
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.analysis_layout import (
    StatTile,
    draw_analysis_screen,
    fmt_ms,
    fmt_pct,
    render_chart,
)

RT_LESSON = 2


def _rt(value: float) -> str:
    """A reaction time in ms; "—" when there is none (a session of timeouts reports 0)."""
    return fmt_ms(value) if value > 0 else fmt_ms(float("nan"))


class AnalysisScene(Scene):
    """One Reaction Time session: the RT histogram and the summary numbers."""

    def __init__(
        self,
        chart_surface: pygame.Surface,
        stats: dict,
        strings: Strings,
        back_scene: Scene,
    ) -> None:
        self._chart = chart_surface
        self._stats = stats
        self._strings = strings
        self._back = back_scene
        self._done = False

    @classmethod
    def from_csv(cls, csv_path: Path, strings: Strings, back_scene: Scene) -> AnalysisScene:
        """Load a Reaction Time CSV and build its analysis screen with translated labels."""
        from cognitive_data_arcade.analytics.rt_analysis import (
            build_histogram,
            load_session,
            session_stats,
        )

        df = load_session(csv_path)
        fig = build_histogram(
            df,
            xlabel=strings.chart_rt_axis,
            ylabel=strings.stat_count_axis,
            color=mpl_color(colors.ACCENT_LIGHT),
        )
        return cls(render_chart(fig), session_stats(df), strings, back_scene)

    def handle_event(self, event: pygame.event.Event) -> None:
        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            or event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
        ):
            self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._back if self._done else None

    def _tiles(self) -> list[StatTile]:
        s, st = self._strings, self._stats
        return [
            StatTile(s.label_avg_rt, _rt(st["avg_rt"]), key=True),
            StatTile(s.label_median_rt, _rt(st["median_rt"])),
            StatTile(s.stat_min_rt, _rt(st["min_rt"])),
            StatTile(s.label_accuracy, fmt_pct(st["accuracy"])),
            StatTile(s.stat_correct_trials, f"{st['n_correct']} / {st['n_trials']}"),
        ]

    def draw(self, surface: pygame.Surface) -> None:
        s = self._strings
        eyebrow = s.analysis_eyebrow_fmt.format(num=lesson_label(RT_LESSON), game=s.analysis_title)
        draw_analysis_screen(
            surface,
            eyebrow,
            s.analysis_session_title,
            self._chart,
            self._tiles(),
            s.analysis_key_hints,
        )
