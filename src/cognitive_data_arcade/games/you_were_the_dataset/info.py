from __future__ import annotations

from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings) -> GameInfo:
    if strings is not None and strings.language == "pl":
        return GameInfo(
            title="You Were the Dataset",
            description_lines=[
                "Przez cały kurs Twoje gry zapisywały dane. Teraz zobaczysz, co z nich wynika.",
                "Twoje dane: potrzebne są sesje z pięciu gier — Reaction Time Lab, Stroop, "
                "Flanker, Go/No-Go i N-back.",
                "Brakującą grę uruchomisz przyciskiem „Zagraj teraz”.",
                "Profil: pięć kart, po jednej mierze na kartę, policzonych z Twoich plików CSV.",
                "Na końcu: skąd ta wiedza i cały profil w jednej tabeli.",
            ],
            key_bindings=[
                ("Enter / Spacja", "dalej"),
                ("Enter", "zakończ sesję"),
                ("Ctrl+D", "tryb developerski (profil syntetyczny)"),
                ("Esc", "pauza"),
            ],
        )
    return GameInfo(
        title="You Were the Dataset",
        description_lines=[
            "All course long your games saved data. Now you will see what it shows.",
            "Your data: sessions from five games are needed — Reaction Time Lab, Stroop, "
            "Flanker, Go/No-Go and N-back.",
            "Start a missing game with its button.",
            "Profile: five cards, one measure per card, computed from your CSV files.",
            "At the end: where the knowledge comes from and the whole profile in one table.",
        ],
        key_bindings=[
            ("Enter / Space", "next"),
            ("Enter", "finish the session"),
            ("Ctrl+D", "developer mode (synthetic profile)"),
            ("Esc", "pause"),
        ],
    )
