# src/cognitive_data_arcade/data/home_prompts.py
"""Per-module suggestions for between-session home activity. Index = module_idx (0-based)."""

from __future__ import annotations

from cognitive_data_arcade.data.lesson_catalogue import lesson_label

_TRAP = lesson_label(14)  # Correlation Trap, as numbered in the menu

HOME_PROMPTS: dict[int, dict[str, str]] = {
    0: {
        "pl": (
            "Zrób Daily Challenge 3x w tym tygodniu.\n"
            "Otwórz swój plik CSV z RT Lab w notatniku i znajdź najszybszą próbę.\n"
            "Pobij swój średni czas reakcji — zagraj jeszcze raz w innych warunkach."
        ),
        "en": (
            "Complete Daily Challenge 3x this week.\n"
            "Open your RT Lab CSV in a text editor and find your fastest trial.\n"
            "Beat your mean reaction time — play again under different conditions."
        ),
    },
    1: {
        "pl": (
            "Zrób Daily Challenge 3x w tym tygodniu.\n"
            "Spróbuj przejść N-Back na poziom wyższy niż ostatnio.\n"
            "Zagraj w Go/No-Go i porównaj wskaźnik fałszywie pozytywnych z poprzednią sesją."
        ),
        "en": (
            "Complete Daily Challenge 3x this week.\n"
            "Try to clear N-Back at one level higher than your last session.\n"
            "Play Go/No-Go and compare your false-alarm rate with your previous session."
        ),
    },
    2: {
        "pl": (
            "Zrób Daily Challenge 3x w tym tygodniu.\n"
            "W Distribution Playground: wypróbuj rozkład, którego jeszcze nie używałeś.\n"
            f"Zapisz jeden przykład z życia, który ilustruje pułapkę korelacji z lekcji {_TRAP}."
        ),
        "en": (
            "Complete Daily Challenge 3x this week.\n"
            "In Distribution Playground: try a distribution you haven't used before.\n"
            f"Write down one real-life example that illustrates the correlation trap from lesson {_TRAP}."
        ),
    },
    3: {
        "pl": (
            "Zrób Daily Challenge 3x w tym tygodniu.\n"
            "W Overfitting Monster: znajdź punkt, w którym model przestaje się przetrenowywać.\n"
            "W Feature Hunter: spróbuj użyć tylko 3 cech i porównaj wynik z pełnym zestawem."
        ),
        "en": (
            "Complete Daily Challenge 3x this week.\n"
            "In Overfitting Monster: find the exact point where the model stops overfitting.\n"
            "In Feature Hunter: try using only 3 features and compare the score with the full set."
        ),
    },
    4: {
        "pl": (
            "Zrób Daily Challenge 3x w tym tygodniu.\n"
            "W Semantic Space Explorer: znajdź 3 pary słów o zaskakującym podobieństwie.\n"
            "Zapisz jeden błąd klasyfikatora sentymentu, który wydaje ci się nieoczekiwany."
        ),
        "en": (
            "Complete Daily Challenge 3x this week.\n"
            "In Semantic Space Explorer: find 3 word pairs with a surprisingly high similarity.\n"
            "Write down one sentiment classifier error that surprised you."
        ),
    },
    5: {
        "pl": (
            "Zrób Daily Challenge 3x w tym tygodniu.\n"
            "W Recommendation Bubble: porównaj wynik różnorodności przy maksymalnym i minimalnym filtrze.\n"
            "Napisz jeden akapit odpowiedzi na pytanie refleksyjne z The Architect's Trial."
        ),
        "en": (
            "Complete Daily Challenge 3x this week.\n"
            "In Recommendation Bubble: compare diversity scores with max vs. min filter settings.\n"
            "Write one paragraph in response to the reflection question from The Architect's Trial."
        ),
    },
}
