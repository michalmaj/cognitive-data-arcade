from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def test_classify_challenges_count():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import CLASSIFY_CHALLENGES

    assert len(CLASSIFY_CHALLENGES) == 3


def test_detect_challenges_count():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import DETECT_CHALLENGES

    assert len(DETECT_CHALLENGES) == 3


def test_complete_challenges_count():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import COMPLETE_CHALLENGES

    assert len(COMPLETE_CHALLENGES) == 3


def test_classify_answers_in_options():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import CLASSIFY_CHALLENGES

    for c in CLASSIFY_CHALLENGES:
        assert c.answer in c.options, f"answer '{c.answer}' not in options {c.options}"


def test_complete_answers_in_options():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import COMPLETE_CHALLENGES

    for c in COMPLETE_CHALLENGES:
        assert c.answer in c.options, f"answer '{c.answer}' not in options {c.options}"


def test_complete_four_options():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import COMPLETE_CHALLENGES

    for c in COMPLETE_CHALLENGES:
        assert len(c.options) == 4, f"expected 4 options, got {len(c.options)}"


def test_classify_ai_fails_at_least_once():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import CLASSIFY_CHALLENGES

    failures = [c for c in CLASSIFY_CHALLENGES if c.model_answer != c.answer]
    assert len(failures) >= 1


def test_difficulty_values():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import (
        CLASSIFY_CHALLENGES,
        COMPLETE_CHALLENGES,
        DETECT_CHALLENGES,
    )

    for c in CLASSIFY_CHALLENGES:
        assert c.difficulty == 1
    for c in DETECT_CHALLENGES:
        assert c.difficulty == 2
    for c in COMPLETE_CHALLENGES:
        assert c.difficulty == 3


def test_game_scene_instantiates():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.game import HumanVsModelScene

    scene = HumanVsModelScene()
    assert not scene.is_done()
    assert scene.next_scene() is None


def test_get_game_info_bilingual():
    from cognitive_data_arcade.engine.i18n import get_strings
    from cognitive_data_arcade.games.human_vs_model.info import get_game_info

    for lang in ("pl", "en"):
        strings = get_strings(lang)
        info = get_game_info(strings)
        assert info.title
        assert len(info.description_lines) >= 2
        assert len(info.key_bindings) >= 2


def test_phase_classify_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.challenge_data import CLASSIFY_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

    scene = PhaseClassifyScene(CLASSIFY_CHALLENGES, 0, 0, 0)
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)


def test_phase_classify_submit_correct():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.challenge_data import CLASSIFY_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

    scene = PhaseClassifyScene(CLASSIFY_CHALLENGES, 0, 0, 0)
    # CLASSIFY_CHALLENGES[0].answer = "Pozytywny" at index 0 in options
    # Option buttons: y_start = 44+200=244, each h=42, step=52
    # Button 0 center: y = 244 + 0*52 + 21 = 265
    correct = CLASSIFY_CHALLENGES[0].answer
    opt_idx = CLASSIFY_CHALLENGES[0].options.index(correct)
    click_y = 44 + 200 + opt_idx * 52 + 21
    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (256, click_y)})
    scene.handle_event(ev)
    scene.update(2000.0)  # skip AI thinking (> 1500ms)
    space = pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_SPACE, "mod": 0, "unicode": " ", "scancode": 0}
    )
    scene.handle_event(space)
    assert scene.is_done()
    nxt = scene.next_scene()
    assert nxt is not None
    assert nxt._session_score >= 10


def test_phase_classify_beat_ai_bonus():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.challenge_data import CLASSIFY_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

    # CLASSIFY_CHALLENGES[0]: model_answer="Negatywny" != answer="Pozytywny" -> AI fails
    scene = PhaseClassifyScene(CLASSIFY_CHALLENGES, 0, 0, 0)
    correct = CLASSIFY_CHALLENGES[0].answer
    opt_idx = CLASSIFY_CHALLENGES[0].options.index(correct)
    click_y = 44 + 200 + opt_idx * 52 + 21
    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (256, click_y)})
    scene.handle_event(ev)
    scene.update(2000.0)
    space = pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_SPACE, "mod": 0, "unicode": " ", "scancode": 0}
    )
    scene.handle_event(space)
    assert scene.is_done()
    nxt = scene.next_scene()
    assert nxt._session_score >= 15  # base 10 + beat-AI bonus 5


def test_phase_detect_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.challenge_data import DETECT_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_detect import PhaseDetectScene

    scene = PhaseDetectScene(DETECT_CHALLENGES, 0, 0, 0)
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)


