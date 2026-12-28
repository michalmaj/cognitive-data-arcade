from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Classifier Battle",
            description_lines=[
                "Narysuj granicę między dwiema klasami punktów na wykresie.",
                "Po każdej rundzie porównasz swoją dokładność z regresją logistyczną, "
                "KNN i drzewem decyzyjnym.",
                "5 rund — od prostych chmur po splecione półksiężyce.",
            ],
            key_bindings=[
                ("LPM + przeciągnij", "narysuj granicę"),
                ("PPM", "podpowiedź o scenariuszu"),
                ("Enter", "zatwierdź / dalej"),
            ],
        )
    return GameInfo(
        title="Classifier Battle",
        description_lines=[
            "Draw a decision boundary between two classes of points.",
            "After each round, compare your accuracy against logistic regression, "
            "KNN and a decision tree.",
            "5 rounds — from simple blobs to interleaved moons.",
        ],
        key_bindings=[
            ("LMB + drag", "draw the boundary"),
            ("Right-click", "hint about the scenario"),
            ("Enter", "confirm / next"),
        ],
    )
