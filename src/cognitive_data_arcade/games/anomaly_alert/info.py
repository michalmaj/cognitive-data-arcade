from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Anomaly Alert",
            description_lines=[
                "Kliknij podejrzane punkty danych w 6 typach wykresów.",
                "Za trafienie +20 pkt, za fałszywy alarm −5 pkt; "
                "trafienia zobaczysz dopiero po zatwierdzeniu.",
                "Bonus +10 pkt za zatwierdzenie rundy w mniej niż 45 sekund.",
                "6 rund — od prostych skoków po subtelne anomalie w macierzy EEG.",
            ],
            key_bindings=[
                ("LPM na wykresie", "zaznacz / odznacz punkt"),
                ("PPM", "podpowiedź o scenariuszu"),
                ("Enter", "zatwierdź / dalej"),
            ],
        )
    return GameInfo(
        title="Anomaly Alert",
        description_lines=[
            "Click suspicious data points across 6 chart types.",
            "Hit: +20 pts, false alarm: −5 pts; you see your hits only after confirming.",
            "Time bonus: +10 pts for confirming a round in under 45 seconds.",
            "6 rounds — from obvious spikes to subtle EEG matrix anomalies.",
        ],
        key_bindings=[
            ("LMB on chart", "select / deselect point"),
            ("Right-click", "hint about the scenario"),
            ("Enter", "confirm / next"),
        ],
    )
