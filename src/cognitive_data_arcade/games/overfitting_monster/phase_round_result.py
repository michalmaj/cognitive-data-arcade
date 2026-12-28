# src/cognitive_data_arcade/games/overfitting_monster/phase_round_result.py
from __future__ import annotations

from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pygame  # noqa: E402

from cognitive_data_arcade.engine import colors  # noqa: E402
from cognitive_data_arcade.engine.chart import (  # noqa: E402
    figure_to_surface,
    mpl_color,
    style_axes,
)
from cognitive_data_arcade.engine.fonts import get_font_px  # noqa: E402
from cognitive_data_arcade.engine.scene import Scene  # noqa: E402
from cognitive_data_arcade.games.overfitting_monster.classifier import (  # noqa: E402
    compute_gap_stars,
)
from cognitive_data_arcade.games.overfitting_monster.phase_draw import (  # noqa: E402
    ENTER_KEYS,
    TOTAL_ROUNDS,
    draw_accuracy_rows,
    draw_plot_caption,
    draw_plot_card,
    draw_star_row,
    plot_rect,
    round_title,
)
from cognitive_data_arcade.games.overfitting_monster.scenarios import Scenario  # noqa: E402
from cognitive_data_arcade.games.overfitting_monster.widgets import (  # noqa: E402
    CLASS_COLORS,
    DOT_RADIUS,
)
from cognitive_data_arcade.ui.lab_panel import draw_card, draw_key_value  # noqa: E402
from cognitive_data_arcade.ui.round_bar import (  # noqa: E402
    CARD,
    COLUMN,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import draw_button, draw_mark  # noqa: E402

_FIGURE = CARD.inflate(-12, -12)  # the decision-region figure, inside the card's border
FIGURE_POS = _FIGURE.topleft
_DPI = 96
_GRID = 160
_TINT_ALPHA = 0.18
_PX_TO_PT = 72 / _DPI

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TEXT_W = COLUMN.w - 2 * _PAD
_MARK = 20
_VERDICT_PX = 17


@dataclass
class RoundDisplay:
    scenario: Scenario
    k: int
    split_pct: int
    X_train: np.ndarray
    y_train: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    train_acc: float
    test_acc: float
    stars: int
    score: int


def verdict(train_acc: float, test_acc: float) -> tuple[str, colors.RGB, bool]:
    """The round's verdict text, its colour and whether it gets a check; bands as the stars."""
    stars = compute_gap_stars(train_acc, test_acc)
    if stars == 3:
        return "Model dobrze generalizuje", colors.DONE, True
    if stars == 2:
        return "Lekki overfitting", colors.PUZZLE, False
    return "Poważny overfitting", colors.ERROR, False


def _caption(d: RoundDisplay) -> str:
    return f"k = {d.k} · trening: kółka · test: kwadraty · krzyżyk: błąd"


def _render_boundary(d: RoundDisplay) -> pygame.Surface:
    """The KNN decision regions with the round's points, at the round's place and scale.

    The figure fills ``_FIGURE``; its axes map the data's [0, 1] square onto ``plot_rect()``,
    with y growing downwards as in the round, so every point stays where the student saw it.
    """
    from matplotlib.colors import ListedColormap
    from sklearn.neighbors import KNeighborsClassifier

    plot = plot_rect()
    axes_bottom = plot.bottom + (plot.y - _FIGURE.y)  # the same margin as at the top
    x0 = (_FIGURE.x - plot.x) / plot.w
    x1 = (_FIGURE.right - plot.x) / plot.w
    y_top = (_FIGURE.y - plot.y) / plot.h
    y_bottom = (axes_bottom - plot.y) / plot.h

    clf = KNeighborsClassifier(n_neighbors=d.k)
    clf.fit(d.X_train, d.y_train)
    xx, yy = np.meshgrid(np.linspace(x0, x1, _GRID), np.linspace(y_top, y_bottom, _GRID))
    Z = clf.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)

    fig = plt.figure(figsize=(_FIGURE.w / _DPI, _FIGURE.h / _DPI), dpi=_DPI)
    axes_h = (axes_bottom - _FIGURE.y) / _FIGURE.h
    ax = fig.add_axes((0.0, 1.0 - axes_h, 1.0, axes_h))
    cmap = ListedColormap([mpl_color(c) for c in CLASS_COLORS])
    ax.pcolormesh(xx, yy, Z, cmap=cmap, vmin=0, vmax=1, alpha=_TINT_ALPHA, shading="auto")

    size = (2 * DOT_RADIUS * _PX_TO_PT) ** 2
    for cls, color in enumerate(CLASS_COLORS):
        train = d.y_train == cls
        ax.scatter(d.X_train[train, 0], d.X_train[train, 1], c=mpl_color(color), s=size, zorder=3)
        test = d.y_test == cls
        ax.scatter(
            d.X_test[test, 0],
            d.X_test[test, 1],
            c=mpl_color(color),
            marker="s",
            s=size,
            edgecolors=mpl_color(colors.TEXT),
            linewidths=_PX_TO_PT,
            zorder=3,
        )
    if len(d.X_test):
        wrong = clf.predict(d.X_test) != d.y_test
        if wrong.any():
            ax.scatter(
                d.X_test[wrong, 0],
                d.X_test[wrong, 1],
                c=mpl_color(colors.TEXT),
                marker="x",
                s=size * 0.6,
                linewidths=1.5,
                zorder=5,
            )

    ax.set_xlim(x0, x1)
    ax.set_ylim(y_bottom, y_top)  # inverted: 1 at the bottom, 0 at the top, as in the round
    ax.set_xticks([])
    ax.set_yticks([])
    style_axes(ax)
    for spine in ax.spines.values():
        spine.set_visible(False)
    return figure_to_surface(fig, _FIGURE.size)


