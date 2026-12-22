from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Social Network Simulator",
            description_lines=[
                "Zbuduj sieć węzłów i krawędzi, uruchom epidemię SIR.",
                "Porównaj swoją sieć z auto-generowaną Random lub Scale-free.",
                "Odkryj, dlaczego huby przyspieszają rozprzestrzenianie się.",
            ],
            key_bindings=[
                ("Klik lewy panel", "dodaj węzeł lub krawędź"),
                ("Random/Scale-free", "generuj prawą sieć"),
                ("Od huba/Od peryferium", "uruchom spread"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="Social Network Simulator",
        description_lines=[
            "Build a node/edge network and launch an SIR epidemic.",
            "Compare your network with auto-generated Random or Scale-free.",
            "Discover why hubs accelerate spread.",
        ],
        key_bindings=[
            ("Click left panel", "add node or edge"),
            ("Random/Scale-free", "generate right network"),
            ("From hub/periphery", "start spread"),
            ("Esc", "pause"),
        ],
    )
