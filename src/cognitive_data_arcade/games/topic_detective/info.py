from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Topic Detective",
            description_lines=[
                "Odkryj ukryte tematy w dokumentach tekstowych.",
                "8 misji: nazwij temat, przypisz dokument, znajdź intruza.",
                "Naucz się jak LDA koduje tematy jako rozkłady słów.",
            ],
            key_bindings=[
                ("Klik", "wybierz odpowiedź"),
                ("Spacja", "zatwierdź odpowiedź"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Topic Detective",
        description_lines=[
            "Uncover hidden topics in text documents.",
            "8 missions: name topic, assign document, find intruder.",
            "Learn how LDA encodes topics as word distributions.",
        ],
        key_bindings=[
            ("Click", "select answer"),
            ("Space", "submit answer"),
            ("Esc", "pause"),
        ],
    )
