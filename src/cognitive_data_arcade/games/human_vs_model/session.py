"""What a Human vs Model session shares across its three tasks.

The session has 9 rounds: classify (3), detect (3) and complete (3). Each round scene
appends a ``RoundRecord`` for the session table, and the detect rounds take the human
text's position from ``detect_slots`` so the answer is not always "Tekst 1".
"""

from __future__ import annotations

import random
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

TOTAL_ROUNDS = 9
ROUND_OFFSET = {"classify": 0, "detect": 3, "complete": 6}
TASK_NAMES = {"classify": "Klasyfikacja", "detect": "Detekcja", "complete": "Uzupełnianie"}


class RoundRecord(NamedTuple):
    task: str  # "Klasyfikacja" | "Detekcja" | "Uzupełnianie"
    player_ok: bool
    ai_ok: bool
    points: int


def detect_slots(rng: random.Random) -> tuple[str, str, str]:
    """Where the human text goes in each detect round: "Lewy" (Tekst 1) or "Prawy" (Tekst 2).

    A shuffled triple that always holds both, so a session never has one fixed answer.
    """
    first = rng.choice(("Lewy", "Prawy"))
    second = "Prawy" if first == "Lewy" else "Lewy"
    slots = [first, second, rng.choice((first, second))]
    rng.shuffle(slots)
    return slots[0], slots[1], slots[2]


def start_session(seed: int | None = None) -> PhaseClassifyScene:
    """Round 1 of a new session, with a fresh draw of the detect text order."""
    from cognitive_data_arcade.games.human_vs_model.challenge_data import CLASSIFY_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

    slots = detect_slots(random.Random(seed))
    return PhaseClassifyScene(CLASSIFY_CHALLENGES, 0, 0, 0, records=[], slots=slots)
