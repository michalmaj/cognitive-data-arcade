"""What Bias Blind Spot shows for its data: Polish labels for feature keys and values.

The data keeps its keys (`zip_code`, `stable`, …); only the screens use these labels.
"""

from __future__ import annotations

FEATURE_LABELS: dict[str, str] = {
    "income": "Dochód",
    "employment": "Zatrudnienie",
    "credit_history": "Historia kredytowa",
    "zip_code": "Kod pocztowy",
    "debt_ratio": "Wskaźnik długu",
}
VALUE_LABELS: dict[str, str] = {
    "stable": "stałe",
    "contract": "umowa czasowa",
    "good": "dobra",
    "fair": "przeciętna",
}
CRITERION_LABELS: dict[str, str] = {
    "parity": "Parytet demograficzny",
    "opportunity": "Równe szanse",
    "calibration": "Kalibracja",
}


def shown(value: str) -> str:
    """The value's label, or the value itself when it has none (a district, a name)."""
    return VALUE_LABELS.get(value, value)


ANSWER_LABELS: dict[str, str] = {
    "income": "Wysokość dochodu",
    "zipcode": "Kod pocztowy / dzielnica",
    "credit": "Historia kredytowa",
}

TOTAL_ACTS = 3
ACT_NAMES = {1: "Aplikant", 2: "Inżynier", 3: "Regulator"}


def bar_title(act: int, suffix: str = "") -> str:
    """The act bar's title: "Akt 2 / 3 · Inżynier — runda 1 / 3"."""
    return f"Akt {act} / {TOTAL_ACTS} · {ACT_NAMES[act]}{suffix}"
