"""The shared "what you'll learn" block: measuring, wrapping and drawing goals."""

from __future__ import annotations

import pygame
import pytest

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.ui.learning_goals import draw_goals, goal_lines, goals_height

GOALS = ("Odróżniać związek statystyczny od przyczynowego", "Krótki cel", "Trzeci cel")


@pytest.fixture(autouse=True)
def _pygame() -> None:
    pygame.init()


def test_block_height_matches_goals_height() -> None:
    surf = pygame.Surface((1024, 768))
    rect = draw_goals(surf, (100, 200), 560, "Czego się nauczysz", GOALS)
    assert rect.topleft == (100, 200) and rect.width == 560
    assert rect.height == goals_height(GOALS, 560)


def test_long_goal_wraps_and_grows_the_block() -> None:
    long = ("słowo " * 30).strip().capitalize()
    assert len(goal_lines(long, 560)) >= 2
    assert goals_height((long,), 560) > goals_height(("Krótki",), 560)


def test_no_goals_draws_nothing() -> None:
    surf = pygame.Surface((200, 200))
    surf.fill(colors.CANVAS)
    before = pygame.image.tobytes(surf, "RGB")
    rect = draw_goals(surf, (10, 10), 180, "Czego się nauczysz", ())
    assert rect.size == (0, 0) and goals_height((), 180) == 0
    assert pygame.image.tobytes(surf, "RGB") == before
