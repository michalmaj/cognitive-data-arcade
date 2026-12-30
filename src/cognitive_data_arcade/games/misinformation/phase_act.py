"""One act of Misinformation Spread: the network in the card, the role and status in the column."""

from __future__ import annotations

import copy
import math

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.misinformation.networks import NetworkConfig, build_graph
from cognitive_data_arcade.games.misinformation.session import (
    ACT_SECS,
    P_INFECT,
    P_RECOVER,
    SIR_MS,
    TOTAL_ROUNDS,
    WIN_SPREAD,
    ActRecord,
    factchecker_record,
    head_start,
    infected_frac,
    network_label,
    protected_frac,
    spreader_record,
)
from cognitive_data_arcade.games.social_network.graph import Graph, hub_node_index, sir_step
from cognitive_data_arcade.games.social_network.net_view import (
    draw_network,
    draw_sir_legend,
    node_at,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, draw_paragraph, draw_round_bar
from cognitive_data_arcade.ui.widgets import draw_eyebrow, draw_mini_bar

# build_graph lays its circle out around (512, 310); this centres it in the card.
OFFSET = (CARD.centerx - 512, CARD.centery - 310)

ROLE_NAMES = {"spreader": "Spreader", "factchecker": "Fact-checker"}
GOALS = {
    "spreader": "Zaraź co najmniej 60% sieci.",
    "factchecker": "Ochroń co najmniej 50% zdrowych węzłów.",
}
_INSTRUCTIONS = {
    "spreader": "Klikaj zdrowe węzły, żeby je zarazić. Plotka rozchodzi się też sama.",
    "factchecker": (
        "Plotka ruszyła z huba, zanim zaczął się akt. Klikaj zarażone węzły, "
        "żeby je sprostować, zanim dotrze do zdrowych."
    ),
}
R_LABELS = {"spreader": "odporny", "factchecker": "sprostowany"}

PAD = 16
X = COLUMN.x + PAD
RIGHT = COLUMN.right - PAD
SECTION_GAP = 20
_ROLE_PX = 20
_STAT_PX = 15
_BAR_H = 6
_LEGEND_Y = CARD.bottom - PAD - 16


def bar_title(round_idx: int, act: str, suffix: str = "") -> str:
    return f"Runda {round_idx + 1} / {TOTAL_ROUNDS} · {ROLE_NAMES[act]}{suffix}"


def session_points(records: list[ActRecord]) -> int:
    return sum(r.points for r in records)


def draw_network_card(
    surface: pygame.Surface,
    round_idx: int,
    act: str,
    graph: Graph,
    *,
    hover: int | None = None,
) -> None:
    """The card: the round's network with its hub, and the SIR legend under it."""
    eyebrow = f"Sieć {network_label(round_idx).lower()} · {len(graph.nodes)} węzłów"
    draw_card(surface, CARD, eyebrow)
    draw_network(surface, graph, offset=OFFSET, hub=hub_node_index(graph), hover=hover)
    draw_sir_legend(surface, (CARD.x + PAD, _LEGEND_Y), r_label=R_LABELS[act])


def draw_stat(surface: pygame.Surface, y: int, eyebrow: str, value: str) -> int:
    """An eyebrow and a 15 px TEXT value under it; returns the y under the value."""
    draw_eyebrow(surface, (X, y), eyebrow)
    text = get_font_px(_STAT_PX, "medium").render(value, True, colors.TEXT)
    return surface.blit(text, (X, y + EYEBROW_GAP)).bottom


def draw_stat_bar(surface: pygame.Surface, y: int, frac: float, fill: colors.RGB) -> int:
    """A thin bar 6 px under *y*; returns the y under it plus the section gap."""
    bar = pygame.Rect(X, y + 6, RIGHT - X, _BAR_H)
    draw_mini_bar(surface, bar, frac, fill)
    return bar.bottom + SECTION_GAP


def clock_text(ms_left: float) -> str:
    seconds = max(0, math.ceil(ms_left / 1000))
    return f"{seconds // 60}:{seconds % 60:02d}"


class PhaseActScene(Scene):
    def __init__(
        self,
        cfg: NetworkConfig,
        round_idx: int,  # 0-based index into ROUNDS
        act: str,  # "spreader" | "factchecker"
        records: list[ActRecord],
    ) -> None:
        self._cfg = cfg
        self._round_idx = round_idx
        self._act = act
        self._records = list(records)

        self._start: Graph | None = None
        if act == "spreader":
            self._graph = build_graph(cfg)
            self._graph.nodes[0].state = "I"
        else:
            self._graph = head_start(round_idx)
            self._start = copy.deepcopy(self._graph)

        self._hub_idx = hub_node_index(self._graph)
        self._clicks = 0
        self._timer_ms = 0.0
        self._sir_timer = 0.0
        self._hover: int | None = None
        self._done = False
        self._next: Scene | None = None

    # --- rules ----------------------------------------------------------------

    def _clickable(self, idx: int) -> bool:
        wanted = "S" if self._act == "spreader" else "I"
        return self._graph.nodes[idx].state == wanted

    def _node_at(self, pos: tuple[int, int]) -> int | None:
        return node_at(self._graph, pos, offset=OFFSET, hub=self._hub_idx)

    def _over(self) -> bool:
        if self._act == "spreader":
            return infected_frac(self._graph) >= WIN_SPREAD
        return not any(n.state == "I" for n in self._graph.nodes)

    def _record(self) -> ActRecord:
        if self._start is None:
            return spreader_record(self._round_idx, self._graph, self._clicks)
        return factchecker_record(self._round_idx, self._start, self._graph, self._clicks)

    def _end_act(self) -> None:
        """Close the act once: its record goes on to the act result."""
        if self._done:
            return
        from cognitive_data_arcade.games.misinformation.phase_act_result import (
            PhaseActResultScene,
        )

        records = self._records + [self._record()]
        self._next = PhaseActResultScene(
            self._cfg, self._round_idx, self._act, records, self._graph
        )
        self._done = True

    # --- scene ----------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.MOUSEMOTION:
            hit = self._node_at(event.pos)
            self._hover = hit if hit is not None and self._clickable(hit) else None
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            hit = self._node_at(event.pos)
            if hit is None or not self._clickable(hit):
                return
            self._graph.nodes[hit].state = "I" if self._act == "spreader" else "R"
            self._clicks += 1
            self._hover = None

    def update(self, dt_ms: float = 0.0) -> None:
        if self._done:
            return
        self._timer_ms += dt_ms
        self._sir_timer += dt_ms
        if self._sir_timer >= SIR_MS:
            self._sir_timer -= SIR_MS
            self._graph = sir_step(self._graph, p_infect=P_INFECT, p_recover=P_RECOVER)
            if self._hover is not None and not self._clickable(self._hover):
                self._hover = None
        if self._over() or self._timer_ms >= ACT_SECS * 1000:
            self._end_act()

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_round_bar(
            surface,
            bar_title(self._round_idx, self._act),
            self._round_idx,
            TOTAL_ROUNDS,
            session_points(self._records),
        )
        draw_network_card(surface, self._round_idx, self._act, self._graph, hover=self._hover)
        self._draw_column(surface)

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Rola")
        role = get_font_px(_ROLE_PX, "semibold").render(ROLE_NAMES[self._act], True, colors.TEXT)
        y = surface.blit(role, (X, y)).bottom + 6
        y = draw_paragraph(surface, GOALS[self._act], (X, y), RIGHT - X) + SECTION_GAP

        total_ms = ACT_SECS * 1000
        left_ms = max(0.0, total_ms - self._timer_ms)
        draw_eyebrow(surface, (X, y), "Czas")
        clock = draw_key_value(surface, (X, y + EYEBROW_GAP), clock_text(left_ms))
        y = draw_stat_bar(surface, clock.bottom, left_ms / total_ms, colors.ACCENT_LIGHT)

        infected = infected_frac(self._graph)
        y = draw_stat(surface, y, "Zarażone", f"{int(infected * 100)}% sieci")
        y = draw_stat_bar(surface, y, infected, colors.ERROR)

        if self._start is not None:
            protected = protected_frac(self._start, self._graph)
            y = draw_stat(surface, y, "Ochronieni", f"{int(protected * 100)}% zdrowych")
            y = draw_stat_bar(surface, y, protected, colors.DONE)

        y = draw_stat(surface, y, "Kliknięcia", str(self._clicks)) + SECTION_GAP
        draw_paragraph(surface, _INSTRUCTIONS[self._act], (X, y), RIGHT - X, px=13)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
