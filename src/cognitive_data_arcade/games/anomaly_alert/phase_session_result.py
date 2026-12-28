# src/cognitive_data_arcade/games/anomaly_alert/phase_session_result.py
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
from cognitive_data_arcade.engine.fonts import get_font_px  # noqa: E402
from cognitive_data_arcade.engine.scene import Scene  # noqa: E402
from cognitive_data_arcade.games.anomaly_alert.phase_round import (  # noqa: E402
    ENTER_KEYS,
    TOTAL_ROUNDS,
)
from cognitive_data_arcade.ui.lab_panel import draw_key_value  # noqa: E402
from cognitive_data_arcade.ui.round_bar import (  # noqa: E402
    Column,
    button_row,
    draw_round_bar,
    draw_table,
)
from cognitive_data_arcade.ui.widgets import draw_button, draw_eyebrow  # noqa: E402

TITLE = "Anomaly Alert — wyniki sesji"
CHART_NAMES_PL: dict[str, str] = {
    "timeseries": "Szereg czasowy",
    "barchart": "Wykres słupkowy",
    "scatter": "Wykres punktowy",
    "histogram": "Histogram",
    "boxplot": "Wykres pudełkowy",
    "heatmap": "Mapa cieplna",
}
_SIDE = 24
_CHART_CARD = pygame.Rect(_SIDE, 144, 1024 - 2 * _SIDE, 264)
_CHART_SIZE = (_CHART_CARD.w - 16, _CHART_CARD.h - 16)
_TABLE_POS = (_SIDE + 16, 428)
_BUTTON_Y = 768 - _SIDE - 44
_CARD_RADIUS = 12
_DPI = 96
_COLUMNS = (
    Column("Runda", 60, "left"),
    Column("Wykres", 180, "left"),
    Column("Trafione", 90, "right"),
    Column("Fałszywe alarmy", 130, "right"),
    Column("Bonus", 70, "right"),
    Column("Pkt", 60, "right"),
)
_MEDAL_PX = 17


def medal(total: int) -> str:
    if total >= 240:
        return "Złoto"
    if total >= 150:
        return "Srebro"
    return "Brąz"


def _build_chart(round_results: list[dict]) -> pygame.Surface:
    scores = [r["score"] for r in round_results]
    labels = [f"R{r['round_idx'] + 1}" for r in round_results]

    w, h = _CHART_SIZE
    fig, ax = plt.subplots(figsize=(w / _DPI, h / _DPI), dpi=_DPI, layout="tight")
    ax.bar(range(len(scores)), scores, color=mpl_color(colors.ACCENT_LIGHT), width=0.5)
    for level in (20, 40):
        ax.axhline(level, color=mpl_color(colors.TEXT_3), linewidth=1, linestyle="--")
    ax.set_xticks(range(len(scores)), labels)
    ax.set_ylim(0, 55)
    ax.set_ylabel("Pkt")
    style_axes(ax)
    return figure_to_surface(fig, _CHART_SIZE)


class PhaseSessionResultScene(Scene):
    def __init__(self, round_results: list[dict], pm=None, strings=None) -> None:
        self._results = round_results
        self._pm = pm
        self._strings = strings
        self._total = sum(r["score"] for r in round_results)
        self._chart_surf = _build_chart(round_results)
        self._done = False
        self._next: Scene | None = None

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
                self._replay()

    def _replay(self) -> None:
        from cognitive_data_arcade.games.anomaly_alert.phase_round import start_session

        self._next = start_session()
        self._done = True

    def _finish(self) -> None:
        """End the session: the shared summary with points and badges comes next."""
        if not self._done:
            self._next = self._build_next_scene()
        self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, self._total // 4)
        total = len(self._results)
        correct = sum(1 for r in self._results if r.get("score", 0) >= 20)
        session = SessionResult(
            task_name="anomaly_alert",
            participant_id=self._pm.load().device_uuid,
            session_id="anomaly_session",
            total_trials=total,
            correct_trials=min(total, correct),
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

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def _rows(self) -> list[tuple[str, ...]]:
        return [
            (
                str(r["round_idx"] + 1),
                CHART_NAMES_PL.get(r["chart_type"], r["chart_type"]),
                f"{r['found']} / {r['total_anomalies']}",
                str(r["false_alarms"]),
                f"+{r['time_bonus']}" if r["time_bonus"] else "0",
                str(r["score"]),
            )
            for r in self._results
        ]

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(surface, TITLE, TOTAL_ROUNDS - 1, TOTAL_ROUNDS, self._total, finished=True)
        draw_eyebrow(surface, (_SIDE, 72), "Wynik sesji")
        value = draw_key_value(surface, (_SIDE, 92), f"{self._total} pkt")
        word = get_font_px(_MEDAL_PX, "medium").render(medal(self._total), True, colors.TEXT_2)
        surface.blit(word, (value.right + 12, value.bottom - word.get_height() - 2))

        pygame.draw.rect(surface, colors.SURFACE, _CHART_CARD, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, colors.LINE, _CHART_CARD, 1, border_radius=_CARD_RADIUS)
        surface.blit(self._chart_surf, (_CHART_CARD.x + 8, _CHART_CARD.y + 8))

        draw_table(surface, _TABLE_POS, _COLUMNS, self._rows(), key_col=5)

        replay, finish = self._buttons()
        draw_button(surface, replay.topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, finish.topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
