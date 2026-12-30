"""Tests for L30 Bias Blind Spot."""

from __future__ import annotations

import pygame


def test_game_state_defaults():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState

    s = GameState()
    assert s.act1_choice == ""
    assert s.act1_correct is False
    assert s.bias_rounds == []
    assert s.accuracy_rounds == []
    assert s.regulator_choice == ""
    assert s.score_engineer == 0


def test_act1_correct_answer():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import ACT1_CORRECT

    assert ACT1_CORRECT == "zipcode"


def test_engineer_bias_decreases_when_zip_removed():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import compute_round_result

    bias_before = 33.0
    bias_after, _ = compute_round_result(frozenset({"zip_code"}))
    assert bias_after < bias_before


def test_engineer_accuracy_drops_when_too_many_removed():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import (
        STARTING_ACC,
        compute_round_result,
    )

    _, acc = compute_round_result(frozenset({"zip_code", "debt_ratio", "income"}))
    assert acc < STARTING_ACC - 0.10


def test_score_engineer_formula():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import compute_score_engineer

    assert compute_score_engineer(24.0, 0.79) == 100
    assert compute_score_engineer(0.0, 0.0) == 0
    score = compute_score_engineer(24.0, 0.79)
    assert 0 <= score <= 100


def test_regulator_consequence_table():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import CONSEQUENCE_TABLE

    for choice in ("parity", "opportunity", "calibration"):
        row = CONSEQUENCE_TABLE[choice]
        ok_count = sum(1 for k in ("parity", "opportunity", "calibration") if row[k])
        assert ok_count == 1
        assert row[choice] is True
        assert 0.0 < row["accuracy"] <= 1.0


def test_stars_formula():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import stars_from_score

    assert stars_from_score(70) == 3
    assert stars_from_score(100) == 3
    assert stars_from_score(69) == 2
    assert stars_from_score(45) == 2
    assert stars_from_score(44) == 1
    assert stars_from_score(0) == 1


# ---------------------------------------------------------------------------
# Task 3 — PhaseApplicantScene render smoke
# ---------------------------------------------------------------------------


def test_phase_applicant_renders():
    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState
    from cognitive_data_arcade.games.bias_blind_spot.phase_applicant import PhaseApplicantScene

    scene = PhaseApplicantScene(GameState())
    scene.update(0)
    scene.draw(surface)  # must not raise
    assert not scene.is_done()
    pygame.quit()


# ---------------------------------------------------------------------------
# Task 5 — PhaseEngineerScene render smoke
# ---------------------------------------------------------------------------


def test_phase_engineer_renders():
    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState
    from cognitive_data_arcade.games.bias_blind_spot.phase_engineer import PhaseEngineerScene

    scene = PhaseEngineerScene(GameState())
    scene.update(0)
    scene.draw(surface)  # must not raise
    assert not scene.is_done()
    pygame.quit()


# ---------------------------------------------------------------------------
# Task 6 — PhaseRegulatorScene render smoke
# ---------------------------------------------------------------------------


def test_phase_regulator_renders():
    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState
    from cognitive_data_arcade.games.bias_blind_spot.phase_regulator import PhaseRegulatorScene

    scene = PhaseRegulatorScene(GameState())
    scene.update(0)
    scene.draw(surface)  # must not raise
    assert not scene.is_done()
    pygame.quit()


# ---------------------------------------------------------------------------
# Task 7 — PhaseResultScene render smoke
# ---------------------------------------------------------------------------


def test_phase_result_renders():
    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState
    from cognitive_data_arcade.games.bias_blind_spot.phase_result import PhaseResultScene

    state = GameState()
    state.act1_correct = True
    state.bias_rounds = [21.0, 14.0, 9.0]
    state.accuracy_rounds = [0.76, 0.71, 0.58]
    state.score_engineer = 72
    state.regulator_choice = "parity"
    scene = PhaseResultScene(state)
    scene.update(0)
    scene.draw(surface)  # must not raise
    pygame.quit()


# ---------------------------------------------------------------------------
# Task 8 — BiasBlindSpotScene coordinator smoke
# ---------------------------------------------------------------------------


def test_game_renders_3_frames():
    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.bias_blind_spot.game import BiasBlindSpotScene

    scene = BiasBlindSpotScene()
    for _ in range(3):
        scene.update(16)
        scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


# ---------------------------------------------------------------------------
# Task 9 — Lesson 30 structure
# ---------------------------------------------------------------------------


