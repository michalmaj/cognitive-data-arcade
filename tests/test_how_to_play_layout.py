"""Layout of the redesigned how-to-play screen: fit, key cells, eyebrow and clicks."""

from __future__ import annotations

import importlib
import pkgutil

import pygame
import pytest

from cognitive_data_arcade import games as games_pkg
from cognitive_data_arcade.engine.i18n import EN, PL, Strings, get_strings
from cognitive_data_arcade.engine.pause import GameInfo
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.stroop.info import get_game_info as stroop_info
from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene


def _game_names() -> list[str]:
    names = []
    for mod in pkgutil.iter_modules(games_pkg.__path__):
        try:
            importlib.import_module(f"{games_pkg.__name__}.{mod.name}.info")
        except ModuleNotFoundError:
            continue
        names.append(mod.name)
    return sorted(names)


_GAMES = _game_names()


def _info(game: str, strings: Strings) -> GameInfo:
    module = importlib.import_module(f"{games_pkg.__name__}.{game}.info")
    return module.get_game_info(strings)


class _Dummy(Scene):
    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt_ms: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return False

    def next_scene(self) -> Scene | None:
        return None


def _click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


@pytest.fixture(autouse=True)
def _pygame() -> None:
    pygame.init()


def test_there_are_many_games() -> None:
    assert len(_GAMES) >= 25


@pytest.mark.parametrize("lang", ["pl", "en"])
@pytest.mark.parametrize("game", _GAMES)
def test_content_fits_above_the_footer(game: str, lang: str) -> None:
    s = get_strings(lang)
    scene = HowToPlayScene(_info(game, s), s, _Dummy(), esc_scene=_Dummy(), lesson=7)
    scene.draw(pygame.Surface((1024, 768)))
    r = scene._rects
    assert r["start"].right == 952 and r["start"].bottom == 720
    for key in ("eyebrow", "title", "about", "card"):
        assert r[key].left >= 72 and r[key].right <= 952, key
        assert r[key].bottom <= r["start"].top - 16, key
    assert not r["about"].colliderect(r["card"])
    assert not r["esc"].colliderect(r["start"])


@pytest.mark.parametrize("lang", ["pl", "en"])
@pytest.mark.parametrize("game", _GAMES)
def test_key_rows_stay_inside_the_card(game: str, lang: str) -> None:
    s = get_strings(lang)
    scene = HowToPlayScene(_info(game, s), s, _Dummy())
    scene.draw(pygame.Surface((1024, 768)))
    rows, card = scene._row_rects, scene._rects["card"]
    assert len(rows) == len(_info(game, s).key_bindings)
    assert all(card.contains(row) for row in rows)
    assert all(a.bottom <= b.top for a, b in zip(rows, rows[1:]))


def test_eyebrow_only_for_a_known_lesson() -> None:
    info = stroop_info(PL)
    assert (
        HowToPlayScene(info, PL, None, lesson=7)._eyebrow_text()
        == "Moduł 2 · Eksperymenty kognitywne · Lekcja 06"
    )
    assert (
        HowToPlayScene(stroop_info(EN), EN, None, lesson=7)._eyebrow_text()
        == "Module 2 · Cognitive experiments · Lesson 06"
    )
    for lesson in (None, 99):
        scene = HowToPlayScene(info, PL, None, lesson=lesson)
        scene.draw(pygame.Surface((1024, 768)))
        assert scene._eyebrow_text() is None and "eyebrow" not in scene._rects


def test_key_cells_use_keycaps_only_for_real_keys() -> None:
    info = GameInfo(
        "T",
        ["d"],
        [("ESC", "pauza"), ("Klik na węzeł", "wybierz"), ("1-4", "poziom"), ("Ctrl+D", "debug")],
    )
    assert HowToPlayScene(info, PL, None)._key_cells() == [
        ("keycap", "Esc"),
        ("text", "Klik na węzeł"),
        ("keycap", "1-4"),
        ("keycap", "Ctrl+D"),
    ]


def test_esc_hint_click_goes_back_and_other_clicks_start() -> None:
    back, menu = _Dummy(), _Dummy()
    scene = HowToPlayScene(stroop_info(PL), PL, back, esc_scene=menu)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click(scene._rects["esc"].center))
    assert scene.next_scene() is menu
    other = HowToPlayScene(stroop_info(PL), PL, back, esc_scene=menu)
    other.draw(pygame.Surface((1024, 768)))
    other.handle_event(_click((500, 300)))
    assert other.next_scene() is back


def test_pause_help_has_no_esc_hint_and_closes() -> None:
    scene = HowToPlayScene(stroop_info(PL), PL, None)
    scene.draw(pygame.Surface((1024, 768)))
    assert "esc" not in scene._rects
    scene.handle_event(_click((100, 700)))
    assert scene.is_done() and scene.next_scene() is None


@pytest.mark.parametrize("strings", [PL, EN])
def test_pause_help_button_says_back(strings: Strings) -> None:
    from cognitive_data_arcade.ui.widgets import button_size

    help_from_pause = HowToPlayScene(stroop_info(strings), strings, None)
    help_from_pause.draw(pygame.Surface((1024, 768)))
    assert help_from_pause._button_label() == (strings.howtoplay_back, "Esc")
    assert help_from_pause._rects["start"].size == button_size(strings.howtoplay_back, "Esc")
    before_game = HowToPlayScene(stroop_info(strings), strings, _Dummy())
    assert before_game._button_label() == (strings.howtoplay_start, strings.howtoplay_start_key)


def test_back_labels() -> None:
    assert (PL.howtoplay_back, EN.howtoplay_back) == ("Wstecz", "Back")