def test_phase_detect_submit_correct():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.challenge_data import DETECT_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_detect import PhaseDetectScene

    scene = PhaseDetectScene(DETECT_CHALLENGES, 0, 0, 0)
    ev = pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": scene.button_rect(scene._slots[0]).center}
    )
    scene.handle_event(ev)
    scene.update(2000.0)  # skip AI thinking
    space = pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_SPACE, "mod": 0, "unicode": " ", "scancode": 0}
    )
    scene.handle_event(space)
    assert scene.is_done()
    nxt = scene.next_scene()
    assert nxt is not None
    assert nxt._session_score >= 30  # base 20 + beat-AI bonus 10


def test_phase_complete_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.challenge_data import COMPLETE_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_complete import PhaseCompleteScene

    scene = PhaseCompleteScene(COMPLETE_CHALLENGES, 0, 0, 0)
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)


def test_phase_complete_four_options_displayed():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.challenge_data import COMPLETE_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_complete import PhaseCompleteScene

    scene = PhaseCompleteScene(COMPLETE_CHALLENGES, 0, 0, 0)
    rects = scene._option_rects()
    assert len(rects) == 4


def test_phase_complete_submit_correct():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.challenge_data import COMPLETE_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_complete import PhaseCompleteScene

    scene = PhaseCompleteScene(COMPLETE_CHALLENGES, 0, 0, 0)
    correct = COMPLETE_CHALLENGES[0].answer
    opt_idx = COMPLETE_CHALLENGES[0].options.index(correct)
    # _OPT_Y_START = 264, _OPT_H = 42, _OPT_STEP = 52
    click_y = 264 + opt_idx * 52 + 21
    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (256, click_y)})
    scene.handle_event(ev)
    scene.update(2000.0)  # skip AI thinking
    space = pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_SPACE, "mod": 0, "unicode": " ", "scancode": 0}
    )
    scene.handle_event(space)
    assert scene.is_done()
    nxt = scene.next_scene()
    assert nxt is not None
    assert nxt._session_score >= 30  # base score; could be 45 if beat-AI


def test_phase_result_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.phase_result import PhaseResultScene

    scene = PhaseResultScene(session_score=270, beat_ai_count=9)
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)
    assert scene._session_score == 270


def test_menu_has_lesson_26():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame

    pygame.init()
    from cognitive_data_arcade.ui.menu import _LESSONS

    lesson_nums = [n for n, _ in _LESSONS]
    assert 26 in lesson_nums


def test_phase_levels_are_polish_with_semantic_colours():
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.human_vs_model import (
        phase_classify,
        phase_complete,
        phase_detect,
    )

    assert (phase_classify._LEVEL, phase_detect._LEVEL, phase_complete._LEVEL) == (
        ("Łatwy", colors.DONE),
        ("Średni", colors.PUZZLE),
        ("Trudny", colors.ERROR),
    )


def test_result_buttons_click_where_drawn():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene
    from cognitive_data_arcade.games.human_vs_model.phase_result import PhaseResultScene

    surf = pygame.Surface((1024, 768))
    scene = PhaseResultScene(session_score=120, beat_ai_count=3)
    scene.draw(surf)
    play, _menu = scene._button_rects()
    scene.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": play.center})
    )
    nxt = scene.next_scene()
    assert isinstance(nxt, PhaseClassifyScene)
    assert nxt._round_idx == 0 and nxt._session_score == 0 and nxt._records == []

    scene = PhaseResultScene(session_score=120, beat_ai_count=3, pm=None)
    scene.draw(surf)
    _play, menu = scene._button_rects()
    scene.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": menu.center})
    )
    assert scene.is_done()


def test_explanations_use_em_dashes_and_stimuli_stay():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import (
        CLASSIFY_CHALLENGES,
        COMPLETE_CHALLENGES,
        DETECT_CHALLENGES,
    )

    for ch in (*CLASSIFY_CHALLENGES, *DETECT_CHALLENGES, *COMPLETE_CHALLENGES):
        assert " -- " not in ch.explanation, ch.explanation
    assert any("A ty co -- notatki piszesz??" in ch.human_text for ch in DETECT_CHALLENGES)


# ── Batch 6: eight-round bar, mixed text order, session table ──

import pygame  # noqa: E402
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


