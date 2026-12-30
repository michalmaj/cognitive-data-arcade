"""Social Network Simulator: build a network, compare it with a generated one, run SIR.

The lab look: a title bar with "Q zakończ", the student's network and the comparison
network in two cards, and the build and epidemic tools in a panel underneath.
"""

from __future__ import annotations

import copy
import math

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.social_network.graph import (
    Graph,
    Node,
    generate_random,
    generate_scale_free,
    hub_node_index,
    periphery_node_index,
    sir_step,
)
from cognitive_data_arcade.games.social_network.net_view import (
    NODE_R,
    draw_network,
    draw_sir_legend,
)
from cognitive_data_arcade.ui.lab_panel import draw_card
from cognitive_data_arcade.ui.phase_bar import SUMMARY_HINT, draw_title_bar, title_finish_at
from cognitive_data_arcade.ui.round_bar import FOOTER_Y
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    ButtonKind,
    button_size,
    draw_button,
    draw_key_hints,
    draw_segmented,
    draw_slider,
    draw_summary_panel,
    segmented_layout,
    wrap_text,
)

TITLE = "Social Network Simulator"

LEFT_CARD = pygame.Rect(24, 64, 476, 456)
RIGHT_CARD = pygame.Rect(524, 64, 476, 456)
TOOLS = pygame.Rect(24, 536, 976, 188)

_MAX_NODES = 30
_NODE_RADIUS = NODE_R
_P_INFECT = 0.4
_P_RECOVER = 0.25
_SIR_TICK_MS = 300.0
_RNG_P = 0.3

_PAD = 16
_HEADER_H = 40  # the eyebrow strip at the top of a network card
_METRICS_H = 36  # the metrics strip at the bottom of a network card
_GEN_INSET = 40  # the generated network's circle stays this far inside its card
_ROW_GAP = 8
_BTN_GAP = 8
_TEXT_PX = 14
_HINT_PX = 13
_SLIDER_W = 120
_GROUP_GAP = 24  # between the build and the epidemic group
_SUMMARY_AUTO_MS = 10_000

_LABEL_RANDOM = "Losowa"
_LABEL_SCALE_FREE = "Bezskalowa"
_TYPE_LABELS = {"RANDOM": "sieć losowa", "SCALE-FREE": "sieć bezskalowa"}
_MODES = ("add_node", "add_edge")
_MODE_LABELS = ["Węzeł", "Krawędź"]
_MODE_HINTS = {
    "add_node": "kliknij w sieci, aby dodać węzeł",
    "add_edge": "kliknij dwa węzły, aby je połączyć",
}
_EMPTY_LEFT = "Kliknij tutaj, aby dodać pierwszy węzeł."
_EMPTY_RIGHT = "Kliknij „Losowa” albo „Bezskalowa”, żeby wygenerować sieć z tą samą liczbą węzłów."
_FOOTER = [("LPM", "węzeł / połączenie"), (("←", "→"), "p zarażenia"), ("Q", "zakończ")]


def net_area(card: pygame.Rect) -> pygame.Rect:
    """Where a card's network is drawn: the card minus its eyebrow and metrics strips."""
    return pygame.Rect(card.x + 8, card.y + _HEADER_H, card.w - 16, card.h - _HEADER_H - _METRICS_H)


def _build_group() -> pygame.Rect:
    return pygame.Rect(TOOLS.x, TOOLS.y, LEFT_CARD.w, TOOLS.h)


def _spread_group() -> pygame.Rect:
    return pygame.Rect(RIGHT_CARD.x, TOOLS.y, RIGHT_CARD.w, TOOLS.h)


def _row(labels: list[str], x: int, y: int) -> list[pygame.Rect]:
    rects = []
    for label in labels:
        w, h = button_size(label)
        rects.append(pygame.Rect(x, y, w, h))
        x += w + _BTN_GAP
    return rects


def _share(graph: Graph, state: str) -> float:
    return sum(1 for nd in graph.nodes if nd.state == state) / (len(graph.nodes) or 1) * 100


