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
    fmt_num,
    fmt_pct,
    render_chart,
)

NBACK_LESSON = 10


class NBackAnalysisScene(Scene):
    """One N-Back session: accuracy and d' per stream, the N level and the trial count."""

    def __init__(self, csv_path: Path, strings: Strings, back_scene: Scene) -> None:
        from cognitive_data_arcade.analytics import nback_analysis

        s = strings
        df = nback_analysis.load_session(csv_path)
        self._stats = nback_analysis.session_stats(df)
        self._first_n = int(df["n_level"].iloc[0]) if len(df) else 0
        pos, let = s.nback_position, s.nback_letter
        # Position bars ACCENT_LIGHT, letter bars LAB: accuracy first, then d'.
        pos_c, let_c = mpl_color(colors.ACCENT_LIGHT), mpl_color(colors.LAB)
        fig = nback_analysis.build_chart(
            df,
            labels=(
                f"{s.col_accuracy}\n{pos}",
                f"{s.col_accuracy}\n{let}",
                f"d'\n{pos}",
                f"d'\n{let}",
            ),
            title="",
            colors=(pos_c, let_c, pos_c, let_c),
            progression_labels=(s.chart_block, s.stat_n_level, s.chart_n_progression),
            line_color=pos_c,
            stacked=True,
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

    def _n_level(self) -> str:
        """The N played; "first → last" when an adaptive session changed it."""
        final = int(self._stats["final_n_level"])
        return str(final) if final == self._first_n else f"{self._first_n} → {final}"

    def _tiles(self) -> list[StatTile]:
        s, st = self._strings, self._stats
        pos, let = s.nback_position, s.nback_letter
        return [
            StatTile(s.stat_accuracy_of.format(cond=pos), fmt_pct(st["pos_accuracy"])),
            StatTile(s.stat_accuracy_of.format(cond=let), fmt_pct(st["let_accuracy"])),
            StatTile(f"d' — {pos}", fmt_num(st["pos_dprime"]), key=True),
            StatTile(f"d' — {let}", fmt_num(st["let_dprime"])),
            StatTile(s.stat_n_level, self._n_level()),
            StatTile(s.stat_trials, str(int(st["total_trials"]))),
        ]

    def draw(self, surface: pygame.Surface) -> None:
        s = self._strings
        eyebrow = s.analysis_eyebrow_fmt.format(
            num=lesson_label(NBACK_LESSON), game=s.nback_level_title
        )
        draw_analysis_screen(
            surface,
            eyebrow,
            s.analysis_session_title,
            self._chart,
            self._tiles(),
            s.analysis_key_hints,
        )