def _detect(slots=None, round_idx: int = 0):
    from cognitive_data_arcade.games.human_vs_model.challenge_data import DETECT_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_detect import PhaseDetectScene

    pygame.init()
    return PhaseDetectScene(DETECT_CHALLENGES, round_idx, 0, 0, records=[], slots=slots)


def _answer(scene, correct: bool = True) -> None:
    """Answer the scene's round and let the AI finish thinking."""
    from cognitive_data_arcade.games.human_vs_model.phase_detect import PhaseDetectScene

    if isinstance(scene, PhaseDetectScene):
        human = scene._slots[scene._round_idx]
        other = "Prawy" if human == "Lewy" else "Lewy"
        scene._submit(human if correct else other)
    else:
        ch = scene._challenge
        wrong = next(o for o in ch.options if o != ch.answer)
        scene._submit(ch.answer if correct else wrong)
    scene.update(2000.0)


def _play_to_session(pm, correct: bool = True):
    from cognitive_data_arcade.games.human_vs_model.session import TOTAL_ROUNDS, start_session

    pygame.init()
    scene = start_session(seed=3)
    for _ in range(TOTAL_ROUNDS):
        _answer(scene, correct)
        scene._advance()
        scene = scene.next_scene()
    scene._pm, scene._strings = pm, PL
    return scene


@pytest.mark.parametrize("seed", range(21))
def test_detect_slots_use_both_positions(seed):
    import random

    from cognitive_data_arcade.games.human_vs_model.session import detect_slots

    slots = detect_slots(random.Random(seed))
    assert len(slots) == 3
    assert set(slots) == {"Lewy", "Prawy"}


def test_human_text_can_be_second():
    scene = _detect(slots=("Prawy", "Lewy", "Lewy"))
    texts = " ".join(_texts(scene))
    human = scene._challenge.human_text.split()[0]
    ai = scene._challenge.ai_text.split()[0]
    assert texts.index(ai) < texts.index(human)
    scene.handle_event(_click(scene.button_rect("Prawy").center))
    scene.update(2000.0)
    assert scene._correct and scene._round_score == 20 + 10
    scene.handle_event(_key(pygame.K_SPACE))
    assert scene.next_scene()._session_score == 30


def test_clicking_the_ai_text_is_wrong_when_the_human_text_is_second():
    scene = _detect(slots=("Prawy", "Lewy", "Lewy"))
    scene.handle_event(_click(scene.button_rect("Lewy").center))
    scene.update(2000.0)
    assert not scene._correct and scene._round_score == 0


def test_session_has_nine_rounds():
    from cognitive_data_arcade.games.human_vs_model.challenge_data import (
        CLASSIFY_CHALLENGES,
        COMPLETE_CHALLENGES,
        DETECT_CHALLENGES,
    )
    from cognitive_data_arcade.games.human_vs_model.session import ROUND_OFFSET, TOTAL_ROUNDS

    counts = (len(CLASSIFY_CHALLENGES), len(DETECT_CHALLENGES), len(COMPLETE_CHALLENGES))
    assert TOTAL_ROUNDS == sum(counts) == 9
    assert {"classify": 0, "detect": counts[0], "complete": sum(counts[:2])} == ROUND_OFFSET


def test_round_bar_counts_the_whole_session():
    texts = _texts(_detect())
    assert any(t.startswith("Runda 4 / 9") for t in texts), texts
    assert not any("/ 3" in t for t in texts)


def test_level_stays_visible():
    from cognitive_data_arcade.engine import colors

    blits = _traced(_detect()).blits
    assert any(b.text == "Średni" and b.color == colors.PUZZLE for b in blits)


@pytest.mark.parametrize("key", [pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE])
def test_enter_moves_on_after_the_reveal(key):
    scene = _detect()
    _answer(scene)
    scene.handle_event(_key(key))
    assert scene.is_done() and scene.next_scene() is not None


def test_reveal_hint_names_enter():
    scene = _detect()
    _answer(scene)
    texts = _texts(scene)
    assert "Enter" in texts and "Spacja" not in texts


def test_one_enter_moves_one_screen(pm):
    from cognitive_data_arcade.games.human_vs_model.challenge_data import COMPLETE_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.game import HumanVsModelScene
    from cognitive_data_arcade.games.human_vs_model.phase_complete import PhaseCompleteScene
    from cognitive_data_arcade.games.human_vs_model.phase_result import PhaseResultScene

    game = HumanVsModelScene(pm, PL)
    last = len(COMPLETE_CHALLENGES) - 1
    game._current = PhaseCompleteScene(COMPLETE_CHALLENGES, last, 0, 0, records=[])
    _answer(game._current)
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert isinstance(game._current, PhaseResultScene)
    assert not game._current.is_done() and not game.is_done()


