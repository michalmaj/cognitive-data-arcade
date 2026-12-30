# tests/test_emotion_classifier.py
from __future__ import annotations


def test_lexicon_classify_positive():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import classify

    verdict, total = classify({"znakomite": 2, "zadowoleni": 1})
    assert verdict == "positive"
    assert total == 3


def test_lexicon_classify_negative():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import classify

    verdict, total = classify({"porażka": -2, "fatalne": -2})
    assert verdict == "negative"
    assert total == -4


def test_lexicon_classify_neutral():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import classify

    verdict, total = classify({"dobry": 1, "błąd": -1})
    assert verdict == "neutral"
    assert total == 0


def test_classify_empty_returns_neutral():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import classify

    verdict, total = classify({})
    assert verdict == "neutral"
    assert total == 0


def test_compute_round_score_correct_positive_tag():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import compute_round_score

    # Player tagged "znakomite" as positive → matches lexicon score +2
    pts, neg, beat, speed = compute_round_score(
        tagged_words={"znakomite": "positive"},
        word_scores={"znakomite": 2},
        truth="positive",
        elapsed_s=10.0,
        player_verdict="positive",
    )
    assert pts == 5
    assert neg == 0
    assert beat == 0  # lexicon also says positive == truth → no beat bonus
    assert speed == 5  # < 15s


def test_compute_round_score_wrong_tag():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import compute_round_score

    pts, neg, beat, speed = compute_round_score(
        tagged_words={"znakomite": "negative"},  # wrong
        word_scores={"znakomite": 2},
        truth="positive",
        elapsed_s=20.0,
        player_verdict="positive",
    )
    assert pts == 0
    assert neg == -2
    assert speed == 0  # >= 15s


def test_compute_round_score_beat_bonus():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import compute_round_score

    # Sentence truth=neutral, lexicon sees "zadowoleni" (+1) → says positive
    # The student rates the sentence neutral → matches truth → beat!
    pts, neg, beat, speed = compute_round_score(
        tagged_words={},
        word_scores={"zadowoleni": 1},
        truth="neutral",
        elapsed_s=5.0,
        player_verdict="neutral",
    )
    assert beat == 15
    assert speed == 5  # elapsed_s=5.0 < 15.0


def test_trap_labels_all_five():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import TRAP_LABELS

    for key in ("clear_pos", "clear_neg", "negation", "intensity", "irony", "mixed"):
        assert key in TRAP_LABELS


def test_trap_hints_all_five():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import TRAP_HINTS

    for key in ("clear_pos", "clear_neg", "negation", "intensity", "irony", "mixed"):
        assert key in TRAP_HINTS
        assert TRAP_HINTS[key]  # non-empty string


def test_sentence_bank_non_empty():
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

    assert len(SENTENCE_BANK) >= 40


def test_chip_tokens_cover_word_scores_keys():
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

    for s in SENTENCE_BANK:
        tokens = {tok.rstrip(".,;:!?").lower() for tok in s.text.split()}
        for key in s.word_scores:
            assert key in tokens, f"word_scores key '{key}' not found as chip token in: {s.text}"


def test_sentence_bank_trap_types():
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

    traps = {s.trap for s in SENTENCE_BANK}
    assert traps >= {"clear_pos", "clear_neg", "negation", "intensity", "irony", "mixed"}


def test_sentence_bank_truth_values():
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

    valid = {"positive", "negative", "neutral", "mixed"}
    for s in SENTENCE_BANK:
        assert s.truth in valid, f"Bad truth '{s.truth}' in: {s.text}"


def test_session_draw_8_no_repeat():
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK, draw_session

    session = draw_session(SENTENCE_BANK)
    assert len(session) == 8
    texts = [s.text for s in session]
    assert len(texts) == len(set(texts)), "Duplicate sentence in session"


def test_session_draw_first_two_clear():
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK, draw_session

    for _ in range(10):  # random draw, repeat to be sure
        session = draw_session(SENTENCE_BANK)
        assert session[0].trap == "clear_pos"
        assert session[1].trap == "clear_neg"


import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def _pygame():
    import pygame

    pygame.init()
    return pygame


