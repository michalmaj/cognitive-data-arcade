from __future__ import annotations

from pathlib import Path

import pygame

from cognitive_data_arcade.data.lesson_catalogue import lesson_label
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.analysis_layout import (
    StatTile,
    chart_colors,
    draw_analysis_screen,
    fmt_ms,
    fmt_pct,
    fmt_signed_ms,
    render_chart,
)

FLANKER_LESSON = 8


class FlankerAnalysisScene(Scene):
    """One Flanker session: mean RT and accuracy per condition, and the flanker effect."""

    def __init__(
        self,
        csv_path: Path,
        strings: Strings,
        back_scene: Scene,
    ) -> None:
        from cognitive_data_arcade.analytics import flanker_analysis

        s = strings
        df = flanker_analysis.load_session(csv_path)
        self._stats = flanker_analysis.session_stats(df)
        fig = flanker_analysis.build_comparison_chart(
            df,
            labels=(s.cond_congruent, s.cond_incongruent),
            title="",
            ylabel=s.chart_mean_rt_axis,
            colors=chart_colors(2),
        )
        self._chart = render_chart(fig)

        self._strings = strings
        self._back_scene = back_scene
        self._done = False

    def handle_event(self, event: pygame.event.Event) -> None:
        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            or event.type == pygame.KEYDOWN
            and event.key
            in (
                pygame.K_SPACE,
                pygame.K_ESCAPE,
                pygame.K_RETURN,
            )
        ):
            self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._back_scene if self._done else None

    def _tiles(self) -> list[StatTile]:
        s, st = self._strings, self._stats
        mean_of, acc_of = s.stat_mean_rt_of, s.stat_accuracy_of
        cong, incong = s.cond_congruent, s.cond_incongruent
        return [
            StatTile(mean_of.format(cond=cong), fmt_ms(st["congruent_mean_rt"])),
            StatTile(mean_of.format(cond=incong), fmt_ms(st["incongruent_mean_rt"])),
            StatTile(s.stat_flanker_effect, fmt_signed_ms(st["flanker_effect_ms"]), key=True),
            StatTile(acc_of.format(cond=cong), fmt_pct(st["congruent_accuracy"])),
            StatTile(acc_of.format(cond=incong), fmt_pct(st["incongruent_accuracy"])),
            StatTile(s.stat_accuracy_overall, fmt_pct(st["overall_accuracy"])),
        ]

    def draw(self, surface: pygame.Surface) -> None:
        s = self._strings
        eyebrow = s.analysis_eyebrow_fmt.format(
            num=lesson_label(FLANKER_LESSON), game="Flanker Arena"
        )
        draw_analysis_screen(
            surface,
            eyebrow,
            s.analysis_session_title,
            self._chart,
            self._tiles(),
            s.analysis_key_hints,
        )
