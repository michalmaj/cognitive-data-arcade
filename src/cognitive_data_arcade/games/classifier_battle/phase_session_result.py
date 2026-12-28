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
from cognitive_data_arcade.games.classifier_battle.phase_draw import (  # noqa: E402
    ENTER_KEYS,
    TOTAL_ROUNDS,
)
from cognitive_data_arcade.games.classifier_battle.phase_round_result import (  # noqa: E402
    CLF_NAMES,
)
from cognitive_data_arcade.ui.lab_panel import draw_key_value  # noqa: E402
from cognitive_data_arcade.ui.round_bar import (  # noqa: E402
    Column,
    button_row,
    draw_round_bar,
    draw_table,
)
from cognitive_data_arcade.ui.widgets import draw_button, draw_eyebrow  # noqa: E402

TITLE = "Classifier Battle — wyniki sesji"
_SIDE = 24
_CHART_CARD = pygame.Rect(_SIDE, 144, 1024 - 2 * _SIDE, 264)
_CHART_SIZE = (_CHART_CARD.w - 16, _CHART_CARD.h - 16)
_TABLE_POS = (_SIDE + 16, 428)
_BUTTON_Y = 768 - _SIDE - 44
_CARD_RADIUS = 12
_DPI = 96
_COLUMNS = (
    Column("Runda", 60, "left"),
    Column("Scenariusz", 240, "left"),
    Column("Ty", 80, "right"),
    Column("Najlepszy algorytm", 200, "left"),
    Column("Różnica", 100, "right"),
)


def _signed_pct(value: float) -> str:
    """A difference in whole percent with its sign; a bare "0%" when it rounds to zero."""
    pct = round(value * 100)
    if pct == 0:
        return "0%"
    return f"+{pct}%" if pct > 0 else f"−{-pct}%"


class PhaseSessionResultScene(Scene):
    def __init__(
        self,
        session_score: int,
        round_results: list[dict],
        pm=None,
        strings=None,
    ) -> None:
        self._session_score = session_score
        self._round_results = round_results
        self._pm = pm
        self._strings = strings
        self._done = False
        self._next: Scene | None = None
        self._chart_surf = self._render_chart()

    def _render_chart(self) -> pygame.Surface:
        labels = [f"R{r['round_idx'] + 1}" for r in self._round_results]
        player_accs = [r["player_acc"] * 100 for r in self._round_results]
        knn_accs = [r["clf_accs"].get("knn", 0) * 100 for r in self._round_results]
        mean_knn = sum(knn_accs) / len(knn_accs) if knn_accs else 0

        w, h = _CHART_SIZE
        fig, ax = plt.subplots(figsize=(w / _DPI, h / _DPI), dpi=_DPI, layout="tight")
        ax.bar(labels, player_accs, color=mpl_color(colors.ACCENT_LIGHT), width=0.5, label="Ty")
        ax.axhline(
            mean_knn,
            color=mpl_color(colors.TEXT_3),
            linestyle="--",
            linewidth=1,
            label="KNN (średnia)",
        )
        ax.set_ylim(0, 105)
        ax.set_ylabel("Dokładność (%)")
        style_axes(ax)
        ax.legend(
            frameon=False,
            labelcolor=mpl_color(colors.TEXT_2),
            loc="lower right",
            bbox_to_anchor=(1.0, 1.0),
            ncol=2,
        )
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
                from cognitive_data_arcade.games.classifier_battle.phase_draw import start_session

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

        total = len(self._round_results)
        correct = sum(1 for r in self._round_results if r.get("player_acc", 0) >= 0.5)
        ap = min(100, self._session_score // 10)
        session = SessionResult(
            task_name="classifier_battle",
            participant_id=self._pm.load().device_uuid,
            session_id="classifier_battle_session",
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
        rows: list[tuple[str, ...]] = []
        for r in self._round_results:
            best_key = max(r["clf_accs"], key=r["clf_accs"].get)
            best_acc = r["clf_accs"][best_key]
            rows.append(
                (
                    str(r["round_idx"] + 1),
                    r["scenario_name"],
                    f"{r['player_acc']:.0%}",
                    f"{CLF_NAMES.get(best_key, best_key)} {best_acc:.0%}",
                    _signed_pct(r["player_acc"] - best_acc),
                )
            )
        return rows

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

        draw_table(surface, _TABLE_POS, _COLUMNS, self._rows(), key_col=2)

        replay, finish = self._buttons()
        draw_button(surface, replay.topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, finish.topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
