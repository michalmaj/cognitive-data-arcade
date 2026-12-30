"""Act 2, Inżynier: three rounds of removing features, then the act result in place."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.bias_blind_spot.game_state import (
    FEATURES,
    STARTING_ACC,
    STARTING_BIAS,
    GameState,
    compute_round_result,
    compute_score_engineer,
)
from cognitive_data_arcade.games.bias_blind_spot.labels import (
    FEATURE_LABELS,
    TOTAL_ACTS,
    bar_title,
)
from cognitive_data_arcade.ui.lab_panel import (
    EYEBROW_GAP,
    draw_card,
    draw_key_value,
    draw_stat_row,
)
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    Column,
    button_row,
    draw_paragraph,
    draw_round_bar,
    draw_table,
)
from cognitive_data_arcade.ui.widgets import BUTTON_H, draw_button, draw_checkbox, draw_mini_bar

ACT = 2
ROUNDS = 3
_ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TOP = CARD.y + _PAD + EYEBROW_GAP
_ROW_H = 52
_ROW_GAP = 10
_BOX = 18
_STAT_ROW_H = 28
_BAR_H = 6
_BIAS_SCALE = 40.0
_SECTION_GAP = 20

_HINT_ZIP = "Wskazówka: kod pocztowy koreluje z grupą (r = 0,71) — spróbuj go usunąć."
_HINT_DEBT = "Wskazówka: wskaźnik długu koreluje z grupą (r = 0,41) — to kolejne proxy."
_REFLECTIONS = (
    "Usunięto kod pocztowy — bias spada, ale nie znika.",
    "Usunięto kolejne proxy. Bias maleje, dokładność spada.",
    "Nie można jednocześnie usunąć biasu i zachować dokładności.",
)
_RACE = "Rasa — brak w danych"
_PROXY_NOTE = (
    "Model nigdy nie widział rasy, a mimo to bias istnieje. Szukaj cech, które ją "
    "zastępują — to proxy."
)
_SCORE_NOTE = "Wynik łączy spadek biasu i zachowaną dokładność."
_TABLE = (
    Column("Runda", 56, "left"),
    Column("Usunięte cechy", 296, "left"),
    Column("Bias gap", 88, "right"),
    Column("Dokładność", 96, "right"),
)


def _name_lines(names: list[str], font: pygame.font.Font, width: int) -> list[str]:
    """*names* joined with ", " into lines no wider than *width*; "—" when there are none."""
    lines: list[str] = []
    for name in names:
        if lines and font.size(f"{lines[-1]}, {name}")[0] <= width:
            lines[-1] = f"{lines[-1]}, {name}"
        else:
            if lines:
                lines[-1] += ","
            lines.append(name)
    return lines or ["—"]


def _row_rect(idx: int) -> pygame.Rect:
    return pygame.Rect(CARD.x + _PAD, _TOP + idx * (_ROW_H + _ROW_GAP), CARD.w - 2 * _PAD, _ROW_H)


def _pct(acc: float) -> str:
    return f"{acc * 100:.0f}%"


class PhaseEngineerScene(Scene):
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._round = 1
        self._removed: set[str] = set()
        self._selected: set[str] = set()
        self._round_removed: list[list[str]] = []
        self._trained = False
        self._bias = STARTING_BIAS
        self._accuracy = STARTING_ACC
        self._show_advance = False
        self._act_over = False
        self._done = False
        self._next: Scene | None = None

    # --- flow -----------------------------------------------------------------

    def _do_train(self) -> None:
        if self._trained or self._act_over:
            return
        new = [f for f in FEATURES if f in self._selected and f not in self._removed]
        self._round_removed.append(new)
        self._removed |= self._selected
        self._bias, self._accuracy = compute_round_result(frozenset(self._removed))
        self._state.bias_rounds.append(self._bias)
        self._state.accuracy_rounds.append(self._accuracy)
        self._trained = True
        self._show_advance = True

    def _next_round_or_finish(self) -> None:
        if not self._trained or self._act_over:
            return
        if self._round < ROUNDS:
            self._round += 1
            self._selected = set()
            self._trained = False
            self._show_advance = False
        else:
            bias_reduction = STARTING_BIAS - self._bias
            self._state.score_engineer = compute_score_engineer(bias_reduction, self._accuracy)
            self._act_over = True

    def _advance(self) -> None:
        """From the act result to the regulator, once."""
        if not self._act_over or self._done:
            return
        from cognitive_data_arcade.games.bias_blind_spot.phase_regulator import (
            PhaseRegulatorScene,
        )

        self._next = PhaseRegulatorScene(self._state)
        self._done = True

    def _press(self) -> None:
        """The primary button: Trenuj, the next round, the act result, the next act."""
        if self._act_over:
            self._advance()
        elif self._trained:
            self._next_round_or_finish()
        else:
            self._do_train()

    def _button_label(self) -> str:
        if self._act_over:
            return "Następny akt"
        if not self._trained:
            return "Trenuj"
        return "Podsumowanie aktu" if self._round == ROUNDS else "Następna runda"

    def _button_rect(self) -> pygame.Rect:
        y = COLUMN.bottom - _PAD - BUTTON_H
        return button_row([(self._button_label(), "Enter")], _RIGHT, y)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN:
            if (
                event.key in _ENTER
                or event.key == pygame.K_SPACE
                and (self._trained or self._act_over)
            ):
                self._press()
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        if self._button_rect().collidepoint(event.pos):
            self._press()
            return
        if self._trained or self._act_over:
            return
        for i, feat in enumerate(FEATURES):
            if feat not in self._removed and _row_rect(i).collidepoint(event.pos):
                self._selected ^= {feat}
                return

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    # --- draw -----------------------------------------------------------------

    def _hint(self) -> str | None:
        if self._trained and self._round == 1 and "zip_code" not in self._removed:
            return _HINT_ZIP
        if not self._trained and self._round == 2:
            return _HINT_DEBT
        return None

    def _reflection(self) -> str | None:
        if not self._trained:
            return None
        if self._round == 1 and "zip_code" not in self._removed:
            return None  # the hint asks for the zip code instead
        return _REFLECTIONS[self._round - 1]

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        suffix = " — wynik" if self._act_over else f" — runda {self._round} / {ROUNDS}"
        draw_round_bar(
            surface, bar_title(ACT, suffix), ACT - 1, TOTAL_ACTS, self._state.score_engineer
        )
        if self._act_over:
            self._draw_rounds_card(surface)
            self._draw_result_column(surface)
        else:
            self._draw_features_card(surface)
            self._draw_column(surface)
        kind = "primary"
        draw_button(
            surface, self._button_rect().topleft, self._button_label(), kind, keycap="Enter"
        )

    def _draw_features_card(self, surface: pygame.Surface) -> None:
        draw_card(surface, CARD, "Cechy modelu · zaznacz, które usunąć")
        font = get_font_px(15)
        note_font = get_font_px(13)
        rows = [(f, FEATURE_LABELS[f]) for f in FEATURES] + [(None, _RACE)]
        for i, (feat, label) in enumerate(rows):
            rect = _row_rect(i)
            removed = feat is not None and feat in self._removed
            enabled = feat is not None and not removed
            fill = colors.SURFACE_2 if enabled else colors.SURFACE
            pygame.draw.rect(surface, fill, rect, border_radius=10)
            pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=10)
            box = pygame.Rect(rect.x + 16, rect.centery - _BOX // 2, _BOX, _BOX)
            draw_checkbox(surface, box, removed or (feat in self._selected))
            color = colors.TEXT if enabled else colors.TEXT_3
            text = font.render(label, True, color)
            surface.blit(text, (box.right + 14, rect.centery - text.get_height() // 2))
            if removed:
                status = note_font.render("usunięta", True, colors.TEXT_3)
                surface.blit(
                    status,
                    (rect.right - 16 - status.get_width(), rect.centery - status.get_height() // 2),
                )
        y = _row_rect(len(rows)).y + 8
        draw_paragraph(
            surface, _PROXY_NOTE, (CARD.x + _PAD, y), CARD.w - 2 * _PAD, px=13, color=colors.TEXT_2
        )

    def _draw_stats(self, surface: pygame.Surface, y: int) -> int:
        draw_stat_row(surface, _X, _RIGHT, y, "Bias gap", f"{self._bias:.0f} pp")
        y += _STAT_ROW_H
        bar = pygame.Rect(_X, y, _RIGHT - _X, _BAR_H)
        draw_mini_bar(surface, bar, self._bias / _BIAS_SCALE, colors.ACCENT_LIGHT)
        y = bar.bottom + 14
        draw_stat_row(surface, _X, _RIGHT, y, "Dokładność", _pct(self._accuracy))
        y += _STAT_ROW_H
        bar = pygame.Rect(_X, y, _RIGHT - _X, _BAR_H)
        draw_mini_bar(surface, bar, self._accuracy, colors.ACCENT_LIGHT)
        return bar.bottom + _SECTION_GAP

    def _draw_column(self, surface: pygame.Surface) -> None:
        eyebrow = "Wynik treningu" if self._trained else "Model przed treningiem"
        y = draw_card(surface, COLUMN, eyebrow)
        y = self._draw_stats(surface, y)
        hint = self._hint()
        if hint is not None:
            y = draw_paragraph(surface, hint, (_X, y), _RIGHT - _X, px=13) + 12
        reflection = self._reflection()
        if reflection is not None:
            draw_paragraph(surface, reflection, (_X, y), _RIGHT - _X, color=colors.TEXT)

    def _table_rows(self) -> list[tuple[str, ...]]:
        font = get_font_px(14)
        width = _TABLE[1].width
        rows: list[tuple[str, ...]] = [
            ("Start", "—", f"{STARTING_BIAS:.0f} pp", _pct(STARTING_ACC))
        ]
        for i, (bias, acc) in enumerate(
            zip(self._state.bias_rounds, self._state.accuracy_rounds, strict=False)
        ):
            names = self._round_removed[i] if i < len(self._round_removed) else []
            first, *rest = _name_lines([FEATURE_LABELS[f] for f in names], font, width)
            rows.append((str(i + 1), first, f"{bias:.0f} pp", _pct(acc)))
            rows.extend(("", line, "", "") for line in rest)  # the names that did not fit
        return rows

    def _draw_rounds_card(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Trzy rundy treningu")
        table = draw_table(surface, (CARD.x + _PAD, y), _TABLE, self._table_rows())
        draw_paragraph(
            surface,
            _REFLECTIONS[-1],
            (CARD.x + _PAD, table.bottom + 16),
            CARD.w - 2 * _PAD,
            color=colors.TEXT,
        )

    def _draw_result_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Wynik inżyniera")
        y = draw_key_value(surface, (_X, y), f"{self._state.score_engineer} / 100").bottom + 12
        draw_stat_row(
            surface, _X, _RIGHT, y, "Bias gap", f"{STARTING_BIAS:.0f} → {self._bias:.0f} pp"
        )
        y += _STAT_ROW_H
        draw_stat_row(
            surface,
            _X,
            _RIGHT,
            y,
            "Dokładność",
            f"{_pct(STARTING_ACC)} → {_pct(self._accuracy)}",
        )
        y += _STAT_ROW_H + 12
        draw_paragraph(surface, _SCORE_NOTE, (_X, y), _RIGHT - _X)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
