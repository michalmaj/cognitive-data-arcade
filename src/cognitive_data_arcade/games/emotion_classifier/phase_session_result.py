# src/cognitive_data_arcade/games/emotion_classifier/phase_session_result.py
from __future__ import annotations

import random

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.emotion_classifier.phase_round import (
    ENTER_KEYS,
    TOTAL_ROUNDS,
    TRAP_TITLES,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    Column,
    button_row,
    draw_column_marks,
    draw_paragraph,
    draw_round_bar,
    draw_table,
    percent_chart,
)
from cognitive_data_arcade.ui.widgets import draw_button, draw_eyebrow

TITLE = "Emotion Classifier — wyniki sesji"
_CATEGORIES = ["clear", "negation", "intensity", "irony", "mixed"]
_CAT_LABELS = {
    "clear": "Łatwe",
    "negation": "Negacja",
    "intensity": "Intensywność",
    "irony": "Ironia",
    "mixed": "Mieszany",
}
_AHA_INSIGHTS = [
    "Negacja to kryptonit leksykonu — ML radzi sobie lepiej.",
    "Ironia wymaga rozumienia kontekstu, którego leksykon nie ma.",
    "Intensywność słów to coś więcej niż ich obecność.",
    "Prawdziwy NLP to nie słownik — to model rozumiejący sens.",
    "Leksykon to prosta heurystyka. ML to uogólnienie z kontekstu.",
]
_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_CARD_X = CARD.x + _PAD
_CHART_SIZE = (CARD.w - 2 * _PAD, 210)
_BUTTON_H = 44
_BUTTON_GAP = 10
_SECTION_GAP = 24
_COLUMNS = (
    Column("Runda", 56, "left"),
    Column("Pułapka", 200, "left"),
    Column("Leksykon", 80, "left"),
    Column("Ty", 60, "left"),
    Column("Pkt", 56, "right"),
)
_LEXICON_COL = 2
_PLAYER_COL = 3


def _calc_stats(round_results: list[dict]) -> dict[str, tuple[int, int]]:
    stats: dict[str, list[int]] = {cat: [0, 0] for cat in _CATEGORIES}
    for r in round_results:
        trap = r["trap"]
        cat = "clear" if trap in ("clear_pos", "clear_neg") else trap
        if cat in stats:
            stats[cat][1] += 1
            if r["beat_lexicon"]:
                stats[cat][0] += 1
    return {k: (v[0], v[1]) for k, v in stats.items()}


class PhaseSessionResultScene(Scene):
    def __init__(
        self, session_score: int, round_results: list[dict], pm=None, strings=None
    ) -> None:
        self._session_score = session_score
        self._round_results = round_results
        self._pm = pm
        self._strings = strings
        self._done = False
        self._next: Scene | None = None
        self._insight = random.choice(_AHA_INSIGHTS)
        self._chart: pygame.Surface | None = None

    def finish_rect(self) -> pygame.Rect:
        return button_row([("Zakończ", "Enter")], _RIGHT, COLUMN.bottom - _PAD - _BUTTON_H)[0]

    def replay_rect(self) -> pygame.Rect:
        y = COLUMN.bottom - _PAD - 2 * _BUTTON_H - _BUTTON_GAP
        return button_row([("Zagraj ponownie", None)], _RIGHT, y)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN and event.key in ENTER_KEYS:
            self._finish()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.finish_rect().collidepoint(event.pos):
                self._finish()
            elif self.replay_rect().collidepoint(event.pos):
                self._replay()

    def _replay(self) -> None:
        from cognitive_data_arcade.games.emotion_classifier.phase_round import start_session

        self._next = start_session()
        self._done = True

    def _finish(self) -> None:
        """End the session: the shared summary with points and badges comes next."""
        self._next = self._build_next_scene() if self._pm is not None else None
        self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, self._session_score * 2)
        total = len(self._round_results)
        correct = sum(1 for r in self._round_results if r.get("beat_lexicon", False))
        session = SessionResult(
            task_name="emotion_classifier",
            participant_id=self._pm.load().device_uuid,
            session_id="emotion_session",
            total_trials=max(1, total),
            correct_trials=min(max(1, total), correct),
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

    def _beaten(self) -> int:
        return sum(1 for r in self._round_results if r.get("beat_lexicon", False))

    def _percents(self) -> list[float | None]:
        stats = _calc_stats(self._round_results)
        return [100.0 * b / t if t else None for b, t in (stats[c] for c in _CATEGORIES)]

    def _rows(self) -> list[tuple[str, ...]]:
        return [
            (
                str(i + 1),
                TRAP_TITLES.get(r["trap"], r["trap"]),
                "",
                "",
                str(r.get("round_score", 0)),
            )
            for i, r in enumerate(self._round_results)
        ]

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface, TITLE, TOTAL_ROUNDS - 1, TOTAL_ROUNDS, self._session_score, finished=True
        )
        self._draw_card(surface)
        self._draw_column(surface)

    def _draw_card(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Pobity leksykon według pułapki")
        if self._chart is None:
            labels = [_CAT_LABELS[c] for c in _CATEGORIES]
            self._chart = percent_chart(labels, self._percents(), _CHART_SIZE)
        surface.blit(self._chart, (_CARD_X, y))
        y += _CHART_SIZE[1] + _SECTION_GAP
        draw_table(surface, (_CARD_X, y), _COLUMNS, self._rows(), key_col=4)
        lexicon = [r.get("lexicon_ok") for r in self._round_results]
        player = [r.get("player_ok") for r in self._round_results]
        draw_column_marks(surface, (_CARD_X, y), _COLUMNS, _LEXICON_COL, lexicon)
        draw_column_marks(surface, (_CARD_X, y), _COLUMNS, _PLAYER_COL, player)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Wynik sesji")
        y = draw_key_value(surface, (_X, y), f"{self._session_score} pkt").bottom + 8
        font = get_font_px(15)
        n = self._beaten()
        times = "raz" if n == 1 else "razy"
        beaten = font.render(f"Pobity leksykon: {n} {times}", True, colors.TEXT_2)
        surface.blit(beaten, (_X, y))
        y += font.get_linesize() + _SECTION_GAP

        draw_eyebrow(surface, (_X, y), "Wniosek")
        y += EYEBROW_GAP
        draw_paragraph(surface, self._insight, (_X, y), _RIGHT - _X)

        draw_button(surface, self.replay_rect().topleft, "Zagraj ponownie", "secondary")
        draw_button(surface, self.finish_rect().topleft, "Zakończ", "primary", keycap="Enter")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
