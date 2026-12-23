"""Reader content uses em dashes for dashes; real minus signs stay hyphens."""

from __future__ import annotations

import importlib
import re
from collections.abc import Iterator
from pathlib import Path

from cognitive_data_arcade.data.act_content import ACT_INTROS
from cognitive_data_arcade.data.lesson_catalogue import LESSONS

_LESSONS_DIR = Path(__file__).resolve().parents[1] / "src" / "cognitive_data_arcade" / "lessons"
# Real minus signs stay hyphens. Each key fits the 8-character context window below.
_MINUS = (
    "Q3 - Q1",
    "M1 - M2",
    "1 - beta",
    ") - RT(",
    "czywiste - y_przew",  # y_rzeczywiste - y_przewidywane
    "y_actual - y_pred",
)


def _content_strings() -> Iterator[tuple[int, str]]:
    """(lesson num, text) for every CONTENT string, both languages."""
    for path in sorted(_LESSONS_DIR.glob("lesson_[0-9][0-9].py")):
        num = int(path.stem.split("_")[1])
        module = importlib.import_module(f"cognitive_data_arcade.lessons.{path.stem}")
        for sections in getattr(module, "CONTENT", {}).values():
            for texts in sections.values():
                for text in texts:
                    yield num, text


def test_there_is_content() -> None:
    assert len(list(_content_strings())) > 500


def test_reader_content_uses_em_dashes() -> None:
    bad = []
    for num, text in _content_strings():
        for m in re.finditer(" - ", text):
            ctx = text[max(0, m.start() - 8) : m.end() + 8]
            if not any(k in ctx for k in _MINUS):
                bad.append((num, ctx))
    assert bad == []


def test_minus_signs_stay_hyphens() -> None:
    texts = " ".join(t for _, t in _content_strings())
    for expr in (
        "IQR (Q3 - Q1)",
        "(M1 - M2)",
        "(1 - beta)",
        "RT(niezgodny) - RT(zgodny)",
        "RT(incongruent) - RT(congruent)",
        "Reszta = y_rzeczywiste - y_przewidywane",
        "Residual = y_actual - y_predicted",
    ):
        assert expr in texts, expr


def test_menu_and_module_card_texts_have_no_spaced_hyphens() -> None:
    assert not [x.num for x in LESSONS if " - " in x.desc_pl or " - " in x.desc_en]
    assert not [
        i for i, a in enumerate(ACT_INTROS) if " - " in a["desc_pl"] or " - " in a["desc_en"]
    ]


def test_typo_naciśniecie_is_gone() -> None:
    assert all("naciśniecie" not in t for _, t in _content_strings())
