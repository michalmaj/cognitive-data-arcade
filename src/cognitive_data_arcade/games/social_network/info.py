from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Social Network Simulator",
            description_lines=[
                "Zbuduj własną sieć: dodawaj węzły i łącz je krawędziami.",
                "„Losowa” i „Bezskalowa” tworzą obok sieć z tą samą liczbą węzłów.",
                "Uruchom epidemię SIR od huba albo od peryferium i porównaj obie sieci.",
                "Suwak ustawia prawdopodobieństwo zarażenia.",
            ],
            key_bindings=[
                ("LPM", "węzeł / połączenie"),
                ("← →", "p zarażenia"),
                ("Q", "zakończ"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Social Network Simulator",
        description_lines=[
            "Build your own network: add nodes and connect them with edges.",
            "“Losowa” (random) and “Bezskalowa” (scale-free) build a network of the same size.",
            "Start an SIR epidemic from the hub or the periphery and compare both networks.",
            "The slider sets the infection probability.",
        ],
        key_bindings=[
            ("LMB", "node / connection"),
            ("← →", "infection p"),
            ("Q", "finish"),
            ("Esc", "pause"),
        ],
    )
