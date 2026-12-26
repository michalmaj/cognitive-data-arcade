# src/cognitive_data_arcade/games/cognitive_dashboard/info.py
from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Cognitive Dashboard",
            description_lines=[
                "Porównaj swoją wydajność w 4 klasycznych zadaniach poznawczych.",
                "Zagraj w każde zadanie (8 prób) lub wygeneruj dane syntetyczne.",
                "Na końcu zobaczysz swój profil poznawczy.",
            ],
            key_bindings=[
                ("←→↑↓", "wybierz zadanie"),
                ("Enter", "zagraj lub pokaż szczegóły"),
                ("S", "wygeneruj dane losowe"),
                ("Q", "zakończ, gdy wszystkie zadania są gotowe"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Cognitive Dashboard",
        description_lines=[
            "Compare your performance across 4 classic cognitive tasks.",
            "Play each task (8 trials) or generate synthetic data.",
            "At the end you will see your cognitive profile.",
        ],
        key_bindings=[
            ("←→↑↓", "select a task"),
            ("Enter", "play or show details"),
            ("S", "generate random data"),
            ("Q", "finish once every task is done"),
            ("Esc", "pause"),
        ],
    )
