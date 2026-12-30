from __future__ import annotations

import random

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.semantic_space.map_layout import (
    CLUSTER_COLORS,
    LEGEND_H,
    MAP_RECT,
    NODE_R,
    node_positions,
    place_labels,
)
from cognitive_data_arcade.games.semantic_space.missions import Mission, build_session
from cognitive_data_arcade.games.semantic_space.word_data import CLUSTERS, SIMILARITIES, WORDS
from cognitive_data_arcade.ui.lab_panel import (
    EYEBROW_GAP,
    draw_card,
    draw_key_value,
    draw_stat_row,
)
from cognitive_data_arcade.ui.round_bar import (
    CARD,
    COLUMN,
    FOOTER_Y,
    button_row,
    draw_option,
    draw_paragraph,
    draw_round_bar,
)
from cognitive_data_arcade.ui.widgets import (
    draw_button,
    draw_eyebrow,
    draw_key_hints,
    draw_mark,
    draw_mini_bar,
    draw_tooltip,
    wrap_text,
)

TOTAL_ROUNDS = 8
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
TYPE_TITLES = {
    "neighbors": "Znajdź sąsiadów",
    "odd_one_out": "Intruz w klastrze",
    "bridge": "Most semantyczny",
    "analogy": "Analogia wektorowa",
}

_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_TEXT_W = _RIGHT - _X
_SECTION_GAP = 20
_ROW_STEP = 28
_CARD_RADIUS = 12
_LABEL_PX = 13
_LABEL_PAD = 2
_HIT_R = NODE_R + 6
_RING_R = NODE_R + 4
_MARK = 2 * NODE_R  # a reveal mark fills its node's box
_OPTION_H = 40
_OPTION_GAP = 8
_FORMULA_PX = 20
_VERDICT_PX = 17
_LEGEND_DOT = 5
_FOOTER = (("klik", "wybierz słowo"), ("Enter", "zatwierdź"), ("PPM", "podpowiedź"))
_FOOTER_REVEALED = (("Enter", "dalej"), ("PPM", "podpowiedź"))


def start_session() -> PhaseMissionScene:
    """Round 1 of a new session."""
    return PhaseMissionScene(build_session(), 0, 0, [])


def label_of(key: str) -> str:
    return WORDS[key]["label"] if key in WORDS else key


def similarity_text(value: float) -> str:
    """A similarity with a decimal comma: "0,95"."""
    return f"{value:.2f}".replace(".", ",")


def _mutual_edges() -> list[tuple[str, str, float]]:
    edges = []
    for a, neighbors in SIMILARITIES.items():
        for b, sim in neighbors[:4]:
            if b > a and a in {k for k, _ in SIMILARITIES[b][:4]}:
                edges.append((a, b, sim))
    return edges


