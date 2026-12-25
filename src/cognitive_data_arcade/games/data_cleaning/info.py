# src/cognitive_data_arcade/games/data_cleaning/info.py
from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Data Quality Lab",
            description_lines=[
                "Masz dane z eksperymentu behawioralnego. Znajdź i popraw błędy w zbiorze.",
                "Wybierz poziom trudności, przeglądaj wiersze i zaznaczaj te z błędami.",
                "W fazie poprawy zdecyduj, co zrobić z każdym zaznaczonym wierszem.",
            ],
            key_bindings=[
                ("1 / 2 / 3", "poziom trudności"),
                ("← / →", "zmień poziom"),
                ("Enter", "start / zatwierdź"),
                ("Spacja", "flaguj wiersz"),
                ("H", "wskazówka dla bieżącego wiersza (Średni)"),
                ("F", "gotowe — popraw błędy"),
                ("L", "legenda kolumn"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Data Quality Lab",
        description_lines=[
            "You have data from a behavioural experiment. Find and fix errors in the dataset.",
            "Choose a difficulty level, browse rows and flag those with errors.",
            "In the fix phase, decide what to do with each flagged row.",
        ],
        key_bindings=[
            ("1 / 2 / 3", "difficulty level"),
            ("← / →", "change level"),
            ("Enter", "start / confirm"),
            ("Space", "flag row"),
            ("H", "hint for current row (Medium)"),
            ("F", "done — fix the errors"),
            ("L", "column legend"),
            ("Esc", "pause"),
        ],
    )
