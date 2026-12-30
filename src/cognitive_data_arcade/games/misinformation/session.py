"""Misinformation Spread: the rules of an act, the act records and the session start.

Each of the 3 rounds has two acts on the same network. As the spreader, the student
infects healthy nodes while SIR spreads the rumour on its own; the act ends at 60 %
infected or after 60 s. As the fact-checker, the rumour has a head start from the hub —
the same for every student, from a fixed seed — and the student cures infected nodes; the
act ends when no node is infected or after 60 s. The fact-checker's score is the share of
the nodes healthy at the start that the rumour never reached.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cognitive_data_arcade.games.misinformation.networks import ROUNDS, build_graph
from cognitive_data_arcade.games.social_network.graph import Graph, hub_node_index, sir_step

if TYPE_CHECKING:
    from cognitive_data_arcade.games.misinformation.phase_act import PhaseActScene

TOTAL_ROUNDS = 3
ACT_SECS = 60.0
SIR_MS = 1500.0
P_INFECT = 0.4
P_RECOVER = 0.15
WIN_SPREAD = 0.60
WIN_PROTECT = 0.50
GOAL_BONUS = 10
MAX_POINTS = 660
HEAD_START_REACH = 0.40
HEAD_START_MAX_STEPS = 20
# One seed per round, picked so the head start reaches 40-50 % of the network and leaves
# at least 3 nodes infected: 47 %, 50 % and 44 % of rounds 1-3.
HEAD_START_SEEDS: dict[int, int] = {0: 0, 1: 6, 2: 1}  # round index → seed

ACTS = ("spreader", "factchecker")


@dataclass(frozen=True)
class ActRecord:
    round_idx: int
    act: str  # "spreader" | "factchecker"
    percent: int  # infected % (spreader) or protected % (fact-checker)
    bonus: int
    clicks: int

    @property
    def points(self) -> int:
        return self.percent + self.bonus


def _share(graph: Graph, states: str) -> float:
    if not graph.nodes:
        return 0.0
    return sum(1 for n in graph.nodes if n.state in states) / len(graph.nodes)


def infected_frac(graph: Graph) -> float:
    """The share of nodes infected now."""
    return _share(graph, "I")


def reached_frac(graph: Graph) -> float:
    """The share of nodes the rumour has reached: infected now or recovered."""
    return _share(graph, "IR")


def protected_frac(start: Graph, end: Graph) -> float:
    """Of the nodes healthy in *start*, the share still healthy in *end*."""
    healthy = [i for i, n in enumerate(start.nodes) if n.state == "S"]
    if not healthy:
        return 0.0
    return sum(1 for i in healthy if end.nodes[i].state == "S") / len(healthy)


def head_start(round_idx: int) -> Graph:
    """The fact-checker's start: SIR from the hub, from the round's seed, to 40 % reached."""
    graph = build_graph(ROUNDS[round_idx])
    graph.nodes[hub_node_index(graph)].state = "I"
    rng = random.Random(HEAD_START_SEEDS[round_idx])
    for _ in range(HEAD_START_MAX_STEPS):
        if reached_frac(graph) >= HEAD_START_REACH:
            break
        graph = sir_step(graph, P_INFECT, P_RECOVER, rng=rng)
    return graph


def spreader_record(round_idx: int, graph: Graph, clicks: int) -> ActRecord:
    frac = infected_frac(graph)
    bonus = GOAL_BONUS if frac >= WIN_SPREAD else 0
    return ActRecord(round_idx, "spreader", int(frac * 100), bonus, clicks)


def factchecker_record(round_idx: int, start: Graph, end: Graph, clicks: int) -> ActRecord:
    frac = protected_frac(start, end)
    bonus = GOAL_BONUS if frac >= WIN_PROTECT else 0
    return ActRecord(round_idx, "factchecker", int(frac * 100), bonus, clicks)


def network_label(round_idx: int) -> str:
    """The round's network as shown: "Losowa", "Bezskalowa", "Bezskalowa+"."""
    return ROUNDS[round_idx].label.capitalize()


def start_session() -> PhaseActScene:
    """Round 1, the spreader act, no records yet."""
    from cognitive_data_arcade.games.misinformation.phase_act import PhaseActScene

    return PhaseActScene(ROUNDS[0], 0, "spreader", [])
