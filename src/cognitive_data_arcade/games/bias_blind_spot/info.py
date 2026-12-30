from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Bias Blind Spot",
            description_lines=[
                "Algorytm ocenia wnioski kredytowe. Czy jest sprawiedliwy? Trzy role:",
                "Aplikant: przejrzyj sześć decyzji i wskaż, co je wyjaśnia (A / B / C).",
                "Inżynier: w trzech rundach usuwaj cechy modelu i obserwuj bias oraz dokładność.",
                "Wynik inżyniera łączy spadek biasu i zachowaną dokładność (0–100).",
                "Regulator: wybierz kryterium sprawiedliwości (1 / 2 / 3) i zobacz, "
                "co ono kosztuje.",
            ],
            key_bindings=[
                ("A / B / C", "odpowiedź aplikanta"),
                ("1 / 2 / 3", "kryterium regulatora"),
                ("Enter", "zatwierdź / trenuj / dalej"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Bias Blind Spot",
        description_lines=[
            "An algorithm scores loan applications. Is it fair? Three roles:",
            "Applicant: look at six decisions and pick what explains them (A / B / C).",
            "Engineer: over three rounds, remove model features and watch bias and accuracy.",
            "The engineer score combines the bias drop and the accuracy kept (0–100).",
            "Regulator: choose a fairness criterion (1 / 2 / 3) and see what it costs.",
        ],
        key_bindings=[
            ("A / B / C", "applicant's answer"),
            ("1 / 2 / 3", "regulator's criterion"),
            ("Enter", "confirm / train / next"),
            ("Esc", "pause"),
        ],
    )
