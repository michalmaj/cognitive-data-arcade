from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.feature_hunter.config import DifficultyConfig
from cognitive_data_arcade.games.feature_hunter.features import draw_features
from cognitive_data_arcade.games.feature_hunter.simulator import compute_accuracy_delta
from cognitive_data_arcade.games.feature_hunter.widgets import (
    FeatureCard,
    difficulty_color,
    grid_layout,
    render_card,
)
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    button_size,
    draw_button,
    draw_eyebrow,
    draw_mini_bar,
    draw_tooltip,
)

_W, _H = 1024, 768
_TOP_H = 64
_INSTR_H = 22
_BIN_W = 160
_CZONE_X = _BIN_W  # 160
_CZONE_W = _W - 2 * _BIN_W  # 704
_CZONE_Y = _TOP_H + _INSTR_H  # 86
_CZONE_H = _H - _TOP_H - _INSTR_H - 50  # 584
_CONFIRM_Y = _H - 48
_EDGE = 12
_TOTAL_ROUNDS = 5

_NAME_PX = 20
_SCORE_PX = 16
_TIMER_PX = 16
_SMALL_PX = 13
_ARROW_PX = 18
_SUMMARY_PX = 16
_TIMER_BAR = pygame.Rect(_W // 2 - 100, 26, 200, 12)
_BIN_ROW_H = 18
_MARK_PAD = 6

_INSTR_TEXT = "Przeciągnij kartę: wyraźny trend → Przydatne, losowe punkty → Szum"
_HINT_TEXT = "PPM na karcie: podpowiedź"
_CONFIRM_LABEL = "Zatwierdź"


def _result_color(correct: int, total: int) -> colors.RGB:
    if correct == total:
        return colors.DONE
    return colors.PUZZLE if correct >= total - 1 else colors.ERROR


def compute_round_score(
    correct: int, total: int, timer_remaining: float, difficulty: DifficultyConfig
) -> int:
    base = correct * 10
    perfect_bonus = 20 if correct == total else 0
    time_bonus = int(timer_remaining // 5) * difficulty.time_bonus_per_5s
    return base + perfect_bonus + time_bonus


class PhaseBScene(Scene):
    def __init__(self, difficulty: DifficultyConfig, session_seed: int = 0) -> None:
        self._difficulty = difficulty
        self._session_seed = session_seed
        self._round_idx = 0
        self._session_score = 0
        self._round_results: list[tuple[int, int, int]] = []  # (correct, total, score)
        self._cards: list[FeatureCard] = []
        self._dragging: FeatureCard | None = None
        self._drag_offset: tuple[int, int] = (0, 0)
        self._timer_remaining: float = 0.0
        self._hint_card: FeatureCard | None = None
        self._state = "playing"
        self._round_score = 0
        self._done = False
        self._next: Scene | None = None
        self._load_round()

    def _load_round(self) -> None:
        diff = self._difficulty
        features = draw_features(diff, self._session_seed, self._round_idx)
        n = diff.card_count
        cols, rows = grid_layout(n)
        cell_w = _CZONE_W // cols
        cell_h = _CZONE_H // rows
        card_w = cell_w - 12
        card_h = cell_h - 12

        self._cards = []
        for i, feat in enumerate(features):
            col = i % cols
            row = i // cols
            x = _CZONE_X + col * cell_w + 6
            y = _CZONE_Y + row * cell_h + 6
            seed = self._session_seed * 1000 + self._round_idx * 100 + i
            surf = render_card(feat, card_w, card_h, seed)
            home = pygame.Rect(x, y, card_w, card_h)
            self._cards.append(
                FeatureCard(feature=feat, surface=surf, home_rect=home, rect=home.copy())
            )

        self._timer_remaining = diff.timer_s if diff.timer_s is not None else 0.0
        self._state = "playing"
        self._hint_card = None

    def _all_assigned(self) -> bool:
        return all(c.assigned is not None for c in self._cards)

    def _confirm(self) -> None:
        correct = sum(1 for c in self._cards if (c.assigned == "useful") == c.feature.is_signal)
        total = len(self._cards)
        score = compute_round_score(
            correct,
            total,
            max(0.0, self._timer_remaining),
            self._difficulty,
        )
        self._round_score = score
        self._session_score += score
        self._round_results.append((correct, total, score))
        self._state = "revealed"

    def _advance(self) -> None:
        self._round_idx += 1
        if self._round_idx >= _TOTAL_ROUNDS:
            from cognitive_data_arcade.games.feature_hunter.phase_c import PhaseCScene

            self._done = True
            self._next = PhaseCScene(self._session_score, self._round_results)
        else:
            self._load_round()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._state == "playing":
            self._handle_playing_event(event)
        elif self._state == "revealed":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self._next_rect().collidepoint(event.pos):
                    self._advance()

    def _handle_playing_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self._hint_card = None
                if self._all_assigned() and self._confirm_rect().collidepoint(event.pos):
                    self._confirm()
                    return
                for card in reversed(self._cards):
                    if card.assigned is None and card.rect.collidepoint(event.pos):
                        self._dragging = card
                        ox = event.pos[0] - card.rect.left
                        oy = event.pos[1] - card.rect.top
                        self._drag_offset = (ox, oy)
                        break
            elif event.button == 3 and self._difficulty.hints != "none":
                self._hint_card = None
                for card in reversed(self._cards):
                    if card.assigned is None and card.rect.collidepoint(event.pos):
                        self._hint_card = card
                        break

        elif event.type == pygame.MOUSEMOTION:
            if self._dragging:
                ox, oy = self._drag_offset
                self._dragging.rect.topleft = (event.pos[0] - ox, event.pos[1] - oy)

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self._dragging:
            cx = self._dragging.rect.centerx
            if cx < _CZONE_X:
                self._dragging.assigned = "noise"
            elif cx > _CZONE_X + _CZONE_W:
                self._dragging.assigned = "useful"
            else:
                self._dragging.rect = self._dragging.home_rect.copy()
            self._dragging = None

    def update(self, dt_ms: float = 0.0) -> None:
        if self._state == "playing" and self._difficulty.timer_s is not None:
            self._timer_remaining -= dt_ms / 1000.0
            if self._timer_remaining <= 0.0:
                self._timer_remaining = 0.0
                for c in self._cards:
                    if c.assigned is None:
                        c.assigned = "noise"
                self._confirm()

    # --- buttons ---------------------------------------------------------------

    def _confirm_rect(self) -> pygame.Rect:
        rect = pygame.Rect((0, _CONFIRM_Y), button_size(_CONFIRM_LABEL))
        rect.centerx = _W // 2
        return rect

    def _next_label(self) -> str:
        return "Wyniki sesji" if self._round_idx >= _TOTAL_ROUNDS - 1 else "Następna runda"

    def _next_rect(self) -> pygame.Rect:
        rect = pygame.Rect((0, _CONFIRM_Y), button_size(self._next_label()))
        rect.right = _W - _EDGE
        return rect

    # --- drawing ---------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        self._draw_top_bar(surface)
        self._draw_instruction_banner(surface)
        self._draw_bins(surface)
        self._draw_cards(surface)
        if self._state == "playing":
            self._draw_confirm_button(surface)
            if self._hint_card is not None:
                self._draw_hint_popup(surface)
        elif self._state == "revealed":
            self._draw_reveal_overlays(surface)
            self._draw_reveal_summary(surface)
            self._draw_next_round_button(surface)

    def _draw_instruction_banner(self, surface: pygame.Surface) -> None:
        font = get_font_px(_SMALL_PX)
        mid = _TOP_H + _INSTR_H // 2
        txt = font.render(_INSTR_TEXT, True, colors.TEXT_2)
        surface.blit(txt, (_EDGE, mid - txt.get_height() // 2))
        if self._difficulty.hints != "none":
            hint = font.render(_HINT_TEXT, True, colors.TEXT_3)
            surface.blit(hint, (_W - _EDGE - hint.get_width(), mid - hint.get_height() // 2))

    def _draw_top_bar(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _W, _TOP_H))
        pygame.draw.line(surface, colors.LINE, (0, _TOP_H - 1), (_W, _TOP_H - 1))
        draw_eyebrow(surface, (_EDGE, 9), f"Runda {self._round_idx + 1} / {_TOTAL_ROUNDS}")
        name = get_font_px(_NAME_PX, "semibold").render(
            self._difficulty.name_pl, True, difficulty_color(self._difficulty)
        )
        surface.blit(name, (_EDGE, 27))
        score = get_font_px(_SCORE_PX).render(f"Wynik: {self._session_score}", True, colors.TEXT_2)
        surface.blit(score, (_W - _EDGE - score.get_width(), _TOP_H // 2 - score.get_height() // 2))

        if self._difficulty.timer_s is not None and self._state == "playing":
            ratio = max(0.0, self._timer_remaining / self._difficulty.timer_s)
            fill = colors.ERROR if self._timer_remaining < 10 else colors.ACCENT_LIGHT
            draw_mini_bar(surface, _TIMER_BAR, ratio, fill)
            secs = get_font_px(_TIMER_PX, "medium").render(
                f"{int(self._timer_remaining)} s", True, colors.TEXT
            )
            surface.blit(secs, (_TIMER_BAR.right + 10, _TIMER_BAR.centery - secs.get_height() // 2))

    def _draw_bin(self, surface: pygame.Surface, x: int, kind: str) -> None:
        label, arrow, col = (
            ("Szum", "←", colors.ERROR) if kind == "noise" else ("Przydatne", "→", colors.DONE)
        )
        rect = pygame.Rect(x, _CZONE_Y, _BIN_W, _CZONE_H)
        pygame.draw.rect(surface, colors.SURFACE, rect)
        pygame.draw.rect(surface, colors.LINE, rect, 1)
        eyebrow = draw_eyebrow(surface, (x + 10, rect.y + 14), label, col)
        arrow_s = get_font_px(_ARROW_PX).render(arrow, True, col)
        surface.blit(arrow_s, (eyebrow.right + 8, eyebrow.centery - arrow_s.get_height() // 2))
        font = get_font_px(_SMALL_PX)
        y = rect.y + 44
        for c in self._cards:
            if c.assigned == kind:
                name = fit_text(font, c.feature.name_pl, _BIN_W - 8)
                surface.blit(font.render(name, True, colors.TEXT_2), (x + 4, y))
                y += _BIN_ROW_H

    def _draw_bins(self, surface: pygame.Surface) -> None:
        self._draw_bin(surface, 0, "noise")
        self._draw_bin(surface, _W - _BIN_W, "useful")

    def _draw_cards(self, surface: pygame.Surface) -> None:
        for card in self._cards:
            if card.assigned is None and card is not self._dragging:
                surface.blit(card.surface, card.rect)
                pygame.draw.rect(surface, colors.LINE, card.rect, 1, border_radius=4)
        if self._dragging is not None:
            surface.blit(self._dragging.surface, self._dragging.rect)
            pygame.draw.rect(surface, colors.ACCENT_LIGHT, self._dragging.rect, 2, border_radius=4)

    def _draw_confirm_button(self, surface: pygame.Surface) -> None:
        kind = "primary" if self._all_assigned() else "disabled"
        draw_button(surface, self._confirm_rect().topleft, _CONFIRM_LABEL, kind)

    def _draw_hint_popup(self, surface: pygame.Surface) -> None:
        card = self._hint_card
        if card is None:
            return
        if self._difficulty.hints == "full":
            r_val = card.feature.correlation
            direction = "wzrost" if r_val > 0 else "spadek"
            lines = [f"r = {r_val:+.2f} ({direction})"]
            if card.feature.hint_pl:
                lines.append(card.feature.hint_pl)
        else:
            lines = ["Sprawdź wykres uważnie"]
        draw_tooltip(surface, (card.rect.right + 6, max(_CZONE_Y + 2, card.rect.top)), lines)

    def _draw_pill(
        self,
        surface: pygame.Surface,
        text: str,
        color: colors.RGB,
        *,
        medium: bool = False,
        **anchor: tuple[int, int],
    ) -> None:
        """Draw *text* on a small SURFACE pill; *anchor* is one rect position (topleft=…)."""
        font = get_font_px(_SMALL_PX, "medium" if medium else "regular")
        label = font.render(text, True, color)
        pill = label.get_rect().inflate(2 * _MARK_PAD, 4)
        for name, value in anchor.items():
            setattr(pill, name, value)
        pygame.draw.rect(surface, colors.SURFACE, pill, border_radius=pill.h // 2)
        surface.blit(label, label.get_rect(center=pill.center))

    def _draw_reveal_overlays(self, surface: pygame.Surface) -> None:
        for card in self._cards:
            correct = (card.assigned == "useful") == card.feature.is_signal
            col = colors.DONE if correct else colors.ERROR
            home = card.home_rect
            surface.blit(card.surface, home)
            pygame.draw.rect(surface, col, home, 2, border_radius=4)
            # The mark sits just under the name bar, so it never covers the name.
            self._draw_pill(
                surface,
                "Dobrze" if correct else "Źle",
                col,
                medium=True,
                topleft=(home.x + 12, home.y + 32),
            )

            acc_with, acc_without = compute_accuracy_delta(card.feature, seed=42)
            delta_pp = int((acc_with - acc_without) * 100)
            sign = "+" if delta_pp >= 0 else ""
            self._draw_pill(
                surface,
                f"{sign}{delta_pp} pp",
                colors.TEXT_2,
                bottomleft=(home.x + 12, home.bottom - 12),
            )
            if self._difficulty.hints != "none":
                self._draw_pill(
                    surface,
                    f"r={card.feature.correlation:.2f}",
                    colors.TEXT_3,
                    bottomright=(home.right - 12, home.bottom - 12),
                )

    def _draw_reveal_summary(self, surface: pygame.Surface) -> None:
        if not self._round_results:
            return
        correct, total, score = self._round_results[-1]
        txt = f"{correct}/{total} poprawnie · +{score} pkt"
        lbl = get_font_px(_SUMMARY_PX, "semibold").render(txt, True, _result_color(correct, total))
        surface.blit(lbl, (_EDGE, _CONFIRM_Y + BUTTON_H // 2 - lbl.get_height() // 2))

    def _draw_next_round_button(self, surface: pygame.Surface) -> None:
        draw_button(surface, self._next_rect().topleft, self._next_label(), "primary")

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