def _fmt_p(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


class SocialNetworkScene(Scene):
    def __init__(self, pm=None, strings=None) -> None:
        self._pm = pm
        self._strings = strings
        self._left: Graph = Graph()
        self._right: Graph | None = None
        self._right_type: str = ""
        self._mode: str = "add_node"
        self._state: str = "build"
        self._selected_node: int | None = None
        self._auto_play: bool = False
        self._sir_timer: float = 0.0
        self._step_count: int = 0
        self._sir_steps_run: int = 0
        self._max_i_left: float = 0.0
        self._session_max_i: float = 0.0  # the summary's peak, over every run this session
        self._max_i_right: float = 0.0
        self._p_infect: float = _P_INFECT
        self._done: bool = False
        self._done_session: bool = False
        self._next: Scene | None = None
        self._next_cache: Scene | None = None
        self._show_summary: bool = False
        self._summary_timer: float = 0.0
        self._session_start_ms: int = pygame.time.get_ticks()

        build, spread = _build_group(), _spread_group()
        row1 = build.y + 16 + 26  # under the group's eyebrow
        row2 = row1 + BUTTON_H + _ROW_GAP
        self._seg_track, segs = segmented_layout(_MODE_LABELS, (build.x + _PAD, row1))
        self._seg_track.centery = row1 + BUTTON_H // 2
        for seg in segs:
            seg.centery = self._seg_track.centery
        self._seg_node, self._seg_edge = segs
        self._btn_random, self._btn_scale_free, self._btn_clear = _row(
            [_LABEL_RANDOM, _LABEL_SCALE_FREE, "Wyczyść"], build.x + _PAD, row2
        )
        self._btn_hub, self._btn_periphery, self._btn_reset_spread = _row(
            ["Od huba", "Od peryferium", "Reset epidemii"], spread.x + _PAD, row1
        )
        self._btn_step, self._btn_auto = _row(["Krok", "Auto"], spread.x + _PAD, row2)
        slider_x = self._btn_auto.right + _GROUP_GAP
        self._slider_pos = (slider_x, row2 + 2)
        self._slider_rect = pygame.Rect(slider_x - 8, row2, _SLIDER_W + 16, BUTTON_H)
        self._legend_pos = (spread.x + _PAD, row2 + BUTTON_H + 12)

    # ------------------------------------------------------------------
    # Scene protocol

    def is_done(self) -> bool:
        return self._done or self._done_session

    def next_scene(self) -> Scene | None:
        if self._done_session:
            if self._next_cache is None:
                self._next_cache = self._build_next_scene()
            return self._next_cache
        return self._next

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, 30 + self._sir_steps_run * 2)
        session = SessionResult(
            task_name="social_network_simulator",
            participant_id=self._pm.load().device_uuid,
            session_id="social_session",
            total_trials=max(1, self._sir_steps_run),
            correct_trials=min(self._sir_steps_run, max(1, self._sir_steps_run)),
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

    # ------------------------------------------------------------------
    # Event handling

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._show_summary:
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                self._summary_timer = _SUMMARY_AUTO_MS + 1
                self._done_session = True
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._on_click(event.pos)
        elif event.type == pygame.KEYDOWN:
            self._on_key(event.key)

    def _open_summary(self) -> None:
        self._show_summary = True
        self._summary_timer = 0.0

    def _on_click(self, pos: tuple[int, int]) -> None:
        mx, my = pos

        if title_finish_at(pos):
            self._open_summary()
            return
        # Always active
        if self._btn_clear.collidepoint(mx, my):
            self._clear()
            return

        if self._state == "build":
            if self._seg_node.collidepoint(mx, my):
                self._mode = "add_node"
                self._selected_node = None
                return
            if self._seg_edge.collidepoint(mx, my):
                self._mode = "add_edge"
                self._selected_node = None
                return
            if self._btn_random.collidepoint(mx, my) and self._left.nodes:
                n = len(self._left.nodes)
                self._right = generate_random(n, _RNG_P, *self._gen_panel())
                self._right_type = "RANDOM"
                return
            if self._btn_scale_free.collidepoint(mx, my) and self._left.nodes:
                n = len(self._left.nodes)
                self._right = generate_scale_free(n, 2, *self._gen_panel())
                self._right_type = "SCALE-FREE"
                return

        # Epidemic buttons
        if self._btn_hub.collidepoint(mx, my) and self._state == "build":
            self._start_spread(from_hub=True)
            return
        if self._btn_periphery.collidepoint(mx, my) and self._state == "build":
            self._start_spread(from_hub=False)
            return
        if self._btn_step.collidepoint(mx, my) and self._state == "spread":
            self._do_sir_step()
            return
        if self._btn_auto.collidepoint(mx, my) and self._state == "spread":
            self._auto_play = not self._auto_play
            return
        if self._btn_reset_spread.collidepoint(mx, my) and self._state == "spread":
            self._reset_spread()
            return

        # Slider
        if self._slider_rect.collidepoint(mx, my):
            frac = (mx - self._slider_pos[0]) / _SLIDER_W
            step = round(min(1.0, max(0.0, frac)) * 8)
            self._p_infect = max(0.1, min(0.9, round((step + 1) * 0.1, 1)))
            return

        # The student's network — build mode only
        if self._state == "build" and net_area(LEFT_CARD).collidepoint(mx, my):
            if self._mode == "add_node":
                self._add_node(float(mx), float(my))
            elif self._mode == "add_edge":
                self._click_edge(mx, my)

    @staticmethod
    def _gen_panel() -> tuple[int, int]:
        """The generators' (panel_x, panel_w): their circle is centred in the right card."""
        return RIGHT_CARD.x + _GEN_INSET, RIGHT_CARD.w - 2 * _GEN_INSET

    def _on_key(self, key: int) -> None:
        if key == pygame.K_q:
            self._open_summary()
        elif key == pygame.K_LEFT:
            self._p_infect = max(0.1, round(self._p_infect - 0.1, 1))
        elif key == pygame.K_RIGHT:
            self._p_infect = min(0.9, round(self._p_infect + 0.1, 1))

    # ------------------------------------------------------------------
    # Build-mode helpers

    def _add_node(self, x: float, y: float) -> None:
        if len(self._left.nodes) >= _MAX_NODES:
            return
        self._left.nodes.append(Node(x=x, y=y))

    def _click_edge(self, mx: int, my: int) -> None:
        hit = self._nearest_node(self._left, mx, my)
        if hit is None:
            return
        if self._selected_node is None:
            self._selected_node = hit
        else:
            a, b = self._selected_node, hit
            self._selected_node = None
            if a == b:
                return
            if a > b:
                a, b = b, a
            if (a, b) not in self._left.edges:
                self._left.edges.append((a, b))
                self._left.nodes[a].degree += 1
                self._left.nodes[b].degree += 1

    def _nearest_node(self, graph: Graph, mx: int, my: int) -> int | None:
        for i, nd in enumerate(graph.nodes):
            if math.hypot(nd.x - mx, nd.y - my) <= _NODE_RADIUS + 4:
                return i
        return None

    def _clear(self) -> None:
        self._left = Graph()
        self._right = None
        self._right_type = ""
        self._mode = "add_node"
        self._state = "build"
        self._selected_node = None
        self._auto_play = False
        self._sir_timer = 0.0
        self._step_count = 0
        self._max_i_left = 0.0
        self._max_i_right = 0.0

    # ------------------------------------------------------------------
    # Spread helpers

    def _start_spread(self, from_hub: bool) -> None:
        if not self._left.nodes:
            return
        # Reset left network nodes to S, set patient zero
        self._left = copy.deepcopy(self._left)
        for nd in self._left.nodes:
            nd.state = "S"
        idx_l = hub_node_index(self._left) if from_hub else periphery_node_index(self._left)
        self._left.nodes[idx_l].state = "I"
        # Reset right network nodes to S, set patient zero
        if self._right is not None:
            self._right = copy.deepcopy(self._right)
            for nd in self._right.nodes:
                nd.state = "S"
            idx_r = hub_node_index(self._right) if from_hub else periphery_node_index(self._right)
            self._right.nodes[idx_r].state = "I"
        self._step_count = 0
        self._max_i_left = 0.0
        self._max_i_right = 0.0
        self._auto_play = False
        self._sir_timer = 0.0
        self._state = "spread"

    def _do_sir_step(self) -> None:
        self._left = sir_step(self._left, self._p_infect, _P_RECOVER)
        self._step_count += 1
        self._sir_steps_run += 1
        n_left = len(self._left.nodes) or 1
        i_frac_left = sum(1 for nd in self._left.nodes if nd.state == "I") / n_left * 100
        if i_frac_left > self._max_i_left:
            self._max_i_left = i_frac_left
        self._session_max_i = max(self._session_max_i, i_frac_left)
        if self._right is not None:
            self._right = sir_step(self._right, self._p_infect, _P_RECOVER)
            n_right = len(self._right.nodes) or 1
            i_frac_right = sum(1 for nd in self._right.nodes if nd.state == "I") / n_right * 100
            if i_frac_right > self._max_i_right:
                self._max_i_right = i_frac_right

    def _reset_spread(self) -> None:
        for nd in self._left.nodes:
            nd.state = "S"
        if self._right is not None:
            for nd in self._right.nodes:
                nd.state = "S"
        self._step_count = 0
        self._max_i_left = 0.0
        self._max_i_right = 0.0
        self._auto_play = False
        self._sir_timer = 0.0
        self._state = "build"

    # ------------------------------------------------------------------
    # Update

    def update(self, dt_ms: float = 0.0) -> None:
        if self._show_summary:
            self._summary_timer += dt_ms
            if self._summary_timer >= 10_000:
                self._done_session = True
            return

        if self._state == "spread" and self._auto_play:
            self._sir_timer += dt_ms
            if self._sir_timer >= _SIR_TICK_MS:
                self._sir_timer -= _SIR_TICK_MS
                self._do_sir_step()

    # ------------------------------------------------------------------
    # Drawing

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_title_bar(surface, TITLE)
        self._draw_left_card(surface)
        self._draw_right_card(surface)
        self._draw_build_group(surface)
        self._draw_spread_group(surface)
        draw_key_hints(surface, (surface.get_width() // 2, FOOTER_Y), _FOOTER)
        if self._show_summary:
            draw_summary_panel(
                surface, f"{TITLE} — podsumowanie", self._summary_lines(), SUMMARY_HINT
            )

    def _summary_lines(self) -> list[str]:
        seconds = max(0, pygame.time.get_ticks() - self._session_start_ms) // 1000
        return [
            f"Czas sesji: {seconds // 60} min {seconds % 60} s",
            f"Kroki SIR: {self._sir_steps_run}",
            f"Maks. zarażonych (Twoja sieć): {self._session_max_i:.0f}%",
        ]

    # --- network cards ------------------------------------------------------------

    def _card_header(
        self, surface: pygame.Surface, card: pygame.Rect, eyebrow: str, info: str
    ) -> None:
        draw_card(surface, card, eyebrow)
        if info:
            text = get_font_px(_HINT_PX).render(info, True, colors.TEXT_2)
            surface.blit(text, (card.right - _PAD - text.get_width(), card.y + 14))

    def _draw_empty(self, surface: pygame.Surface, card: pygame.Rect, message: str) -> None:
        font = get_font_px(_TEXT_PX)
        area = net_area(card)
        lines = wrap_text(message, font, area.w - 2 * _PAD)
        y = area.centery - len(lines) * font.get_linesize() // 2
        for line in lines:
            text = font.render(line, True, colors.TEXT_3)
            surface.blit(text, (area.centerx - text.get_width() // 2, y))
            y += font.get_linesize()

    def _draw_metrics(
        self, surface: pygame.Surface, card: pygame.Rect, graph: Graph, max_i: float
    ) -> None:
        text = f"krok {self._step_count} · maks. I {max_i:.0f}% · R {_share(graph, 'R'):.0f}%"
        rendered = get_font_px(_TEXT_PX).render(text, True, colors.TEXT)
        y = card.bottom - _METRICS_H + (_METRICS_H - rendered.get_height()) // 2 - 4
        surface.blit(rendered, (card.x + _PAD, y))

    @staticmethod
    def _hub(graph: Graph) -> int | None:
        return hub_node_index(graph) if graph.edges else None

    def _draw_left_card(self, surface: pygame.Surface) -> None:
        info = f"węzły {len(self._left.nodes)} / {_MAX_NODES} · krawędzie {len(self._left.edges)}"
        self._card_header(surface, LEFT_CARD, "Twoja sieć", info)
        if not self._left.nodes:
            self._draw_empty(surface, LEFT_CARD, _EMPTY_LEFT)
            return
        draw_network(surface, self._left, hub=self._hub(self._left), hover=self._selected_node)
        self._draw_metrics(surface, LEFT_CARD, self._left, self._max_i_left)

    def _draw_right_card(self, surface: pygame.Surface) -> None:
        self._card_header(surface, RIGHT_CARD, "Porównanie", _TYPE_LABELS.get(self._right_type, ""))
        if self._right is None:
            self._draw_empty(surface, RIGHT_CARD, _EMPTY_RIGHT)
            return
        draw_network(surface, self._right, hub=self._hub(self._right))
        self._draw_metrics(surface, RIGHT_CARD, self._right, self._max_i_right)

    # --- tools --------------------------------------------------------------------

    @staticmethod
    def _button(surface: pygame.Surface, rect: pygame.Rect, label: str, kind: ButtonKind) -> None:
        draw_button(surface, rect.topleft, label, kind)

    def _draw_build_group(self, surface: pygame.Surface) -> None:
        draw_card(surface, _build_group(), "Budowa")
        building = self._state == "build"
        draw_segmented(
            surface,
            self._seg_track,
            [self._seg_node, self._seg_edge],
            _MODE_LABELS,
            _MODES.index(self._mode),
            enabled=building,
        )
        if building:
            hint = get_font_px(_HINT_PX).render(_MODE_HINTS[self._mode], True, colors.TEXT_3)
            y = self._seg_track.centery - hint.get_height() // 2
            surface.blit(hint, (self._seg_track.right + 12, y))
        gen: ButtonKind = "secondary" if building and self._left.nodes else "disabled"
        self._button(surface, self._btn_random, _LABEL_RANDOM, gen)
        self._button(surface, self._btn_scale_free, _LABEL_SCALE_FREE, gen)
        self._button(surface, self._btn_clear, "Wyczyść", "secondary")

    def _draw_spread_group(self, surface: pygame.Surface) -> None:
        draw_card(surface, _spread_group(), "Epidemia")
        building = self._state == "build"
        start: ButtonKind = "secondary" if building and self._left.nodes else "disabled"
        run: ButtonKind = "disabled" if building else "secondary"
        self._button(surface, self._btn_hub, "Od huba", start)
        self._button(surface, self._btn_periphery, "Od peryferium", start)
        self._button(surface, self._btn_reset_spread, "Reset epidemii", run)
        self._button(surface, self._btn_step, "Krok", run)
        auto: ButtonKind = "primary" if self._auto_play and not building else run
        self._button(surface, self._btn_auto, "Auto", auto)
        draw_slider(
            surface,
            self._slider_pos,
            _SLIDER_W,
            (self._p_infect - 0.1) / 0.8,
            "p zarażenia",
            _fmt_p(self._p_infect),
        )
        draw_sir_legend(surface, self._legend_pos)
