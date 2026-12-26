from __future__ import annotations

import pygame

from cognitive_data_arcade.data.lesson_catalogue import lesson_label
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.analysis_layout import (
    StatTile,
    draw_analysis_screen,
    fmt_ms,
    fmt_signed_ms,
)

STROOP_LESSON = 7


class StroopAnalysisScene(Scene):
    """One Stroop session: mean RT per condition, facilitation, interference and the effect."""

    def __init__(
        self,
        chart_surface: pygame.Surface,
        stats: dict[str, float],
        strings: Strings,
        back_scene: Scene,
    ) -> None:
        self._chart = chart_surface
        self._stats = stats
        self._strings = strings
        self._back = back_scene
        self._done = False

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
            StatTile(
                s.stat_mean_rt_of.format(cond=s.cond_congruent), fmt_ms(st["avg_rt_congruent"])
            ),
            StatTile(s.stat_mean_rt_of.format(cond=s.cond_neutral), fmt_ms(st["avg_rt_neutral"])),
            StatTile(
                s.stat_mean_rt_of.format(cond=s.cond_incongruent), fmt_ms(st["avg_rt_incongruent"])
            ),
            StatTile(s.label_facilitation, fmt_signed_ms(st["facilitation_ms"])),
            StatTile(s.label_interference, fmt_signed_ms(st["interference_ms"])),
            StatTile(s.label_stroop_effect, fmt_signed_ms(st["stroop_effect_ms"]), key=True),
        ]

    def draw(self, surface: pygame.Surface) -> None:
        s = self._strings
        eyebrow = s.analysis_eyebrow_fmt.format(
            num=lesson_label(STROOP_LESSON), game=s.stroop_title
        )
        draw_analysis_screen(
            surface,
            eyebrow,
            s.analysis_session_title,
            self._chart,
            self._tiles(),
            s.analysis_key_hints,
        )
