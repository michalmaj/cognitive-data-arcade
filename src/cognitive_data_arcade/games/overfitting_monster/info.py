from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Overfitting Monster",
            description_lines=[
                "Dobierz k dla KNN i podział trening/test, by model dobrze generalizował — "
                "a nie tylko zapamiętał dane treningowe.",
                "Obserwuj na żywo dokładność na treningu i na teście.",
                "Uważaj na dużą różnicę między treningiem a testem — to znak overfittingu.",
                "5 rund — od czystych chmur po zaszumione półksiężyce.",
            ],
            key_bindings=[
                ("Suwak podziału", "podział danych trening/test"),
                ("Suwak k", "liczba sąsiadów KNN"),
                ("PPM", "podpowiedź o scenariuszu"),
                ("Enter", "zatwierdź / dalej"),
            ],
        )
    return GameInfo(
        title="Overfitting Monster",
        description_lines=[
            "Pick KNN k and the train/test split so the model generalises — "
            "not just memorises the training data.",
            "Watch the training and test accuracy live.",
            "Beware of a large gap between training and test — it is a sign of overfitting.",
            "5 rounds — from clean blobs to noisy moons.",
        ],
        key_bindings=[
            ("Split slider", "train/test data split"),
            ("k slider", "KNN neighbours"),
            ("Right-click", "hint about the scenario"),
            ("Enter", "confirm / next"),
        ],
    )