def test_calc_stats_groups_clear():
    from cognitive_data_arcade.games.emotion_classifier.phase_session_result import _calc_stats

    results = [
        {"trap": "clear_pos", "beat_lexicon": True},
        {"trap": "clear_neg", "beat_lexicon": False},
        {"trap": "negation", "beat_lexicon": True},
    ]
    stats = _calc_stats(results)
    assert stats["clear"] == (1, 2)
    assert stats["negation"] == (1, 1)
    assert stats["intensity"] == (0, 0)


def test_calc_stats_empty():
    from cognitive_data_arcade.games.emotion_classifier.phase_session_result import _calc_stats

    stats = _calc_stats([])
    for cat in ("clear", "negation", "intensity", "irony", "mixed"):
        assert stats[cat] == (0, 0)


def test_phase_session_result_renders():
    pg = _pygame()
    from cognitive_data_arcade.games.emotion_classifier.phase_session_result import (
        PhaseSessionResultScene,
    )

    round_results = [
        {"trap": "clear_pos", "beat_lexicon": True},
        {"trap": "negation", "beat_lexicon": False},
    ]
    scene = PhaseSessionResultScene(session_score=75, round_results=round_results)
    surf = pg.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)  # must not raise
    assert scene.next_scene() is None


def test_emotion_classifier_scene_instantiates():
    _pygame()
    from cognitive_data_arcade.games.emotion_classifier.game import EmotionClassifierScene

    scene = EmotionClassifierScene()
    assert not scene.is_done()
    assert scene.next_scene() is None


def test_lesson_23_content_structure():
    from cognitive_data_arcade.lessons.lesson_23 import CONTENT

    for lang in ("pl", "en"):
        assert lang in CONTENT
        for key in ("theory", "notes", "tasks"):
            assert key in CONTENT[lang]
            assert len(CONTENT[lang][key]) >= 2


def test_menu_has_lesson_23():
    from cognitive_data_arcade.ui.menu import _LESSONS

    lesson_nums = [n for n, _ in _LESSONS]
    assert 23 in lesson_nums


# ── Batch 6: the student's verdict and the round-game look ──

import re  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from cognitive_data_arcade.engine.i18n import PL  # noqa: E402
from cognitive_data_arcade.profile.manager import ProfileManager  # noqa: E402

_NEGATION_TEXT = "Badani nie wyrazili zadowolenia z przebiegu sesji."


@pytest.fixture
def pm(tmp_path):
    _pygame()
    return ProfileManager(tmp_path / "profile.json")


def _key(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")


def _click(pos: tuple[int, int], button: int = 1) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos)


def _round(text: str | None = None, idx: int = 0):
    from cognitive_data_arcade.games.emotion_classifier.phase_round import PhaseRoundScene
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

    _pygame()
    sentences = list(SENTENCE_BANK[:8])
    if text is not None:
        sentences[idx] = next(s for s in SENTENCE_BANK if s.text == text)
    return PhaseRoundScene(sentences, idx, 0, [])


def _play_to_session(pm):
    from cognitive_data_arcade.games.emotion_classifier.phase_round import start_session

    _pygame()
    scene = start_session()
    for _ in range(8):
        scene._verdict = scene._sentence.truth
        scene._submit()
        result = scene.next_scene()
        result._advance()
        scene = result.next_scene()
    scene._pm, scene._strings = pm, PL
    return scene


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    return canvas


def _texts(scene) -> list[str]:
    return [b.text for b in _traced(scene).blits]


def _inside_card_or_column(scene) -> list[tuple[str, tuple]]:
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    outside = []
    for b in _traced(scene).blits:
        rect = pygame.Rect(b.rect)
        if rect.bottom <= BAR_H or rect.top >= CARD.bottom:  # the bar and the footer row
            continue
        if not (CARD.contains(rect) or COLUMN.contains(rect)):
            outside.append((b.text, b.rect))
    return outside


def test_beat_bonus_needs_the_students_verdict():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import compute_round_score

    got = compute_round_score(
        {"zadowolenia": "negative"}, {"zadowolenia": 1}, "negative", 20.0, "negative"
    )
    assert got == (0, -2, 15, 0)


