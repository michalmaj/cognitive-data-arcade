"""UI text uses real symbols and only glyphs the bundled Inter font has."""

from __future__ import annotations

import dataclasses
import importlib
import pkgutil
from collections.abc import Iterator

import pytest
from fontTools.ttLib import TTFont

import cognitive_data_arcade.games as games_pkg
from cognitive_data_arcade.data.lesson_catalogue import LESSONS, MODULES
from cognitive_data_arcade.engine.assets import assets_dir
from cognitive_data_arcade.engine.i18n import EN, PL, Strings

STANDINS = ("^v", "<--", "-->", " -> ", "->", "<->", " >>", ">> ")


def _strings_values(strings: Strings) -> Iterator[str]:
    for field in dataclasses.fields(strings):
        value = getattr(strings, field.name)
        if isinstance(value, str):
            yield value
        elif isinstance(value, tuple):
            yield from (v for v in value if isinstance(v, str))


@pytest.mark.parametrize("strings", [PL, EN], ids=["pl", "en"])
def test_strings_have_no_ascii_standins(strings: Strings) -> None:
    assert [v for v in _strings_values(strings) if any(t in v for t in STANDINS)] == []


def _game_info_texts() -> Iterator[str]:
    for mod in pkgutil.iter_modules(games_pkg.__path__):
        try:
            info_mod = importlib.import_module(f"{games_pkg.__name__}.{mod.name}.info")
        except ModuleNotFoundError:
            continue
        for strings in (PL, EN):
            info = info_mod.get_game_info(strings)
            yield info.title
            yield from info.description_lines
            for key, desc in info.key_bindings:
                yield key
                yield desc


def _walk_strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _walk_strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _walk_strings(v)


def _lesson_texts() -> Iterator[str]:
    """Reader slides (CONTENT) and reflection cards (REFLECTION) of every lesson."""
    for num in range(1, 40):
        try:
            mod = importlib.import_module(f"cognitive_data_arcade.lessons.lesson_{num:02d}")
        except ModuleNotFoundError:
            continue
        for name in ("CONTENT", "REFLECTION"):
            yield from _walk_strings(getattr(mod, name, {}))


def _ui_texts() -> Iterator[str]:
    for strings in (PL, EN):
        yield from _strings_values(strings)
    for lesson in LESSONS:
        yield from (lesson.name, lesson.desc_pl, lesson.desc_en)
    for module in MODULES:
        yield from (module.title("pl"), module.title("en"))
    yield from _game_info_texts()
    yield from _lesson_texts()


def test_all_ui_text_has_inter_glyphs() -> None:
    cmap = TTFont(assets_dir() / "fonts" / "Inter-Regular.ttf").getBestCmap()
    missing = {ch for t in _ui_texts() for ch in t if not ch.isspace() and ord(ch) not in cmap}
    assert missing == set()
