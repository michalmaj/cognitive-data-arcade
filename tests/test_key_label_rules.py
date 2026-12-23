"""Which binding labels are real keys, and how they are shown on keycaps."""

from __future__ import annotations

import pytest

from cognitive_data_arcade.ui.key_labels import display_key, is_key_label


@pytest.mark.parametrize(
    "label",
    [
        "Esc",
        "ESC",
        "Spacja",
        "SPACJA",
        "Space",
        "Enter",
        "Tab",
        "Backspace",
        "←",
        "↑↓",
        "← / →",
        "LEFT",
        "F",
        "F5",
        "1 / 2 / 3",
        "1-4",
        "Ctrl+D",
        "R/G/B/Y",
        "A/B/C/D",
    ],
)
def test_real_keys(label: str) -> None:
    assert is_key_label(label)


@pytest.mark.parametrize(
    "label",
    [
        "(nic)",
        "(none)",
        "Klik",
        "Click",
        "LPM na wykresie",
        "Suwak k",
        "kółko myszy",
        "Random/Scale-free",
        "Enter / Zatwierdź",
        "strzałki + Enter",
        "PPM",
        "RMB",
        "Click / arrows + Enter",
    ],
)
def test_not_keys(label: str) -> None:
    assert not is_key_label(label)


def test_display_key_normalises() -> None:
    labels = ("ESC", "SPACJA", "ENTER", "LEFT", "RIGHT", "UP", "DOWN", "R/G/B/Y", "esc + ENTER")
    assert [display_key(x) for x in labels] == [
        "Esc",
        "Spacja",
        "Enter",
        "←",
        "→",
        "↑",
        "↓",
        "R/G/B/Y",
        "Esc + Enter",
    ]