def test_tags_alone_do_not_decide_the_verdict():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import compute_round_score

    got = compute_round_score(
        {"zadowolenia": "negative"}, {"zadowolenia": 1}, "negative", 20.0, "positive"
    )
    assert got[2] == 0


def test_negation_sentence_earns_the_beat_bonus():
    scene = _round(_NEGATION_TEXT)
    scene._tagged = {"zadowolenia": "negative"}
    scene.handle_event(_key(pygame.K_2))
    scene.handle_event(_key(pygame.K_RETURN))
    result = scene.next_scene()._result
    assert result["beat_bonus"] == 15
    assert result["player_verdict"] == "negative"
    assert result["lexicon_verdict"] == "positive"
    assert result["player_ok"] is True and result["lexicon_ok"] is False


def test_game_starts_in_round_one(pm):
    from cognitive_data_arcade.games.emotion_classifier.game import EmotionClassifierScene
    from cognitive_data_arcade.games.emotion_classifier.phase_round import PhaseRoundScene

    game = EmotionClassifierScene(pm, PL)
    assert isinstance(game._current, PhaseRoundScene)
    assert game._current._round_idx == 0


def test_replay_starts_round_one_of_a_new_session(pm):
    from cognitive_data_arcade.games.emotion_classifier.phase_round import PhaseRoundScene

    session = _play_to_session(pm)
    session.draw(pygame.Surface((1024, 768)))
    session.handle_event(_click(session.replay_rect().center))
    nxt = session.next_scene()
    assert isinstance(nxt, PhaseRoundScene)
    assert nxt._round_idx == 0 and nxt._round_results == [] and nxt._session_score == 0


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    session = _play_to_session(pm)
    session.draw(pygame.Surface((1024, 768)))
    if how == "click":
        session.handle_event(_click(session.finish_rect().center))
    else:
        session.handle_event(_key(pygame.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.emotion_classifier.game import EmotionClassifierScene
    from cognitive_data_arcade.games.emotion_classifier.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = EmotionClassifierScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    game._current = _play_to_session(pm)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def test_confirm_needs_a_verdict():
    from cognitive_data_arcade.games.emotion_classifier.phase_round_result import (
        PhaseRoundResultScene,
    )

    scene = _round()
    scene.handle_event(_key(pygame.K_RETURN))
    assert not scene.is_done()
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click(scene.confirm_rect().center))
    assert not scene.is_done()
    scene.handle_event(_key(pygame.K_2))
    assert scene._verdict == "negative"
    scene.handle_event(_key(pygame.K_RETURN))
    assert isinstance(scene.next_scene(), PhaseRoundResultScene)


def test_keys_and_clicks_choose_the_verdict():
    scene = _round()
    for key, verdict in (
        (pygame.K_1, "positive"),
        (pygame.K_3, "neutral"),
        (pygame.K_2, "negative"),
    ):
        scene.handle_event(_key(key))
        assert scene._verdict == verdict
    scene.draw(pygame.Surface((1024, 768)))
    for rect, verdict in zip(
        scene.segment_rects(), ("positive", "negative", "neutral"), strict=True
    ):
        scene.handle_event(_click(rect.center))
        assert scene._verdict == verdict
    assert not scene.is_done()


def test_one_enter_moves_one_screen(pm):
    from cognitive_data_arcade.games.emotion_classifier.game import EmotionClassifierScene
    from cognitive_data_arcade.games.emotion_classifier.phase_round_result import (
        PhaseRoundResultScene,
    )

    game = EmotionClassifierScene(pm, PL)
    game.handle_event(_key(pygame.K_1))
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert isinstance(game._current, PhaseRoundResultScene)
    assert not game._current.is_done()


@pytest.mark.parametrize(("ms", "speed"), [(16_000, 0), (5_000, 5)])
def test_clock_counts_update_time(ms, speed):
    scene = _round()
    scene.update(ms)
    scene._verdict = "positive"
    scene._submit()
    assert scene.next_scene()._result["speed_bonus"] == speed


def test_clock_is_shown():
    scene = _round()
    scene.update(3_000)
    texts = _texts(scene)
    assert "0:03" in texts and "bonus +5 pkt do 0:15" in texts
    scene.update(13_000)
    assert "bonus czasu minął" in _texts(scene)


def test_click_that_closes_the_hint_does_nothing_else():
    scene = _round()
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click((300, 600), button=3))
    assert scene._hint_visible
    chip, _word = scene.chip_rects()[0]
    scene.handle_event(_click(chip.center))
    assert not scene._hint_visible
    assert scene._tagged == {}


