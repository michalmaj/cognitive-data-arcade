from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Misinformation Spread",
            description_lines=[
                "3 rundy, coraz większa sieć. W każdej grasz dwie role.",
                "Spreader: klikaj zdrowe węzły, żeby je zarazić. Cel: co najmniej 60% sieci.",
                "Fact-checker: plotka ruszyła już z huba. Klikaj zarażone węzły, żeby je "
                "sprostować.",
                "Ochronieni to węzły zdrowe na starcie, do których plotka nie dotarła. "
                "Cel: co najmniej 50%.",
                "Plotka rozchodzi się też sama, co 1,5 s. Każdy akt trwa najwyżej 60 s.",
            ],
            key_bindings=[
                ("LPM", "zaraź (spreader) / sprostuj (fact-checker)"),
                ("Enter", "dalej / zakończ"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Misinformation Spread",
        description_lines=[
            "3 rounds on a growing network. You play two roles in each.",
            "Spreader: click healthy nodes to infect them. Goal: at least 60% of the network.",
            "Fact-checker: the rumour has already left the hub. Click infected nodes to "
            "correct them.",
            "Protected nodes are the ones healthy at the start that the rumour never "
            "reached. Goal: at least 50%.",
            "The rumour also spreads on its own, every 1.5 s. Each act lasts at most 60 s.",
        ],
        key_bindings=[
            ("LMB", "infect (spreader) / correct (fact-checker)"),
            ("Enter", "next / finish"),
            ("Esc", "pause"),
        ],
    )
