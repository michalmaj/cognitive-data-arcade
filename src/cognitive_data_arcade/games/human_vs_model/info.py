from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Human vs Model",
            description_lines=[
                "Zmierz się z modelem językowym w 9 rundach i trzech zadaniach:",
                "klasyfikacja sentymentu, wykrywanie tekstu człowieka, uzupełnianie zdań.",
                "Pobij AI na trudnych przypadkach — za to jest bonus.",
            ],
            key_bindings=[
                ("Klik", "wybierz odpowiedź"),
                ("Enter", "następna runda / zakończ"),
            ],
        )
    return GameInfo(
        title="Human vs Model",
        description_lines=[
            "Compete against a language model in 9 rounds and three tasks:",
            "sentiment classification, spotting the human text, completing sentences.",
            "Beat the AI on hard cases — that earns a bonus.",
        ],
        key_bindings=[
            ("Click", "select answer"),
            ("Enter", "next round / finish"),
        ],
    )
