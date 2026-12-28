# src/cognitive_data_arcade/games/overfitting_monster/phase_session_result.py
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pygame  # noqa: E402

from cognitive_data_arcade.engine import colors  # noqa: E402
from cognitive_data_arcade.engine.chart import (  # noqa: E402
    figure_to_surface,
    mpl_color,
    style_axes,
)
from cognitive_data_arcade.engine.scene import Scene  # noqa: E402
from cognitive_data_arcade.games.overfitting_monster.phase_draw import (  # noqa: E402
    ENTER_KEYS,
    TOTAL_ROUNDS,
)
from cognitive_data_arcade.ui.lab_panel import draw_key_value, fmt_minus  # noqa: E402
from cognitive_data_arcade.ui.round_bar import (  # noqa: E402
    TABLE_ROW_H,
    Column,
    button_row,
    column_edges,
    draw_round_bar,
    draw_table,
)
from cognitive_data_arcade.ui.widgets import (  # noqa: E402
    draw_button,
    draw_eyebrow,
    draw_stars,
)

TITLE = "Overfitting Monster — wyniki sesji"
_SIDE = 24
_CHART_CARD = pygame.Rect(_SIDE, 144, 1024 - 2 * _SIDE, 264)
_CHART_SIZE = (_CHART_CARD.w - 16, _CHART_CARD.h - 16)
_TABLE_POS = (_SIDE + 16, 428)
_BUTTON_Y = 768 - _SIDE - 44
_CARD_RADIUS = 12
_DPI = 96
_COLUMNS = (
    Column("Runda", 60, "left"),
    Column("Scenariusz", 200, "left"),
    Column("k", 40, "right"),
    Column("Podział", 80, "right"),
    Column("Test", 70, "right"),
    Column("Gap", 80, "right"),
    Column("Gwiazdki", 80, "left"),
    Column("Pkt", 60, "right"),
)
_STARS_COL = 6
_TABLE_STAR = 13
_STAR_STEP = 0.13  # the stars' spacing above a bar, in bar-axis units
_STAR_LIFT = 7  # how far above a bar its stars sit, in percent


class PhaseSessionResultScene(Scene):
    def __init__(self, session_score: int, round_results: list[dict]) -> None:
        self._session_score = session_score
        self._round_results = round_results
        self._done = False
        self._next: Scene | None = None
        self._chart_surf = self._render_chart()

    def _render_chart(self) -> pygame.Surface:
        labels = [f"R{r['round_idx'] + 1}" for r in self._round_results]
        test_accs = [r["test_acc"] * 100 for r in self._round_results]

        w, h = _CHART_SIZE
        fig, ax = plt.subplots(figsize=(w / _DPI, h / _DPI), dpi=_DPI, layout="tight")
        ax.bar(range(len(labels)), test_accs, color=mpl_color(colors.ACCENT_LIGHT), width=0.5)
        # Each round's stars above its bar, as marker shapes: Inter has no star glyph.
        for i, (acc, r) in enumerate(zip(test_accs, self._round_results, strict=True)):
            for j in range(3):
                x, y = i + (j - 1) * _STAR_STEP, acc + _STAR_LIFT
                if j < r["stars"]:
                    ax.scatter(x, y, marker="*", s=90, color=mpl_color(colors.PUZZLE), zorder=3)
                else:
                    ax.scatter(
                        x,
                        y,
                        marker="*",
                        s=90,
                        facecolors="none",
                        edgecolors=mpl_color(colors.TEXT_3),
                        linewidths=0.8,
                        zorder=3,
                    )
        ax.set_xticks(range(len(labels)), labels)
        ax.set_ylim(0, 118)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_ylabel("Dokładność testowa (%)")
        style_axes(ax)
        return figure_to_surface(fig, _CHART_SIZE)

    def _buttons(self) -> list[pygame.Rect]:
        return button_row(
            [("Zagraj ponownie", None), ("Zakończ", "Enter")], 1024 - _SIDE, _BUTTON_Y
        )

    def replay_rect(self) -> pygame.Rect:
        return self._buttons()[0]

    def finish_rect(self) -> pygame.Rect:
        return self._buttons()[1]

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in ENTER_KEYS:
            self._finish()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.finish_rect().collidepoint(event.pos):
                self._finish()
            elif self.replay_rect().collidepoint(event.pos):
                from cognitive_data_arcade.games.overfitting_monster.phase_draw import (
                    start_session,
                )

                self._next = start_session()
                self._done = True

    def _finish(self) -> None:
        """End the session with no next screen: the game scene shows the summary."""
        self._next = None
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def _rows(self) -> list[tuple[str, ...]]:
        return [
            (
                str(r["round_idx"] + 1),
                r["scenario_name"],
                str(r["k"]),
                f"{r['split_pct']} / {100 - r['split_pct']}",
                f"{r['test_acc']:.0%}",
                f"{fmt_minus(r['gap'], 1)} pp",
                "",
                str(r["score"]),
            )
            for r in self._round_results
        ]

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface, TITLE, TOTAL_ROUNDS - 1, TOTAL_ROUNDS, self._session_score, finished=True
        )
        draw_eyebrow(surface, (_SIDE, 72), "Wynik sesji")
        draw_key_value(surface, (_SIDE, 92), f"{self._session_score} pkt")

        pygame.draw.rect(surface, colors.SURFACE, _CHART_CARD, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, colors.LINE, _CHART_CARD, 1, border_radius=_CARD_RADIUS)
        surface.blit(self._chart_surf, (_CHART_CARD.x + 8, _CHART_CARD.y + 8))

        draw_table(surface, _TABLE_POS, _COLUMNS, self._rows(), key_col=4)
        stars_x = column_edges(_TABLE_POS[0], _COLUMNS)[_STARS_COL][0]
        for i, r in enumerate(self._round_results):
            y = _TABLE_POS[1] + TABLE_ROW_H * (i + 1) + 2
            draw_stars(surface, (stars_x, y), r["stars"], size=_TABLE_STAR)

        replay, finish = self._buttons()
        draw_button(surface, replay.topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, finish.topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
