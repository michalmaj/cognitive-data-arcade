from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Semantic Space Explorer",
            description_lines=[
                "Mapa 50 polskich słów: im bliżej i w tym samym klastrze, tym bardziej podobne.",
                "8 misji: znajdź sąsiadów, wskaż intruza, znajdź most między klastrami, "
                "rozwiąż analogię wektorową.",
                "Po każdej misji zobaczysz poprawną odpowiedź na mapie.",
            ],
            key_bindings=[
                ("Klik na słowo", "wybierz słowo"),
                ("Enter", "zatwierdź / dalej"),
                ("PPM", "podpowiedź"),
            ],
        )
    return GameInfo(
        title="Semantic Space Explorer",
        description_lines=[
            "A map of 50 Polish words: the closer and in the same cluster, the more similar.",
            "8 missions: find neighbours, spot the odd one out, find a bridge between clusters, "
            "solve a vector analogy.",
            "After each mission you see the right answer on the map.",
        ],
        key_bindings=[
            ("Click a word", "select the word"),
            ("Enter", "confirm / next"),
            ("RMB", "hint"),
        ],
    )