def test_hint_shows_the_trap_hint():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import TRAP_HINTS

    scene = _round(_NEGATION_TEXT)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click((300, 600), button=3))
    joined = " ".join(_texts(scene))
    assert TRAP_HINTS["negation"].split()[0] in joined


def test_right_click_on_a_chip_tags_it_negative():
    scene = _round(_NEGATION_TEXT)
    scene.draw(pygame.Surface((1024, 768)))
    rect = next(r for r, w in scene.chip_rects() if w.startswith("zadowolenia"))
    scene.handle_event(_click(rect.center, button=3))
    assert scene._tagged == {"zadowolenia": "negative"}
    assert not scene._hint_visible


def test_round_result_rows_never_show_minus_zero():
    for verdict in ("positive", "negative", "neutral"):
        scene = _round()
        scene._verdict = verdict
        scene._submit()
        for text in _texts(scene.next_scene()):
            assert "−0" not in text and "-0" not in text, text


def test_longest_texts_stay_inside():
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

    longest = max(SENTENCE_BANK, key=lambda s: len(s.text))
    scene = _round(longest.text)
    scene._verdict = "neutral"
    assert _inside_card_or_column(scene) == []
    wordy = max(SENTENCE_BANK, key=lambda s: len(s.explanation))
    scene = _round(wordy.text)
    scene._verdict = "neutral"
    scene._submit()
    result = scene.next_scene()
    assert _inside_card_or_column(result) == []
    joined = " ".join(_texts(result))
    assert wordy.explanation.split()[-1] in joined  # the explanation is not cut


def test_session_screen_stays_inside(pm):
    session = _play_to_session(pm)
    assert _inside_card_or_column(session) == []
    texts = _texts(session)
    assert any(t.startswith("Pobity leksykon") for t in texts)
    assert "Zakończ" in texts and "Zagraj ponownie" in texts


def test_explanations_and_hints_use_typographic_signs_and_stimuli_stay():
    from cognitive_data_arcade.games.emotion_classifier.lexicon import TRAP_HINTS
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

    strings = [s.explanation for s in SENTENCE_BANK] + list(TRAP_HINTS.values())
    for text in strings:
        assert " -- " not in text, text
        assert not re.search(r"(?<![\w])-\d", text), text
    assert "Wynik jest fantastyczny -- rekord pobity." in {s.text for s in SENTENCE_BANK}


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(23, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(23, pm, PL)(), HowToPlayScene)


@pytest.mark.parametrize(
    ("beaten", "text"), [(1, "Pobity leksykon: 1 raz"), (3, "Pobity leksykon: 3 razy")]
)
def test_beaten_count_reads_naturally(beaten, text):
    from cognitive_data_arcade.games.emotion_classifier.phase_session_result import (
        PhaseSessionResultScene,
    )

    _pygame()
    rows = [{"trap": "negation", "beat_lexicon": i < beaten, "round_score": 5} for i in range(4)]
    assert text in _texts(PhaseSessionResultScene(20, rows))


def test_hint_key_is_told_apart_from_negative_tagging():
    from cognitive_data_arcade.engine.i18n import EN
    from cognitive_data_arcade.games.emotion_classifier.info import get_game_info
    from cognitive_data_arcade.games.emotion_classifier.phase_round import _FOOTER

    for strings, hint, off in ((PL, "podpowiedź", "poza słowem"), (EN, "hint", "off a word")):
        bindings = get_game_info(strings).key_bindings
        hint_keys = [key for key, action in bindings if action == hint]
        assert hint_keys and all(off in key for key in hint_keys), bindings
    assert [caption for key, caption in _FOOTER if key == "PPM"] == ["podpowiedź (poza słowem)"]
