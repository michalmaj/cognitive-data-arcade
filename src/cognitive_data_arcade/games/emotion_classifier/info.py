# src/cognitive_data_arcade/games/emotion_classifier/info.py
from __future__ import annotations

from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.pause import GameInfo


def get_game_info(strings: Strings) -> GameInfo:
    if strings.language == "pl":
        return GameInfo(
            title="Emotion Classifier",
            description_lines=[
                "Oznacz słowa tak, jak widzi je słownik: pozytywne (LPM) i negatywne (PPM).",
                "Potem oceń całe zdanie — leksykon tylko sumuje wagi i myli się na pułapkach.",
                "8 rund: negacja, ironia, intensywność. Pobij leksykon! Bonus za odpowiedź do 15 s.",
            ],
            key_bindings=[
                ("LPM na słowie", "oznacz jako pozytywne"),
                ("PPM na słowie", "oznacz jako negatywne"),
                ("1 / 2 / 3", "ocena zdania"),
                ("Enter", "zatwierdź / dalej"),
                ("PPM poza słowem", "podpowiedź"),
            ],
        )
    return GameInfo(
        title="Emotion Classifier",
        description_lines=[
            "Tag words as the dictionary sees them: positive (LMB) and negative (RMB).",
            "Then rate the whole sentence — the lexicon only sums weights and fails on traps.",
            "8 rounds: negation, irony, intensity. Beat the lexicon! Bonus for answering in 15 s.",
        ],
        key_bindings=[
            ("LMB on word", "tag as positive"),
            ("RMB on word", "tag as negative"),
            ("1 / 2 / 3", "rate the sentence"),
            ("Enter", "confirm / next"),
            ("RMB off a word", "hint"),
        ],
    )