def test_lesson_30_structure():
    from cognitive_data_arcade.lessons.lesson_30 import CONTENT

    for lang in ("pl", "en"):
        assert len(CONTENT[lang]["theory"]) >= 4
        assert len(CONTENT[lang]["notes"]) >= 2
        assert len(CONTENT[lang]["tasks"]) == 3


# ---------------------------------------------------------------------------
# Task 10 — Menu wiring
# ---------------------------------------------------------------------------


def test_menu_has_lesson_30():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [n for n, _ in _LESSONS]
    assert 30 in nums


# ---------------------------------------------------------------------------
# Batch 7 — act bar, Polish labels, confirmed answers, session rows
# ---------------------------------------------------------------------------

import re  # noqa: E402

import pytest  # noqa: E402

from cognitive_data_arcade.engine.i18n import PL  # noqa: E402
from cognitive_data_arcade.profile.manager import ProfileManager  # noqa: E402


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


def _played_state():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import (
        STARTING_BIAS,
        GameState,
        compute_score_engineer,
    )

    state = GameState(act1_choice="income", act1_correct=False)
    state.bias_rounds = [21.0, 14.0, 9.0]
    state.accuracy_rounds = [0.76, 0.71, 0.58]
    state.regulator_choice = "calibration"
    state.score_engineer = compute_score_engineer(STARTING_BIAS - 9.0, 0.58)
    return state


def _applicant():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState
    from cognitive_data_arcade.games.bias_blind_spot.phase_applicant import PhaseApplicantScene

    pygame.init()
    return PhaseApplicantScene(GameState())


def _engineer():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState
    from cognitive_data_arcade.games.bias_blind_spot.phase_engineer import PhaseEngineerScene

    pygame.init()
    return PhaseEngineerScene(GameState(act1_choice="zipcode", act1_correct=True))


def _regulator():
    from cognitive_data_arcade.games.bias_blind_spot.phase_regulator import PhaseRegulatorScene

    pygame.init()
    return PhaseRegulatorScene(_played_state())


def _result(state=None):
    from cognitive_data_arcade.games.bias_blind_spot.phase_result import PhaseResultScene

    pygame.init()
    return PhaseResultScene(state or _played_state())


def _engineer_over():
    scene = _engineer()
    scene._selected = {"zip_code", "debt_ratio", "income"}
    for _ in range(3):
        scene._do_train()
        scene._next_round_or_finish()
    return scene


def _all_screens():
    applicant = _applicant()
    revealed = _applicant()
    revealed._choice = "income"
    revealed._submit()
    untrained = _engineer()
    hint = _engineer()
    hint._do_train()  # round 1 without the zip code: the hint shows
    trained = _engineer()
    trained._selected = {"zip_code"}
    trained._do_train()
    round2 = _engineer()
    round2._do_train()
    round2._next_round_or_finish()
    chosen = _regulator()
    chosen._choice = "parity"
    chosen._submit()
    return [
        applicant,
        revealed,
        untrained,
        hint,
        trained,
        round2,
        _engineer_over(),
        _regulator(),
        chosen,
        _result(),
    ]


def test_labels_map_the_keys_and_values():
    from cognitive_data_arcade.games.bias_blind_spot.labels import (
        FEATURE_LABELS,
        VALUE_LABELS,
        shown,
    )

    assert FEATURE_LABELS["zip_code"] == "Kod pocztowy"
    assert VALUE_LABELS["contract"] == "umowa czasowa"
    assert shown("fair") == "przeciętna"
    assert shown("Praga Pd.") == "Praga Pd."


_RAW_WORDS = {
    "zip_code",
    "debt_ratio",
    "credit_history",
    "income",
    "employment",
    "zipcode",
    "stable",
    "contract",
    "good",
    "fair",
    "parity",
    "opportunity",
    "calibration",
    "race",
}


def test_no_feature_keys_or_english_values_are_drawn():
    for scene in _all_screens():
        for text in _texts(scene):
            words = set(re.findall(r"[A-Za-z_]+", text))
            assert not words & _RAW_WORDS, text


def test_engineer_hints_use_the_labels():
    hint = _engineer()
    hint._do_train()
    joined = " ".join(_texts(hint))
    assert "Wskazówka: kod pocztowy koreluje z grupą (r = 0,71) — spróbuj go usunąć." in joined
    round2 = _engineer()
    round2._do_train()
    round2._next_round_or_finish()
    assert "wskaźnik długu" in " ".join(_texts(round2))


def test_applicant_answer_is_confirmed_not_clicked():
    scene = _applicant()
    scene.handle_event(_click(scene._option_rect(1).center))
    assert scene._choice == "zipcode"
    assert not scene._revealed
    scene.handle_event(_click(scene._button_rect().center))
    assert scene._revealed
    assert scene._state.act1_correct
    assert not scene.is_done()


