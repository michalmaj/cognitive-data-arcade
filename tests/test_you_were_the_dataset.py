"""Tests for L31 You Were the Dataset."""

from __future__ import annotations

from pathlib import Path


def test_game_state_defaults():
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState

    s = GameState()
    assert s.profile is None
    assert s.current_card == 0


def test_prerequisites_all_present(tmp_path):
    from cognitive_data_arcade.games.you_were_the_dataset.profile_loader import (
        REQUIRED_GAMES,
        check_prerequisites,
    )

    for name in REQUIRED_GAMES:
        d = tmp_path / name
        d.mkdir()
        (d / "session.csv").write_text("col\nval\n")
    result = check_prerequisites(tmp_path)
    assert all(result.values())


def test_prerequisites_some_missing(tmp_path):
    from cognitive_data_arcade.games.you_were_the_dataset.profile_loader import (
        check_prerequisites,
    )

    (tmp_path / "stroop").mkdir()
    (tmp_path / "stroop" / "s.csv").write_text("col\nval\n")
    result = check_prerequisites(tmp_path)
    assert result["stroop"] is True
    assert result["flanker"] is False


def test_rt_percentile_fast():
    from cognitive_data_arcade.games.you_were_the_dataset.profile_loader import _rt_percentile

    assert _rt_percentile(155) >= 90


def test_rt_percentile_slow():
    from cognitive_data_arcade.games.you_were_the_dataset.profile_loader import _rt_percentile

    assert _rt_percentile(560) <= 10


def test_synthetic_profile_is_synthetic():
    from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import SYNTHETIC_PROFILE

    assert SYNTHETIC_PROFILE.is_synthetic is True
    assert SYNTHETIC_PROFILE.rt_median_ms > 0
    assert 0 <= SYNTHETIC_PROFILE.gono_false_alarm_rate <= 1.0
    assert SYNTHETIC_PROFILE.nback_max_level >= 1


def test_phase_prerequisite_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
    from cognitive_data_arcade.games.you_were_the_dataset.phase_prerequisite import (
        PhasePrerequisiteScene,
    )

    state = GameState()
    # Pass empty tmp-like path so all games show as missing (no crash expected)
    scene = PhasePrerequisiteScene(state, game_factories={}, _data_dir=Path("/nonexistent"))
    scene.update(0)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_phase_reveal_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
    from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import PhaseRevealScene
    from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import SYNTHETIC_PROFILE

    state = GameState()
    state.profile = SYNTHETIC_PROFILE  # pre-load so no CSV read during test
    scene = PhaseRevealScene(state)
    scene.update(0)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_phase_profile_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
    from cognitive_data_arcade.games.you_were_the_dataset.phase_profile import PhaseProfileScene
    from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import SYNTHETIC_PROFILE

    state = GameState()
    state.profile = SYNTHETIC_PROFILE
    state.current_card = 0
    scene = PhaseProfileScene(state)
    scene.update(0)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_phase_connection_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
    from cognitive_data_arcade.games.you_were_the_dataset.phase_connection import (
        PhaseConnectionScene,
    )
    from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import SYNTHETIC_PROFILE

    state = GameState()
    state.profile = SYNTHETIC_PROFILE
    scene = PhaseConnectionScene(state)
    scene.update(0)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_phase_result_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
    from cognitive_data_arcade.games.you_were_the_dataset.phase_result import PhaseResultScene
    from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import SYNTHETIC_PROFILE

    state = GameState()
    state.profile = SYNTHETIC_PROFILE
    scene = PhaseResultScene(state)
    scene.update(0)
    scene.draw(surface)
    pygame.quit()


def test_menu_has_lesson_31():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [n for n, _ in _LESSONS]
    assert 31 in nums


def test_lesson_31_structure():
    from cognitive_data_arcade.lessons.lesson_31 import CONTENT

    for lang in ("pl", "en"):
        assert len(CONTENT[lang]["theory"]) >= 4
        assert len(CONTENT[lang]["notes"]) >= 2
        assert len(CONTENT[lang]["tasks"]) == 3


def test_game_renders_3_frames():
    from unittest.mock import patch

    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.you_were_the_dataset.game import YouWereTheDatasetScene

    # Patch check_prerequisites so the game starts at PhasePrerequisiteScene
    # (no real CSV read during test — avoids dependency on data/generated/ files)
    _all_missing = {
        "reaction_time": False,
        "stroop": False,
        "flanker": False,
        "gono": False,
        "nback": False,
    }
    with patch(
        "cognitive_data_arcade.games.you_were_the_dataset.game.check_prerequisites",
        return_value=_all_missing,
    ):
        scene = YouWereTheDatasetScene(pm=None, strings=None)
    for _ in range(3):
        scene.update(16)
        scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


# ---------------------------------------------------------------------------
# Batch 7 — shared look, replay in place
# ---------------------------------------------------------------------------

import pygame  # noqa: E402
import pytest  # noqa: E402

