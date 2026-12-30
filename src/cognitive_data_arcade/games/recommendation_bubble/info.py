from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Recommendation Bubble",
            description_lines=[
                "Trzy akty, trzy role: użytkownik, kurator i algorytm.",
                "Akt 1: klikaj kategorie, które Cię interesują (co najmniej 5 razy). "
                "Tak powstaje Twój profil.",
                "Akt 2: masz 5 zamian, żeby zróżnicować kolejkę rekomendacji.",
                "Akt 3: jako algorytm klikaj treści dla jak największego zaangażowania. "
                "Różnorodność jest wtedy ukryta.",
                "Różnorodność D = 1 − udział największej kategorii: 0% to jedna kategoria, "
                "80% to równy podział.",
            ],
            key_bindings=[
                ("LPM", "kategoria / slot / treść"),
                ("Enter", "dalej / zakończ"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Recommendation Bubble",
        description_lines=[
            "Three acts, three roles: user, curator and algorithm.",
            "Act 1: click the categories you like (at least 5 times). This builds your profile.",
            "Act 2: you have 5 swaps to make the recommendation queue more diverse.",
            "Act 3: as the algorithm, click content for the most engagement. "
            "Diversity is hidden then.",
            "Diversity D = 1 − the share of the largest category: 0% is one category, "
            "80% is an even split.",
        ],
        key_bindings=[
            ("LMB", "category / slot / content"),
            ("Enter", "next / finish"),
            ("Esc", "pause"),
        ],
    )
