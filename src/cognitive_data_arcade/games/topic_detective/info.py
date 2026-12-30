from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Topic Detective",
            description_lines=[
                "Pięć tematów i ich odciski palców — słowa, które w nich najczęściej występują.",
                "8 misji: nazwij temat po słowach, przypisz dokument do tematu, "
                "znajdź słowo-intruza.",
                "Po każdej misji zobaczysz poprawną odpowiedź, a przy dokumencie — rozkład LDA.",
            ],
            key_bindings=[
                ("Klik", "wybierz odpowiedź"),
                ("Enter", "zatwierdź / dalej"),
                ("PPM", "podpowiedź"),
            ],
        )
    return GameInfo(
        title="Topic Detective",
        description_lines=[
            "Five topics and their fingerprints — the words that occur in them most often.",
            "8 missions: name a topic from its words, assign a document to a topic, "
            "find the intruder word.",
            "After each mission you see the right answer, and for a document the LDA mix.",
        ],
        key_bindings=[
            ("Click", "select answer"),
            ("Enter", "confirm / next"),
            ("RMB", "hint"),
        ],
    )
