from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Sieć Pojęć",
            description_lines=[
                "Interaktywna sieć pojęć łącząca wszystkie 31 lekcji kursu.",
                "Nawiguj strzałkami lub myszą. ENTER otwiera wybraną lekcję.",
                "Krawędzie łączą lekcje dzielące wspólne pojęcia.",
            ],
            key_bindings=[
                ("LEWO / PRAWO", "poprzednia / następna lekcja"),
                ("ENTER", "otwórz lekcję w czytniku"),
                ("ESC", "pauza"),
            ],
        )
    return GameInfo(
        title="Concept Network",
        description_lines=[
            "An interactive concept network linking all 31 course lessons.",
            "Navigate with arrow keys or mouse. ENTER opens the selected lesson.",
            "Edges connect lessons that share common concepts.",
        ],
        key_bindings=[
            ("LEFT / RIGHT", "previous / next lesson"),
            ("ENTER", "open lesson in reader"),
            ("ESC", "pause"),
        ],
    )