from cognitive_data_arcade.engine.i18n import PL  # noqa: E402
from cognitive_data_arcade.profile.manager import ProfileManager  # noqa: E402

_GAMES = ("reaction_time", "stroop", "flanker", "gono", "nback")


@pytest.fixture
def pm(tmp_path):
    pygame.init()
    return ProfileManager(tmp_path / "profile.json")


def _key(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")


def _click(pos: tuple[int, int], button: int = 1) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos)


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    return canvas


def _texts(scene) -> list[str]:
    return [b.text for b in _traced(scene).blits]


def _state():
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
    from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import SYNTHETIC_PROFILE

    pygame.init()
    state = GameState()
    state.profile = SYNTHETIC_PROFILE
    return state


def _fill(data_dir: Path, games=_GAMES) -> None:
    for name in games:
        (data_dir / name).mkdir(parents=True, exist_ok=True)
        (data_dir / name / "s.csv").write_text("a\n1\n")


def _prereq(data_dir: Path):
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
    from cognitive_data_arcade.games.you_were_the_dataset.phase_prerequisite import (
        PhasePrerequisiteScene,
    )

    pygame.init()
    return PhasePrerequisiteScene(GameState(), {}, _data_dir=data_dir)


def _reveal(t: float = 20_000):
    from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import PhaseRevealScene

    scene = PhaseRevealScene(_state())
    scene.update(t)
    return scene


def _profile(card: int = 0):
    from cognitive_data_arcade.games.you_were_the_dataset.phase_profile import PhaseProfileScene

    state = _state()
    state.current_card = card
    return PhaseProfileScene(state)


def _connection(t: float = 20_000):
    from cognitive_data_arcade.games.you_were_the_dataset.phase_connection import (
        PhaseConnectionScene,
    )

    scene = PhaseConnectionScene(_state())
    scene.update(t)
    return scene


def _result():
    from cognitive_data_arcade.games.you_were_the_dataset.phase_result import PhaseResultScene

    return PhaseResultScene(_state())


def test_prerequisites_are_polish_and_marked(tmp_path):
    _fill(tmp_path, _GAMES[:2])
    texts = _texts(_prereq(tmp_path))
    assert texts.count("Zagraj teraz") == 3
    assert texts.count("dane są") == 2
    assert not any("data present" in t for t in texts)


def test_dalej_appears_only_when_all_present(tmp_path):
    from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import PhaseRevealScene

    _fill(tmp_path, _GAMES[:4])
    missing = _prereq(tmp_path)
    assert "Dalej" not in _texts(missing)
    missing.handle_event(_key(pygame.K_RETURN))
    assert not missing.is_done()

    _fill(tmp_path)
    ready = _prereq(tmp_path)
    assert "Dalej" in _texts(ready)
    ready.handle_event(_key(pygame.K_RETURN))
    assert isinstance(ready.next_scene(), PhaseRevealScene)


def test_ctrl_d_still_opens_developer_mode(tmp_path, monkeypatch):
    from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import PhaseRevealScene

    scene = _prereq(tmp_path)
    monkeypatch.setattr(pygame.key, "get_mods", lambda: pygame.KMOD_LCTRL)
    scene.handle_event(_key(pygame.K_d))
    assert isinstance(scene.next_scene(), PhaseRevealScene)
    assert scene._state.profile is not None and scene._state.profile.is_synthetic


@pytest.mark.parametrize("key", [pygame.K_RETURN, pygame.K_SPACE])
def test_profile_enter_and_space_advance_cards(key):
    scene = _profile()
    scene.handle_event(_key(key))
    assert scene._state.current_card == 1
    assert "2 / 5" in _texts(scene)


@pytest.mark.parametrize("key", [pygame.K_RETURN, pygame.K_SPACE])
def test_reveal_and_connection_take_enter_like_space(key):
    reveal = _reveal()
    reveal.handle_event(_key(key))
    assert reveal.is_done()
    connection = _connection()
    connection.handle_event(_key(key))
    assert connection.is_done()


def test_only_the_reaction_time_card_has_a_reference_bar():
    for card in range(5):
        has_range = any("560 ms" in t for t in _texts(_profile(card)))
        assert has_range == (card == 0), card


def test_connection_text_has_no_gendered_copy():
    for scene in (_reveal(), _connection(), _result()):
        for text in _texts(scene):
            for word in ("Byłeś", "tworzyłeś", "Szybki i skupiony"):
                assert word not in text, text
    assert "to Ty tworzysz dane." in _texts(_reveal())
    assert any("Grasz dwie role naraz" in t for t in _texts(_connection()))


def test_values_use_the_minus_sign():
    from cognitive_data_arcade.games.you_were_the_dataset.phase_profile import signed_ms

    assert signed_ms(85.2) == "+85 ms"
    assert signed_ms(-12.0) == "−12 ms"
    assert signed_ms(-0.2) == "0 ms"


