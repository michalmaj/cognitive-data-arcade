# src/cognitive_data_arcade/games/overfitting_monster/phase_draw.py
from __future__ import annotations

import random

import numpy as np
import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.overfitting_monster.classifier import (
    compute_gap_stars,
    compute_round_score,
    knn_accuracies,
    split_data,
)
from cognitive_data_arcade.games.overfitting_monster.scenarios import (
    SCENARIOS,
    Scenario,
    generate_data,
)
from cognitive_data_arcade.games.overfitting_monster.widgets import (
    DOT_RADIUS,
    SliderWidget,
    draw_points,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_stat_row, fmt_minus
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    FOOTER_Y,
    button_row,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import (
    SLIDER_TRACK_OFFSET,
    draw_button,
    draw_eyebrow,
    draw_key_hints,
    draw_stars,
    draw_tooltip,
)

TOTAL_ROUNDS = 5
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
STAR_BONUS = {3: 20, 2: 10, 1: 0}
LEGEND = "trening: kółka · test: kwadraty"

_CARD_RADIUS = 12
_INSET = DOT_RADIUS + 8  # keeps every point whole inside the card
_LEGEND_H = 28  # the strip under the plot that holds the legend caption
_CAPTION_PX = 13

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TEXT_W = COLUMN.w - 2 * _PAD
_SECTION_GAP = 24
_THUMB_R = 8
_VALUE_PX = 15
_VALUE_GAP = 12
_ROW_STEP = 38
_BAR_GAP = 22  # from a row's top to its bar
_BAR_H = 4
_STARS_PX = 16

_SPLIT_RANGE = (50, 80)
_K_RANGE = (1, 15)
_K_CAPTION = "małe k → ryzyko overfittingu"
_FOOTER = (((), "przeciągnij suwaki"), ("PPM", "podpowiedź"))


def start_session(session_seed: int | None = None) -> PhaseDrawScene:
    """Round 1 of a new session in a shuffled order; a random seed when *session_seed* is None."""
    seed = session_seed if session_seed is not None else random.randint(0, 10**6)
    order: list[int] = np.random.default_rng(seed).permutation(len(SCENARIOS)).tolist()
    return PhaseDrawScene(SCENARIOS[order[0]], 0, seed, 0, [], order)


def round_title(round_idx: int, scenario: Scenario) -> str:
    return f"Runda {round_idx + 1} / {TOTAL_ROUNDS} · {scenario.name_pl}"


def plot_rect() -> pygame.Rect:
    """The area inside the card the data's [0, 1] square is drawn in; the legend sits below."""
    return pygame.Rect(
        CARD.x + _INSET,
        CARD.y + _INSET,
        CARD.w - 2 * _INSET,
        CARD.h - 2 * _INSET - _LEGEND_H,
    )


def draw_plot_card(surface: pygame.Surface) -> None:
    """The empty plot card."""
    pygame.draw.rect(surface, colors.SURFACE, CARD, border_radius=_CARD_RADIUS)
    pygame.draw.rect(surface, colors.LINE, CARD, 1, border_radius=_CARD_RADIUS)


def draw_plot_caption(surface: pygame.Surface, caption: str) -> None:
    """*caption* in the strip under the plot, at the card's bottom-left."""
    font = get_font_px(_CAPTION_PX)
    y = CARD.bottom - _PAD - font.get_height() + 4
    surface.blit(font.render(caption, True, colors.TEXT_3), (CARD.x + _PAD, y))


def split_text(split_pct: int) -> str:
    return f"{split_pct}% · test {100 - split_pct}%"


def _track_width() -> int:
    """One track width for both sliders, leaving room for their widest value."""
    font = get_font_px(_VALUE_PX)
    values = [split_text(v) for v in range(_SPLIT_RANGE[0], _SPLIT_RANGE[1] + 1)]
    values += [str(k) for k in range(_K_RANGE[0], _K_RANGE[1] + 1)]
    return _TEXT_W - _VALUE_GAP - max(font.size(v)[0] for v in values)


# The column's rows, top to bottom.
_SPLIT_LABEL_Y = COLUMN.y + 16 + EYEBROW_GAP
_SPLIT_TRACK_Y = _SPLIT_LABEL_Y + SLIDER_TRACK_OFFSET
_MODEL_Y = _SPLIT_TRACK_Y + _THUMB_R + _SECTION_GAP
_K_TRACK_Y = _MODEL_Y + EYEBROW_GAP + SLIDER_TRACK_OFFSET
_K_CAPTION_Y = _K_TRACK_Y + _THUMB_R + 8
_PREVIEW_Y = _K_CAPTION_Y + 16 + _SECTION_GAP


class PhaseDrawScene(Scene):
    def __init__(
        self,
        scenario: Scenario,
        round_idx: int,
        session_seed: int,
        session_score: int,
        round_results: list[dict],
        scenario_order: list[int],
    ) -> None:
        self._scenario = scenario
        self._round_idx = round_idx
        self._session_seed = session_seed
        self._session_score = session_score
        self._round_results = round_results
        self._scenario_order = scenario_order

        self._seed = session_seed * 10 + round_idx
        self._X, self._y = generate_data(scenario, self._seed)

        track_w = _track_width()
        self._split_slider = SliderWidget.on_track(_X, _SPLIT_TRACK_Y, track_w, *_SPLIT_RANGE, 70)
        self._k_slider = SliderWidget.on_track(_X, _K_TRACK_Y, track_w, *_K_RANGE, 5)

        self._train_acc: float = 0.0
        self._test_acc: float = 0.0
        self._is_test = np.zeros(len(self._X), dtype=bool)
        self._recompute()

        self._popup_visible = False
        self._popup_pos: tuple[int, int] = (0, 0)
        self._done = False
        self._next: Scene | None = None

    def _recompute(self) -> None:
        X_tr, y_tr, X_te, y_te = split_data(self._X, self._y, self._split_slider.value, self._seed)
        accs = knn_accuracies(X_tr, y_tr, X_te, y_te, self._k_slider.value)
        self._train_acc = accs["train"]
        self._test_acc = accs["test"]
        train = set(map(tuple, X_tr.tolist()))
        self._is_test = np.array([tuple(p) not in train for p in self._X.tolist()], dtype=bool)

    def confirm_rect(self) -> pygame.Rect:
        return button_row([("Zatwierdź", "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in ENTER_KEYS:
            self._popup_visible = False
            self._confirm()
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self._popup_visible:
                    self._popup_visible = False  # the click only closes the hint
                    return
                if self.confirm_rect().collidepoint(event.pos):
                    self._confirm()
                    return
            elif event.button == 3:
                if CARD.collidepoint(event.pos) or COLUMN.collidepoint(event.pos):
                    self._popup_visible = not self._popup_visible
                    self._popup_pos = event.pos
                return

        prev = (self._split_slider.value, self._k_slider.value)
        self._split_slider.handle_event(event)
        self._k_slider.handle_event(event)
        if (self._split_slider.value, self._k_slider.value) != prev:
            self._recompute()

    def _confirm(self) -> None:
        X_tr, y_tr, X_te, y_te = split_data(self._X, self._y, self._split_slider.value, self._seed)
        stars = compute_gap_stars(self._train_acc, self._test_acc)
        score = compute_round_score(self._test_acc, stars)

        result = {
            "round_idx": self._round_idx,
            "scenario_name": self._scenario.name_pl,
            "k": self._k_slider.value,
            "split_pct": self._split_slider.value,
            "train_acc": self._train_acc,
            "test_acc": self._test_acc,
            "gap": (self._train_acc - self._test_acc) * 100,
            "stars": stars,
            "score": score,
        }

        from cognitive_data_arcade.games.overfitting_monster.phase_round_result import (
            PhaseRoundResultScene,
            RoundDisplay,
        )

        display = RoundDisplay(
            scenario=self._scenario,
            k=self._k_slider.value,
            split_pct=self._split_slider.value,
            X_train=X_tr,
            y_train=y_tr,
            X_test=X_te,
            y_test=y_te,
            train_acc=self._train_acc,
            test_acc=self._test_acc,
            stars=stars,
            score=score,
        )
        self._next = PhaseRoundResultScene(
            display=display,
            round_idx=self._round_idx,
            session_seed=self._session_seed,
            session_score=self._session_score + score,
            round_results=self._round_results + [result],
            scenario_order=self._scenario_order,
        )
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            round_title(self._round_idx, self._scenario),
            self._round_idx,
            TOTAL_ROUNDS,
            self._session_score,
        )
        draw_plot_card(surface)
        draw_plot_caption(surface, LEGEND)
        draw_points(surface, plot_rect(), self._X, self._y, self._is_test)
        self._draw_column(surface)
        draw_key_hints(surface, (CARD.centerx, FOOTER_Y), _FOOTER)
        if self._popup_visible:
            draw_tooltip(surface, self._popup_pos, [self._scenario.name_pl, self._scenario.hint_pl])

    def _draw_column(self, surface: pygame.Surface) -> None:
        draw_card(surface, COLUMN, "Podział danych")
        self._split_slider.draw(surface, "Trening", split_text(self._split_slider.value))

        draw_eyebrow(surface, (_X, _MODEL_Y), "Model")
        self._k_slider.draw(surface, "Liczba sąsiadów k", str(self._k_slider.value))
        draw_paragraph(surface, _K_CAPTION, (_X, _K_CAPTION_Y), _TEXT_W, px=13, color=colors.TEXT_3)

        y = _PREVIEW_Y
        draw_eyebrow(surface, (_X, y), "Podgląd")
        y += EYEBROW_GAP
        y = draw_accuracy_rows(surface, y, self._train_acc, self._test_acc)
        draw_star_row(surface, y, compute_gap_stars(self._train_acc, self._test_acc))

        draw_button(surface, self.confirm_rect().topleft, "Zatwierdź", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next


def draw_accuracy_rows(surface: pygame.Surface, y: int, train_acc: float, test_acc: float) -> int:
    """The Trening / Test rows with their bars and the gap row; returns the y under them."""
    for name, acc in (("Trening", train_acc), ("Test", test_acc)):
        draw_stat_row(surface, _X, _RIGHT, y, name, f"{acc:.0%}")
        track = pygame.Rect(_X, y + _BAR_GAP, _TEXT_W, _BAR_H)
        pygame.draw.rect(surface, colors.SURFACE_2, track, border_radius=2)
        fill = track.copy()
        fill.w = round(track.w * max(0.0, min(1.0, acc)))
        if fill.w > 0:
            pygame.draw.rect(surface, colors.ACCENT_LIGHT, fill, border_radius=2)
        y += _ROW_STEP
    gap = (train_acc - test_acc) * 100
    draw_stat_row(surface, _X, _RIGHT, y, "Różnica (gap)", f"{fmt_minus(gap, 1)} pp")
    return y + 30


def draw_star_row(surface: pygame.Surface, y: int, stars: int) -> int:
    """The stars and their bonus points; returns the y under them."""
    row = draw_stars(surface, (_X, y), stars, size=_STARS_PX)
    font = get_font_px(_VALUE_PX)
    bonus = font.render(f"+{STAR_BONUS[stars]} pkt", True, colors.TEXT_2)
    surface.blit(bonus, (row.right + 10, row.centery - bonus.get_height() // 2))
    return row.bottom
