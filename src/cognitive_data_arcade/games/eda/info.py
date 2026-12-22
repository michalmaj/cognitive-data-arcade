# src/cognitive_data_arcade/games/eda/info.py
from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="EDA Sandbox",
            description_lines=[
                "Zaprojektuj symulowany eksperyment RT z dwoma warunkami.",
                "Ustaw suwaki, postaw hipotezę i kliknij GENERUJ.",
                "Obserwuj jak N, efekt i szum wpływają na wyniki.",
            ],
            key_bindings=[
                ("← / →", "zmień wartość suwaka"),
                ("Tab", "następny suwak"),
                ("Enter", "generuj dane"),
                ("L", "legenda suwaków"),
                ("H", "pomoc / intro"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="EDA Sandbox",
        description_lines=[
            "Design a simulated two-condition RT experiment.",
            "Set sliders, state a hypothesis, and click GENERATE.",
            "See how N, effect size, and noise shape the results.",
        ],
        key_bindings=[
            ("← / →", "adjust slider value"),
            ("Tab", "next slider"),
            ("Enter", "generate data"),
            ("L", "slider legend"),
            ("H", "help / intro"),
            ("Esc", "pause"),
        ],
    )
