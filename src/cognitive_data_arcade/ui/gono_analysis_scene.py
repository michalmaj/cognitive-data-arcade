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
    fmt_num,
    fmt_pct,
    render_chart,
)

GONO_LESSON = 9


class GoNoGoAnalysisScene(Scene):
    """One Go/No-Go session: the four response kinds, their rates, d' and hit RT."""

    def __init__(
        self,
        csv_path: Path,
        strings: Strings,
        back_scene: Scene,
    ) -> None:
        from cognitive_data_arcade.analytics import gono_analysis

        s = strings
        df = gono_analysis.load_session(csv_path)
        self._stats = gono_analysis.session_stats(df)
        # Correct responses (hits, correct rejections) in DONE, wrong ones in ERROR.
        right, wrong = mpl_color(colors.DONE), mpl_color(colors.ERROR)
        fig = gono_analysis.build_stats_chart(
            df,
            labels=(s.gono_hits, s.gono_misses, s.gono_false_alarms, s.gono_correct_rejections),
            title="",
            ylabel=s.stat_count_axis,
            colors=(right, wrong, wrong, right),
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
        return [
            StatTile(s.stat_hit_rate, fmt_pct(st["hit_rate"])),
            StatTile(s.stat_fa_rate, fmt_pct(st["false_alarm_rate"])),
            StatTile(s.gono_misses, fmt_pct(st["miss_rate"])),
            StatTile(s.gono_correct_rejections, fmt_pct(st["correct_rejection_rate"])),
            StatTile("d'", fmt_num(st["d_prime"]), key=True),
            StatTile(s.stat_hit_rt, fmt_ms(st["mean_hit_rt_ms"])),
        ]

    def draw(self, surface: pygame.Surface) -> None:
        s = self._strings
        eyebrow = s.analysis_eyebrow_fmt.format(
            num=lesson_label(GONO_LESSON), game="Go/No-Go Guard"
        )
        draw_analysis_screen(
            surface,
            eyebrow,
            s.analysis_session_title,
            self._chart,
            self._tiles(),
            s.analysis_key_hints,
        )
