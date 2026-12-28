from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Correlation Trap",
            description_lines=[
                "Odkryj różnicę między korelacją a przyczynowością.",
                "Faza A: zobacz, jak wygląda r na wykresie punktowym.",
                "Faza B: wykryj, które korelacje są pułapkami.",
                "Faza C: zestawiaj dowolne pary zmiennych.",
            ],
            key_bindings=[
                ("←→", "zmień fazę"),
                ("Q", "zakończ"),
                ("PPM", "wyjaśnienie parametru lub wykresu"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Correlation Trap",
        description_lines=[
            "Discover the difference between correlation and causation.",
            "Phase A: explore what r looks like on a scatter plot.",
            "Phase B: detect which correlations are traps.",
            "Phase C: pair any two variables in the sandbox.",
        ],
        key_bindings=[
            ("←→", "change phase"),
            ("Q", "finish"),
            ("Right-click", "explain a parameter or chart"),
            ("Esc", "pause"),
        ],
    )