class PhaseMissionScene(Scene):
    def __init__(
        self,
        missions: list[Mission],
        round_idx: int,
        session_score: int,
        round_results: list[dict],
    ) -> None:
        self._missions = missions
        self._mission = missions[round_idx]
        self._round_idx = round_idx
        self._session_score = session_score
        self._round_results = round_results
        self._selected: set[str] = set()
        self._hover: str | None = None
        self._hint_visible = False
        self._hint_pos: tuple[int, int] = (0, 0)
        self._revealed = False
        self._round_result: dict | None = None
        self._done = False
        self._next: Scene | None = None
        self._node_pos = node_positions()

        if self._mission.type == "analogy":
            opts = self._mission.answers + self._mission.distractors
            random.shuffle(opts)
            self._analogy_opts = opts
        else:
            self._analogy_opts = []

    # ── geometry ───────────────────────────────────────────────────────────────

    def _plates(self) -> dict[str, pygame.Rect]:
        return place_labels(self._node_pos, get_font_px(_LABEL_PX), pad=_LABEL_PAD)

    def _candidates(self) -> set[str]:
        m = self._mission
        return set(m.answers + m.distractors) if m.type == "odd_one_out" else set(WORDS)

    def confirm_rect(self) -> pygame.Rect:
        return button_row([("Zatwierdź", "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def _next_label(self) -> str:
        return "Podsumowanie" if self._round_idx >= len(self._missions) - 1 else "Dalej"

    def next_rect(self) -> pygame.Rect:
        return button_row([(self._next_label(), "Enter")], _RIGHT, COLUMN.bottom - _PAD - 44)[0]

    def _options_top(self) -> int:
        top = COLUMN.y + _PAD + EYEBROW_GAP
        font = get_font_px(_FORMULA_PX, "semibold")
        lines = wrap_text(self._mission.formula, font, _TEXT_W)
        return top + len(lines) * font.get_linesize() + _SECTION_GAP

    def option_rects(self) -> list[tuple[pygame.Rect, str]]:
        y = self._options_top()
        rects = []
        for opt in self._analogy_opts:
            rects.append((pygame.Rect(_X, y, _TEXT_W, _OPTION_H), opt))
            y += _OPTION_H + _OPTION_GAP
        return rects

    def _word_at(self, pos: tuple[int, int]) -> str | None:
        mx, my = pos
        best, best_d = None, _HIT_R**2 + 1
        for key, (nx, ny) in self._node_pos.items():
            d = (mx - nx) ** 2 + (my - ny) ** 2
            if d < best_d:
                best, best_d = key, d
        if best is not None:
            return best
        for key, plate in self._plates().items():
            if plate.collidepoint(pos):
                return key
        return None

    def _can_submit(self) -> bool:
        if self._mission.type == "neighbors":
            return len(self._selected) == 3
        return len(self._selected) == 1

    # ── events ─────────────────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.MOUSEMOTION:
            self._hover = self._word_at(event.pos)
        elif event.type == pygame.KEYDOWN and (
            event.key in ENTER_KEYS or event.key == pygame.K_SPACE
        ):
            self._hint_visible = False
            if self._revealed:
                self._advance()
            elif self._can_submit():
                self._submit()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self._hint_visible = not self._hint_visible
            self._hint_pos = event.pos
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._hint_visible:
                self._hint_visible = False  # the click only closes the hint
                return
            self._handle_click(event.pos)

    def _handle_click(self, pos: tuple[int, int]) -> None:
        if self._revealed:
            if self.next_rect().collidepoint(pos):
                self._advance()
            return
        if self.confirm_rect().collidepoint(pos):
            if self._can_submit():
                self._submit()
            return
        m = self._mission
        if m.type == "analogy":
            for rect, opt in self.option_rects():
                if rect.collidepoint(pos):
                    self._selected = set() if opt in self._selected else {opt}
            return

        key = self._word_at(pos)
        if key is None or key not in self._candidates():
            return
        if m.type == "neighbors":
            if key == m.target:
                return
            if key in self._selected:
                self._selected.discard(key)
            elif len(self._selected) < 3:
                self._selected.add(key)
        else:
            self._selected = set() if key in self._selected else {key}

    # ── submit / advance ───────────────────────────────────────────────────────

    def _submit(self) -> None:
        if self._revealed or not self._selected:
            return
        m = self._mission
        if m.type == "neighbors":
            correct = sum(1 for k in self._selected if k in m.answers)
            wrong = sum(1 for k in self._selected if k not in m.answers)
            raw = correct * 10 + wrong * (-5)
            is_correct = correct == 3 and wrong == 0
        else:
            chosen = next(iter(self._selected))
            is_correct = chosen == m.answers[0]
            raw = {"odd_one_out": (20, -10), "bridge": (25, -5), "analogy": (30, 0)}[m.type][
                0 if is_correct else 1
            ]
        self._round_result = {"type": m.type, "correct": is_correct, "score": max(0, raw)}
        self._revealed = True

    def _advance(self) -> None:
        if not self._revealed or self._round_result is None:
            return
        new_score = self._session_score + self._round_result["score"]
        new_results = self._round_results + [self._round_result]
        if self._round_idx < len(self._missions) - 1:
            self._next = PhaseMissionScene(
                self._missions, self._round_idx + 1, new_score, new_results
            )
        else:
            from cognitive_data_arcade.games.semantic_space.phase_result import PhaseResultScene

            self._next = PhaseResultScene(session_score=new_score, round_results=new_results)
        self._done = True

    def _verdict(self) -> tuple[str, colors.RGB, bool]:
        r = self._round_result or {}
        if r.get("correct"):
            return "Dobrze!", colors.DONE, True
        m = self._mission
        if m.type == "neighbors" and any(k in m.answers for k in self._selected):
            return "Częściowo", colors.PUZZLE, False
        return "Niestety", colors.ERROR, False

    # ── update / draw ──────────────────────────────────────────────────────────

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        title = f"Runda {self._round_idx + 1} / {TOTAL_ROUNDS} · {TYPE_TITLES[self._mission.type]}"
        score = self._session_score
        if self._revealed and self._round_result is not None:
            title += " — wynik"
            score += self._round_result["score"]
        draw_round_bar(surface, title, self._round_idx, TOTAL_ROUNDS, score)
        self._draw_map(surface)
        self._draw_column(surface)
        draw_key_hints(
            surface, (CARD.centerx, FOOTER_Y), _FOOTER_REVEALED if self._revealed else _FOOTER
        )
        if self._hint_visible:
            draw_tooltip(
                surface, self._hint_pos, [TYPE_TITLES[self._mission.type], self._mission.hint_pl]
            )

    def _draw_map(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, colors.SURFACE, CARD, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, colors.LINE, CARD, 1, border_radius=_CARD_RADIUS)
        for a, b, sim in _mutual_edges():
            color = colors.mix(colors.LINE, colors.TEXT_3, sim)
            pygame.draw.line(surface, color, self._node_pos[a], self._node_pos[b], 1)

        m = self._mission
        candidates = self._candidates()
        target = m.target if m.type == "neighbors" else None
        for key, center in self._node_pos.items():
            color = CLUSTER_COLORS[WORDS[key]["cluster"]]
            if key not in candidates:
                color = colors.mix(color, colors.SURFACE, 0.75)
            pygame.draw.circle(surface, color, center, NODE_R)
            if key in self._selected:
                pygame.draw.circle(surface, colors.TEXT, center, _RING_R, 3)
            elif key == target:
                pygame.draw.circle(surface, colors.TEXT, center, _RING_R, 2)
            elif key == self._hover and not self._revealed:
                pygame.draw.circle(surface, colors.TEXT_2, center, _RING_R, 1)

        font = get_font_px(_LABEL_PX)
        for key, plate in self._plates().items():
            pygame.draw.rect(surface, colors.CANVAS, plate, border_radius=3)
            text_color = colors.TEXT if key in candidates else colors.TEXT_3
            label = font.render(label_of(key), True, text_color)
            surface.blit(label, (plate.x + _LABEL_PAD, plate.y))

        if self._revealed:
            self._draw_map_marks(surface)
        self._draw_legend(surface)

    def _map_marks(self) -> list[tuple[str, bool]]:
        m = self._mission
        if m.type == "analogy":
            return []
        marks = [(k, True) for k in m.answers]
        marks += [(k, False) for k in self._selected if k not in m.answers]
        return marks

    def _draw_map_marks(self, surface: pygame.Surface) -> None:
        """Each mark replaces its node's dot, so it stays inside the node's box.

        Labels never enter a node's box (``place_labels``), so a mark can neither cut a
        label nor cover another node.
        """
        for key, ok in self._map_marks():
            center = self._node_pos[key]
            pygame.draw.circle(surface, colors.CANVAS, center, NODE_R)
            rect = pygame.Rect(0, 0, _MARK, _MARK)
            rect.center = center
            draw_mark(surface, rect, ok)

    def _draw_legend(self, surface: pygame.Surface) -> None:
        font = get_font_px(_LABEL_PX)
        items = [
            (CLUSTER_COLORS[k], font.render(c["label"], True, colors.TEXT_2))
            for k, c in CLUSTERS.items()
        ]
        gap = 24
        total = sum(2 * _LEGEND_DOT + 6 + t.get_width() for _, t in items) + gap * (len(items) - 1)
        x = CARD.centerx - total // 2
        cy = MAP_RECT.bottom + LEGEND_H // 2
        for color, text in items:
            pygame.draw.circle(surface, color, (x + _LEGEND_DOT, cy), _LEGEND_DOT)
            x += 2 * _LEGEND_DOT + 6
            surface.blit(text, (x, cy - text.get_height() // 2))
            x += text.get_width() + gap

    def _draw_column(self, surface: pygame.Surface) -> None:
        m = self._mission
        eyebrow = "Wynik misji" if self._revealed else TYPE_TITLES[m.type]
        y = draw_card(surface, COLUMN, eyebrow)
        if self._revealed:
            self._draw_reveal(surface, y)
            return
        if m.type == "analogy":
            self._draw_analogy(surface)
        elif m.type == "neighbors":
            y = draw_paragraph(surface, "Kliknij 3 słowa najbardziej podobne do:", (_X, y), _TEXT_W)
            y = draw_key_value(surface, (_X, y + 6), label_of(m.target)).bottom + _SECTION_GAP
            count = get_font_px(14).render(
                f"Zaznaczono {len(self._selected)} / 3", True, colors.TEXT_2
            )
            surface.blit(count, (_X, y))
            y += count.get_height() + 8
            draw_mini_bar(
                surface,
                pygame.Rect(_X, y, _TEXT_W, 6),
                len(self._selected) / 3,
                colors.ACCENT_LIGHT,
            )
            y += 6 + 12
            for key in sorted(self._selected, key=label_of):
                text = get_font_px(15).render(label_of(key), True, colors.TEXT)
                surface.blit(text, (_X, y))
                y += _ROW_STEP
        else:
            question = (
                "Który węzeł nie pasuje do grupy?"
                if m.type == "odd_one_out"
                else "Znajdź słowo łączące dwa klastry."
            )
            y = draw_paragraph(surface, question, (_X, y), _TEXT_W, px=15, color=colors.TEXT)
            if m.type == "odd_one_out":
                note = "Aktywne są tylko 4 węzły."
                y = draw_paragraph(surface, note, (_X, y + 4), _TEXT_W, color=colors.TEXT_3)
            y += _SECTION_GAP
            if self._selected:
                chosen = f"Wybrane: {label_of(next(iter(self._selected)))}"
                draw_paragraph(surface, chosen, (_X, y), _TEXT_W, px=15, color=colors.TEXT)
            else:
                draw_paragraph(
                    surface, "Kliknij słowo na mapie.", (_X, y), _TEXT_W, color=colors.TEXT_3
                )

        kind = "primary" if self._can_submit() else "disabled"
        draw_button(surface, self.confirm_rect().topleft, "Zatwierdź", kind, keycap="Enter")

    def _draw_analogy(self, surface: pygame.Surface) -> int:
        """The formula and its four options (marked after the reveal); returns the y under them."""
        font = get_font_px(_FORMULA_PX, "semibold")
        y = COLUMN.y + _PAD + EYEBROW_GAP
        for line in wrap_text(self._mission.formula, font, _TEXT_W):
            surface.blit(font.render(line, True, colors.TEXT), (_X, y))
            y += font.get_linesize()
        answer = self._mission.answers[0]
        for rect, opt in self.option_rects():
            mark = None
            if self._revealed:
                mark = True if opt == answer else (False if opt in self._selected else None)
            draw_option(surface, rect, opt, selected=opt in self._selected, mark=mark)
            y = rect.bottom
        return y

    def _draw_reveal(self, surface: pygame.Surface, y: int) -> None:
        m = self._mission
        r = self._round_result or {"score": 0}
        if m.type == "analogy":
            y = self._draw_analogy(surface) + _SECTION_GAP
        text, color, ok = self._verdict()
        verdict = get_font_px(_VERDICT_PX, "semibold").render(text, True, color)
        draw_mark(
            surface, pygame.Rect(_X, y + (verdict.get_height() - _MARK) // 2, _MARK, _MARK), ok
        )
        surface.blit(verdict, (_X + _MARK + 8, y))
        y += verdict.get_height() + 6
        points = f"+{r['score']} pkt" if r["score"] else "0 pkt"
        y = draw_key_value(surface, (_X, y), points).bottom + _SECTION_GAP

        if m.type != "analogy":  # the analogy options carry their marks
            y = self._draw_answer(surface, y) + _SECTION_GAP

        draw_eyebrow(surface, (_X, y), "Wyjaśnienie")
        y += EYEBROW_GAP
        draw_paragraph(surface, m.hint_pl, (_X, y), _TEXT_W)
        draw_button(
            surface, self.next_rect().topleft, self._next_label(), "primary", keycap="Enter"
        )

    def _draw_answer(self, surface: pygame.Surface, y: int) -> int:
        m = self._mission
        draw_eyebrow(surface, (_X, y), "Poprawna odpowiedź")
        y += EYEBROW_GAP
        if m.type == "neighbors":
            sims = dict(SIMILARITIES.get(m.target, []))
            for key in m.answers:
                value = similarity_text(sims[key]) if key in sims else ""
                draw_stat_row(surface, _X, _RIGHT, y, label_of(key), value)
                y += _ROW_STEP
            note = f"podobieństwo do „{label_of(m.target)}”"
            y = draw_paragraph(surface, note, (_X, y), _TEXT_W, px=13, color=colors.TEXT_3)
        else:
            y = draw_paragraph(
                surface, label_of(m.answers[0]), (_X, y), _TEXT_W, px=15, color=colors.TEXT
            )
        return y

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