class PhaseRoundResultScene(Scene):
    def __init__(
        self,
        display: RoundDisplay,
        round_idx: int = 0,
        session_seed: int = 0,
        session_score: int = 0,
        round_results: list[dict] | None = None,
        scenario_order: list[int] | None = None,
    ) -> None:
        self._display = display
        self._round_idx = round_idx
        self._session_seed = session_seed
        self._session_score = session_score
        self._round_results = round_results if round_results is not None else []
        self._scenario_order = scenario_order if scenario_order is not None else []
        self._done = False
        self._next: Scene | None = None
        self._boundary_surf = _render_boundary(display)
        self._verdict = verdict(display.train_acc, display.test_acc)

    def _is_last(self) -> bool:
        return self._round_idx >= TOTAL_ROUNDS - 1

    def _label(self) -> str:
        return "Podsumowanie" if self._is_last() else "Następna runda"

    def next_rect(self) -> pygame.Rect:
        return button_row([(self._label(), "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in ENTER_KEYS:
            self._advance()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.next_rect().collidepoint(event.pos):
                self._advance()

    def _advance(self) -> None:
        if self._is_last():
            from cognitive_data_arcade.games.overfitting_monster.phase_session_result import (
                PhaseSessionResultScene,
            )

            self._next = PhaseSessionResultScene(
                session_score=self._session_score,
                round_results=self._round_results,
            )
        else:
            from cognitive_data_arcade.games.overfitting_monster.phase_draw import PhaseDrawScene
            from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS

            next_idx = self._round_idx + 1
            self._next = PhaseDrawScene(
                scenario=SCENARIOS[self._scenario_order[next_idx]],
                round_idx=next_idx,
                session_seed=self._session_seed,
                session_score=self._session_score,
                round_results=self._round_results,
                scenario_order=self._scenario_order,
            )
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        d = self._display
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            f"{round_title(self._round_idx, d.scenario)} — wynik",
            self._round_idx,
            TOTAL_ROUNDS,
            self._session_score,
        )
        draw_plot_card(surface)
        surface.blit(self._boundary_surf, FIGURE_POS)
        draw_plot_caption(surface, _caption(d))
        self._draw_column(surface, d)

    def _draw_column(self, surface: pygame.Surface, d: RoundDisplay) -> None:
        y = draw_card(surface, COLUMN, "Dokładność")
        y = draw_accuracy_rows(surface, y, d.train_acc, d.test_acc)
        y = draw_star_row(surface, y, d.stars) + 16

        text, color, ok = self._verdict
        draw_mark(surface, pygame.Rect(_X, y, _MARK, _MARK), ok)
        font = get_font_px(_VERDICT_PX, "semibold")
        surface.blit(font.render(text, True, color), (_X + _MARK + 8, y))
        y += _MARK + 12
        y = draw_key_value(surface, (_X, y), f"+{d.score} pkt").bottom + 12
        y = draw_paragraph(surface, d.scenario.insight_pl, (_X, y), _TEXT_W)
        params = f"k = {d.k} · podział {d.split_pct} / {100 - d.split_pct}"
        draw_paragraph(surface, params, (_X, y + 8), _TEXT_W, px=13, color=colors.TEXT_3)

        draw_button(surface, self.next_rect().topleft, self._label(), "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
