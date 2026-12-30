"""The bar and the stage card You Were the Dataset's five screens share."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, draw_round_bar

TITLE = "You Were the Dataset"
STAGES = ("Twoje dane", "Odkrycie", "Profil", "Skąd ta wiedza", "Podsumowanie")
STAGE = CARD.union(COLUMN)  # the full-width card of the reveal and the connection


def draw_stage_bar(surface: pygame.Surface, stage: int, suffix: str = "") -> None:
    """The bar: "You Were the Dataset · Profil 2 / 5", one dot per stage, no score."""
    title = f"{TITLE} · {STAGES[stage]}{suffix}"
    draw_round_bar(surface, title, stage, len(STAGES), None, finished=stage == len(STAGES) - 1)


def decimal(value: float, digits: int = 1) -> str:
    """A number with a decimal comma, as Polish writes it."""
    return f"{value:.{digits}f}".replace(".", ",")