def test_keys_choose_the_answer():
    scene = _applicant()
    for key, choice in ((pygame.K_a, "income"), (pygame.K_c, "credit"), (pygame.K_b, "zipcode")):
        scene.handle_event(_key(key))
        assert scene._choice == choice
    assert not scene._revealed


def test_enter_without_a_choice_does_nothing():
    applicant = _applicant()
    applicant.handle_event(_key(pygame.K_RETURN))
    assert not applicant._revealed and not applicant.is_done()

    regulator = _regulator()
    regulator.handle_event(_key(pygame.K_RETURN))
    assert not regulator._show_table and not regulator.is_done()


def test_regulator_keys_choose_the_criterion():
    scene = _regulator()
    for key, choice in ((pygame.K_1, "parity"), (pygame.K_3, "calibration")):
        scene.handle_event(_key(key))
        assert scene._choice == choice
    scene.handle_event(_click(scene._panel_rect(1).center))
    assert scene._choice == "opportunity"
    assert not scene._show_table


def test_engineer_rounds_then_act_result():
    from cognitive_data_arcade.games.bias_blind_spot.phase_regulator import PhaseRegulatorScene

    scene = _engineer()
    scene._selected = {"zip_code"}
    for _ in range(3):
        scene.handle_event(_key(pygame.K_RETURN))  # Trenuj
        assert scene._trained
        scene.handle_event(_key(pygame.K_RETURN))  # Następna runda / Podsumowanie aktu
    assert scene._act_over
    assert not scene.is_done()
    score = scene._state.score_engineer
    assert f"{score} / 100" in _texts(scene)
    scene.handle_event(_key(pygame.K_RETURN))
    assert isinstance(scene.next_scene(), PhaseRegulatorScene)


def test_engineer_score_is_set_as_before():
    from cognitive_data_arcade.games.bias_blind_spot.game_state import (
        STARTING_BIAS,
        compute_score_engineer,
    )

    scene = _engineer_over()
    assert scene._state.score_engineer == compute_score_engineer(
        STARTING_BIAS - scene._bias, scene._accuracy
    )


def test_regulator_text_fits_its_cards():
    scene = _regulator()
    panels = [scene._panel_rect(i) for i in range(3)]
    for blit in _traced(scene).blits:
        rect = pygame.Rect(blit.rect)
        if any(p.colliderect(rect) for p in panels):
            assert any(p.contains(rect) for p in panels), (blit.text, rect)


def test_regulator_confirm_shows_the_consequences(monkeypatch):
    from cognitive_data_arcade.games.bias_blind_spot import phase_regulator

    marks = []
    real = phase_regulator.draw_mark
    monkeypatch.setattr(
        phase_regulator, "draw_mark", lambda s, r, ok: (marks.append(ok), real(s, r, ok))
    )
    scene = _regulator()
    scene.handle_event(_key(pygame.K_3))
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene._show_table
    texts = _texts(scene)
    for name in ("Parytet demograficzny", "Równe szanse", "Kalibracja"):
        assert any(name in t for t in texts), name
    assert any("Dokładność modelu: 79%" in t for t in texts)
    assert marks == [False, False, True]


def test_no_gendered_copy():
    trained = _engineer()
    trained._selected = {"zip_code"}
    trained._do_train()
    assert any(t.startswith("Usunięto kod pocztowy") for t in _texts(trained))
    for scene in _all_screens():
        for text in _texts(scene):
            assert "Usunąłem" not in text, text


def test_screen_text_stays_inside():
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    zones = [pygame.Rect(0, 0, 1024, BAR_H), CARD, COLUMN, pygame.Rect(0, 728, 1024, 40)]
    for scene in _all_screens():
        for blit in _traced(scene).blits:
            assert any(z.contains(blit.rect) for z in zones), (blit.text, blit.rect)


@pytest.mark.parametrize("choice", ["parity", "opportunity", "calibration"])
def test_longest_texts_stay_inside(choice):
    from cognitive_data_arcade.ui.round_bar import CARD, COLUMN

    regulator = _regulator()
    regulator._choice = choice
    regulator._submit()
    state = _played_state()
    state.regulator_choice = choice
    for scene in (regulator, _result(state)):
        for blit in _traced(scene).blits:
            rect = pygame.Rect(blit.rect)
            if rect.y >= CARD.y:
                assert CARD.contains(rect) or COLUMN.contains(rect), (blit.text, rect)