def test_records_reach_the_session_result(pm):
    from cognitive_data_arcade.games.human_vs_model.session import RoundRecord

    session = _play_to_session(pm)
    records = session._records
    assert [r.task for r in records] == ["Klasyfikacja"] * 3 + ["Detekcja"] * 3 + [
        "Uzupełnianie"
    ] * 3
    assert all(isinstance(r, RoundRecord) and r.player_ok for r in records)
    assert not any(r.ai_ok for r in records[3:6])
    assert sum(r.points for r in records) == session._session_score


def test_session_table_marks_both_players(pm):
    session = _play_to_session(pm, correct=False)
    texts = _texts(session)
    for header in ("Runda", "Zadanie", "Ty", "AI", "Pkt"):
        assert header in texts
    assert "0 / 270 pkt" in texts and "Pokonane AI: 0" in texts


def test_session_screen_stays_inside(pm):
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    session = _play_to_session(pm)
    outside = []
    for b in _traced(session).blits:
        rect = pygame.Rect(b.rect)
        if rect.bottom <= BAR_H:
            continue
        if not (CARD.contains(rect) or COLUMN.contains(rect)):
            outside.append((b.text, b.rect))
    assert outside == []
    texts = _texts(session)
    assert "Zakończ" in texts and "Zagraj ponownie" in texts


def test_game_starts_in_round_one(pm):
    from cognitive_data_arcade.games.human_vs_model.game import HumanVsModelScene
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

    game = HumanVsModelScene(pm, PL)
    assert isinstance(game._current, PhaseClassifyScene)
    assert game._current._round_idx == 0 and game._current._records == []


def test_replay_starts_round_one_of_a_new_session(pm):
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

    session = _play_to_session(pm)
    session.draw(pygame.Surface((1024, 768)))
    replay, _finish = session._button_rects()
    session.handle_event(_click(replay.center))
    nxt = session.next_scene()
    assert isinstance(nxt, PhaseClassifyScene)
    assert nxt._round_idx == 0 and nxt._records == [] and nxt._session_score == 0


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    session = _play_to_session(pm)
    session.draw(pygame.Surface((1024, 768)))
    if how == "click":
        session.handle_event(_click(session._button_rects()[1].center))
    else:
        session.handle_event(_key(pygame.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.human_vs_model.game import HumanVsModelScene
    from cognitive_data_arcade.games.human_vs_model.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = HumanVsModelScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    game._current = _play_to_session(pm)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def test_info_names_enter():
    from cognitive_data_arcade.games.human_vs_model.info import get_game_info

    keys = [k for k, _ in get_game_info(PL).key_bindings]
    assert "Enter" in keys


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(26, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(26, pm, PL)(), HowToPlayScene)


def test_reveal_marks_the_pick_and_the_right_answer(monkeypatch):
    from cognitive_data_arcade.games.human_vs_model import round_ui
    from cognitive_data_arcade.games.human_vs_model.challenge_data import CLASSIFY_CHALLENGES
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene

    marks = []
    monkeypatch.setattr(round_ui, "draw_mark", lambda surface, rect, ok: marks.append((rect, ok)))
    scene = PhaseClassifyScene(CLASSIFY_CHALLENGES, 0, 0, 0, records=[])
    rects = dict((opt, rect) for rect, opt in scene._option_rects())
    wrong = next(o for o in scene._challenge.options if o != scene._challenge.answer)
    scene._submit(wrong)
    scene.update(2000.0)
    scene.draw(pygame.Surface((1024, 768)))
    assert sorted(ok for _, ok in marks) == [False, True]
    for rect, ok in marks:
        assert rects[wrong if not ok else scene._challenge.answer].contains(rect)


def test_detect_reveal_marks_the_human_text_box(monkeypatch):
    from cognitive_data_arcade.games.human_vs_model import round_ui

    calls = []
    monkeypatch.setattr(round_ui, "draw_mark", lambda surface, rect, ok: calls.append((rect, ok)))
    scene = _detect(slots=("Prawy", "Lewy", "Lewy"))
    scene._submit("Prawy")
    scene.update(2000.0)
    scene.draw(pygame.Surface((1024, 768)))
    assert len(calls) == 1
    rect, ok = calls[0]
    assert ok and scene.button_rect("Prawy").contains(rect)
