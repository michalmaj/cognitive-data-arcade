from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings is not None and strings.language == "pl":
        return GameInfo(
            title="The Architect's Trial",
            description_lines=[
                "Projektujesz system AI dla instytucji publicznej. Najpierw wybierz domenę.",
                "Trzy decyzje: dane, model i miara sukcesu. Wybierz kartę, potem zatwierdź.",
                "Każda karta ma notkę: zielona pomaga, pomarańczowa to ryzyko, czerwona szkodzi.",
                "Potem zobaczysz konsekwencje, a trzech sędziów oceni sprawiedliwość, "
                "zgodność z prawem i skuteczność (0–100).",
                "Na końcu poznasz werdykt komisji.",
            ],
            key_bindings=[
                ("1 / 2 / 3", "wybór domeny lub decyzji"),
                ("Strzałki", "zmiana wyboru"),
                ("Enter", "zatwierdź / dalej"),
                ("1 / 2", "odpowiedź przed trybunałem"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="The Architect's Trial",
        description_lines=[
            "You design an AI system for a public institution. First choose a domain.",
            "Three decisions: data, model and the measure of success. Pick a card, then confirm.",
            "Each card has a note: green helps, orange is a risk, red harms.",
            "Then you see the consequences, and three judges score fairness, "
            "legal compliance and effectiveness (0–100).",
            "Last comes the committee's verdict.",
        ],
        key_bindings=[
            ("1 / 2 / 3", "choose a domain or a decision"),
            ("Arrows", "change the choice"),
            ("Enter", "confirm / next"),
            ("1 / 2", "answer the tribunal"),
            ("Esc", "pause"),
        ],
    )