def _game(pm, data_dir: Path | None = None):
    from cognitive_data_arcade.games.you_were_the_dataset.game import YouWereTheDatasetScene

    if data_dir is not None:
        pm.paths.generated_data_dir = data_dir  # type: ignore[misc]
    return YouWereTheDatasetScene(pm, PL)


def _to_result(game) -> None:
    from cognitive_data_arcade.games.you_were_the_dataset.phase_prerequisite import (
        PhasePrerequisiteScene,
    )
    from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import SYNTHETIC_PROFILE

    if isinstance(game._current, PhasePrerequisiteScene):
        game._current._state.profile = SYNTHETIC_PROFILE
        game._current._advance_to_reveal()
        game.update(0)
    game._current.update(20_000)
    game._current._advance()  # reveal
    game.update(0)
    for _ in range(5):
        game._current._advance()  # profile cards
    game.update(0)
    game._current.update(20_000)
    game._current._advance()  # connection
    game.update(0)


def test_replay_starts_a_new_session_in_the_same_scene(pm):
    from cognitive_data_arcade.games.you_were_the_dataset.game import YouWereTheDatasetScene
    from cognitive_data_arcade.games.you_were_the_dataset.phase_result import PhaseResultScene

    game = _game(pm)
    _to_result(game)
    assert isinstance(game._current, PhaseResultScene)
    game._current._replay()
    game.update(0)
    assert not isinstance(game._current, (PhaseResultScene, YouWereTheDatasetScene))
    assert game._current._state.current_card == 0


def test_second_session_awards_ap_like_the_first(pm):
    game = _game(pm)
    _to_result(game)
    game._current._replay()
    game.update(0)
    _to_result(game)
    before = pm.load().arcade_points
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert game.is_done()
    assert pm.load().arcade_points - before == 75  # a synthetic profile


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = _game(pm)
    _to_result(game)
    session = game._current
    if how == "click":
        session.handle_event(_click(session._button_rects()[1].center))
    else:
        session.handle_event(_key(pygame.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_space_does_not_finish_the_session(pm):
    game = _game(pm)
    _to_result(game)
    game._current.handle_event(_key(pygame.K_SPACE))
    assert not game._current.is_done()


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.you_were_the_dataset.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = _game(pm)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    _to_result(game)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def _all_screens(data_dir: Path):
    _fill(data_dir, _GAMES[:3])
    return [
        _prereq(data_dir),
        _reveal(),
        *(_profile(c) for c in range(5)),
        _connection(),
        _result(),
    ]


def test_screen_text_stays_inside(tmp_path):
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    zones = [
        pygame.Rect(0, 0, 1024, BAR_H),
        CARD,
        COLUMN,
        CARD.union(COLUMN),
        pygame.Rect(0, 728, 1024, 40),
    ]
    for scene in _all_screens(tmp_path):
        for blit in _traced(scene).blits:
            assert any(z.contains(blit.rect) for z in zones), (blit.text, blit.rect)


def test_longest_texts_stay_inside(tmp_path):
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import ProfileData
    from cognitive_data_arcade.ui.round_bar import CARD, COLUMN

    slow = ProfileData(
        rt_median_ms=612.0,
        stroop_effect_ms=-14.0,
        flanker_effect_ms=134.0,
        gono_false_alarm_rate=0.41,
        nback_max_level=3,
        rt_percentile=3,
    )
    full = CARD.union(COLUMN)
    for card in range(5):
        scene = _profile(card)
        scene._state.profile = slow
        result = _result()
        result._state.profile = slow
        # The connection is one full-width card; the profile and the result split into
        # the card and the column, so there no text may straddle the card's edge.
        for screen, split in ((scene, True), (result, True), (_connection(), False)):
            for blit in _traced(screen).blits:
                rect = pygame.Rect(blit.rect)
                if rect.y >= CARD.y:
                    assert full.contains(rect), (blit.text, rect)
                    if split:
                        assert not (rect.x < CARD.right < rect.right), (blit.text, rect)


def test_info_names_enter():
    from cognitive_data_arcade.games.you_were_the_dataset.info import get_game_info

    assert "Enter" in [k for k, _ in get_game_info(PL).key_bindings]


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_how_to_play_items_are_whole_sentences(lang):
    from cognitive_data_arcade.engine.i18n import EN
    from cognitive_data_arcade.games.you_were_the_dataset.info import get_game_info

    for line in get_game_info(PL if lang == "pl" else EN).description_lines:
        assert line.rstrip()[-1] in ".?!:", line


def test_profile_list_click_does_not_skip_a_card():
    from cognitive_data_arcade.ui.round_bar import CARD, COLUMN

    scene = _profile()
    scene.handle_event(_click((COLUMN.x + 40, COLUMN.y + 140)))
    assert scene._state.current_card == 0
    scene.handle_event(_click(CARD.center))
    assert scene._state.current_card == 1
    scene.handle_event(_click(scene._button_rect().center))
    assert scene._state.current_card == 2