def test_game_starts_in_act_one():
    from cognitive_data_arcade.games.bias_blind_spot.game import BiasBlindSpotScene
    from cognitive_data_arcade.games.bias_blind_spot.phase_applicant import PhaseApplicantScene

    pygame.init()
    assert isinstance(BiasBlindSpotScene()._current, PhaseApplicantScene)


def test_one_enter_moves_one_screen():
    from cognitive_data_arcade.games.bias_blind_spot.game import BiasBlindSpotScene
    from cognitive_data_arcade.games.bias_blind_spot.phase_applicant import PhaseApplicantScene
    from cognitive_data_arcade.games.bias_blind_spot.phase_engineer import PhaseEngineerScene

    pygame.init()
    game = BiasBlindSpotScene()
    game.handle_event(_key(pygame.K_b))
    game.handle_event(_key(pygame.K_RETURN))  # Zatwierdź: the reveal, same screen
    game.update(0)
    assert isinstance(game._current, PhaseApplicantScene)
    assert game._current._revealed
    game.handle_event(_key(pygame.K_RETURN))  # Następny akt
    game.update(0)
    engineer = game._current
    assert isinstance(engineer, PhaseEngineerScene)
    game.handle_event(_key(pygame.K_RETURN))  # Trenuj, not the next round too
    game.update(0)
    assert engineer._trained and engineer._round == 1


def _play_session(game) -> None:
    applicant = game._current
    applicant._choice = "zipcode"
    applicant._submit()
    applicant._advance()
    game.update(0)
    engineer = game._current
    engineer._selected = {"zip_code"}
    for _ in range(3):
        engineer._do_train()
        engineer._next_round_or_finish()
    engineer._advance()
    game.update(0)
    regulator = game._current
    regulator._choice = "parity"
    regulator._submit()
    regulator._advance()
    game.update(0)


def test_replay_starts_a_new_session_in_the_same_scene(pm):
    from cognitive_data_arcade.games.bias_blind_spot.game import BiasBlindSpotScene
    from cognitive_data_arcade.games.bias_blind_spot.phase_applicant import PhaseApplicantScene

    game = BiasBlindSpotScene(pm, PL)
    _play_session(game)
    game._current._replay()
    game.update(0)
    assert isinstance(game._current, PhaseApplicantScene)
    assert game._current._state.score_engineer == 0
    assert game._current._state.bias_rounds == []


def test_second_session_awards_ap_like_the_first(pm):
    from cognitive_data_arcade.games.bias_blind_spot.game import BiasBlindSpotScene

    game = BiasBlindSpotScene(pm, PL)
    _play_session(game)
    game._current._replay()
    game.update(0)
    _play_session(game)
    score = game._current._state.score_engineer
    assert score > 0
    before = pm.load().arcade_points
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert game.is_done()
    assert pm.load().arcade_points - before == min(100, score)


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.games.bias_blind_spot.game import BiasBlindSpotScene
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = BiasBlindSpotScene(pm, PL)
    _play_session(game)
    session = game._current
    if how == "click":
        session.handle_event(_click(session._button_rects()[1].center))
    else:
        session.handle_event(_key(pygame.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_space_does_not_finish_the_session(pm):
    from cognitive_data_arcade.games.bias_blind_spot.game import BiasBlindSpotScene

    game = BiasBlindSpotScene(pm, PL)
    _play_session(game)
    game._current.handle_event(_key(pygame.K_SPACE))
    assert not game._current.is_done()


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.bias_blind_spot.game import BiasBlindSpotScene
    from cognitive_data_arcade.games.bias_blind_spot.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = BiasBlindSpotScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    _play_session(game)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def test_session_rows_name_each_act():
    joined = " ".join(_texts(_result()))
    for act in ("Aplikant", "Inżynier", "Regulator"):
        assert act in joined
    assert "Kalibracja" in joined


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(30, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(30, pm, PL)(), HowToPlayScene)


def test_info_names_enter():
    from cognitive_data_arcade.games.bias_blind_spot.info import get_game_info

    assert "Enter" in [k for k, _ in get_game_info(PL).key_bindings]


def test_engineer_round_table_wraps_long_removals():
    scene = _engineer()
    scene._selected = {"employment", "credit_history", "zip_code"}
    for _ in range(3):
        scene._do_train()
        scene._next_round_or_finish()
    texts = _texts(scene)
    assert not any(t.endswith("…") for t in texts), texts
    joined = " ".join(texts)
    for label in ("Zatrudnienie", "Historia kredytowa", "Kod pocztowy"):
        assert label in joined
