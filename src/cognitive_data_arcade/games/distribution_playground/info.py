# src/cognitive_data_arcade/games/distribution_playground/info.py
from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Distribution Playground",
            description_lines=[
                "Eksploruj trzy rodziny rozkładów statystycznych.",
                "Faza A: swobodna eksploracja parametrów.",
                "Faza B: odgadnij ukryty rozkład.",
                "Faza C: porównaj dwa rozkłady obok siebie.",
            ],
            key_bindings=[
                ("←→", "zmień fazę"),
                ("Q", "zakończ"),
                ("PPM", "wyjaśnienie parametru lub wykresu"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Distribution Playground",
        description_lines=[
            "Explore three statistical distribution families.",
            "Phase A: free parameter exploration.",
            "Phase B: guess the hidden distribution.",
            "Phase C: compare two distributions side-by-side.",
        ],
        key_bindings=[
            ("←→", "change phase"),
            ("Q", "finish"),
            ("Right-click", "explain a parameter or chart"),
            ("Esc", "pause"),
        ],
    )
