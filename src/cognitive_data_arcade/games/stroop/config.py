from __future__ import annotations

from dataclasses import dataclass

import pygame

# Ink colours of the stimulus words. They are part of the experiment, not of the UI
# theme, so they keep their exact values (the `_STIM_` prefix exempts them from the
# colour-token rule).
_STIM_RED = (231, 76, 60)
_STIM_GREEN = (39, 174, 96)
_STIM_BLUE = (41, 128, 185)
_STIM_YELLOW = (243, 156, 18)

# (word shown, colour name, ink colour, response key)
COLORS: list[tuple[str, str, tuple[int, int, int], int]] = [
    ("CZERWONY", "red", _STIM_RED, pygame.K_r),
    ("ZIELONY", "green", _STIM_GREEN, pygame.K_g),
    ("NIEBIESKI", "blue", _STIM_BLUE, pygame.K_b),
    ("ŻÓŁTY", "yellow", _STIM_YELLOW, pygame.K_y),
]


@dataclass(frozen=True)
class StroopConfig:
    num_trials: int = 36
    trials_per_block: int = 36
    num_colors: int = 3
    iti_min_ms: int = 800
    iti_max_ms: int = 1500
    feedback_duration_ms: int = 600
    timeout_ms: int = 3000
    ap_per_correct: int = 2


EASY = StroopConfig(num_colors=2, num_trials=36, trials_per_block=36)
MEDIUM = StroopConfig(num_colors=3, num_trials=36, trials_per_block=36)
HARD = StroopConfig(num_colors=4, num_trials=36, trials_per_block=36)
STANDARD = MEDIUM  # alias — menu.py unchanged
