from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def test_topics_have_enough_words():
    from cognitive_data_arcade.games.topic_detective.topic_data import TOPICS

    for key, td in TOPICS.items():
        assert len(td["words"]) >= 10, f"{key} has only {len(td['words'])} words"


def test_documents_weights_sum_to_one():
    from cognitive_data_arcade.games.topic_detective.topic_data import DOCUMENTS

    for i, doc in enumerate(DOCUMENTS):
        total = sum(doc["weights"].values())
        assert abs(total - 1.0) <= 0.01, f"doc {i} weights sum to {total}"


def test_documents_dominant_is_max_weight():
    from cognitive_data_arcade.games.topic_detective.topic_data import DOCUMENTS

    for i, doc in enumerate(DOCUMENTS):
        max_key = max(doc["weights"], key=lambda k: doc["weights"][k])
        assert doc["dominant"] == max_key, (
            f"doc {i}: dominant={doc['dominant']} but max weight is {max_key}"
        )


def test_intruder_not_in_topic_words():
    from cognitive_data_arcade.games.topic_detective.topic_data import INTRUDER_SETS, TOPICS

    for s in INTRUDER_SETS:
        topic_words = TOPICS[s["topic"]]["words"]
        assert s["intruder"] not in topic_words, (
            f"intruder '{s['intruder']}' found in topic '{s['topic']}' words"
        )


def test_intruder_sets_count():
    from cognitive_data_arcade.games.topic_detective.topic_data import INTRUDER_SETS

    assert len(INTRUDER_SETS) == 8


def test_intruder_set_words_length():
    from cognitive_data_arcade.games.topic_detective.topic_data import INTRUDER_SETS

    for i, s in enumerate(INTRUDER_SETS):
        assert len(s["words"]) == 8, f"intruder set {i} has {len(s['words'])} words, expected 8"


def test_data_counts():
    from cognitive_data_arcade.games.topic_detective.topic_data import DOCUMENTS, TOPICS

    assert len(TOPICS) == 5
    assert len(DOCUMENTS) == 15


def test_build_session_length():
    from cognitive_data_arcade.games.topic_detective.missions import build_session

    assert len(build_session()) == 8


def test_build_session_order():
    from cognitive_data_arcade.games.topic_detective.missions import build_session

    types = [m.type for m in build_session()]
    assert types[:3] == ["name_topic", "name_topic", "name_topic"]
    assert types[3:6] == ["assign_doc", "assign_doc", "assign_doc"]
    assert types[6:] == ["intruder", "intruder"]


def test_build_session_difficulty_ascending():
    from cognitive_data_arcade.games.topic_detective.missions import build_session

    session = build_session()
    assert [m.difficulty for m in session] == [1, 1, 2, 1, 2, 2, 2, 3]


def test_game_scene_instantiates():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.topic_detective.game import TopicDetectiveScene

    scene = TopicDetectiveScene()
    assert not scene.is_done()
    assert scene.next_scene() is None


def test_phase_mission_name_topic_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.topic_detective.missions import build_session
    from cognitive_data_arcade.games.topic_detective.phase_mission import PhaseMissionScene

    session = build_session()
    # Mission 0 is name_topic
    scene = PhaseMissionScene(missions=session, round_idx=0, session_score=0, round_results=[])
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)


def test_phase_mission_assign_doc_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.topic_detective.missions import build_session
    from cognitive_data_arcade.games.topic_detective.phase_mission import PhaseMissionScene

    session = build_session()
    # Mission 3 is assign_doc
    scene = PhaseMissionScene(missions=session, round_idx=3, session_score=0, round_results=[])
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)


def test_phase_mission_intruder_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.topic_detective.missions import build_session
    from cognitive_data_arcade.games.topic_detective.phase_mission import PhaseMissionScene

    session = build_session()
    # Mission 6 is intruder
    scene = PhaseMissionScene(missions=session, round_idx=6, session_score=0, round_results=[])
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)


def test_phase_result_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.topic_detective.phase_result import PhaseResultScene

    results = [
        {"type": "name_topic", "correct": True, "score": 15},
        {"type": "name_topic", "correct": False, "score": 0},
        {"type": "name_topic", "correct": True, "score": 15},
        {"type": "assign_doc", "correct": True, "score": 20},
        {"type": "assign_doc", "correct": False, "score": 0},
        {"type": "assign_doc", "correct": True, "score": 20},
        {"type": "intruder", "correct": True, "score": 25},
        {"type": "intruder", "correct": False, "score": 0},
    ]
    scene = PhaseResultScene(session_score=95, round_results=results)
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)
    assert scene.next_scene() is None


def test_lesson_25_content_structure():
    from cognitive_data_arcade.lessons.lesson_25 import CONTENT

    for lang in ("pl", "en"):
        assert lang in CONTENT
        for key in ("theory", "notes", "tasks"):
            assert key in CONTENT[lang], f"missing {key} in {lang}"
            assert len(CONTENT[lang][key]) >= 2, f"{lang}.{key} has too few items"


def test_menu_has_lesson_25():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [n for n, _ in _LESSONS]
    assert 25 in nums


# ── Batch 6: feedback in place and the round-game look ──

import re  # noqa: E402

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


def _mission(idx: int):
    from cognitive_data_arcade.games.topic_detective.missions import build_session
    from cognitive_data_arcade.games.topic_detective.phase_mission import PhaseMissionScene

    pygame.init()
    return PhaseMissionScene(build_session(), idx, 0, [])


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    return canvas


def _texts(scene) -> list[str]:
    return [b.text for b in _traced(scene).blits]


def _option(scene, key: str) -> pygame.Rect:
    return next(rect for rect, k in scene.option_rects() if k == key)


def _chip(scene, word: str) -> pygame.Rect:
    return next(rect for rect, w in scene.chip_rects() if w == word)


def _inside(scene) -> list[tuple[str, tuple]]:
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    outside = []
    for b in _traced(scene).blits:
        rect = pygame.Rect(b.rect)
        if rect.bottom <= BAR_H or rect.top >= CARD.bottom:
            continue
        if not (CARD.contains(rect) or COLUMN.contains(rect)):
            outside.append((b.text, b.rect))
    return outside


def _play_to_session(pm):
    from cognitive_data_arcade.games.topic_detective.phase_mission import start_session

    pygame.init()
    scene = start_session()
    for _ in range(8):
        scene._selected = {scene._mission.answer}
        scene._submit()
        scene._advance()
        scene = scene.next_scene()
    scene._pm, scene._strings = pm, PL
    return scene


@pytest.mark.parametrize("kind", ["topic", "intruder"])
def test_click_selects_and_does_not_submit(kind):
    scene = _mission(0 if kind == "topic" else 6)
    scene.draw(pygame.Surface((1024, 768)))
    if kind == "topic":
        scene.handle_event(_click(_option(scene, "nauka").center))
        assert scene._selected == {"nauka"}
    else:
        scene.handle_event(_click(_chip(scene, "medal").center))
        assert scene._selected == {"medal"}
    assert not scene._revealed and not scene.is_done()


@pytest.mark.parametrize("idx", [0, 3, 6])
def test_enter_without_an_answer_does_nothing(idx):
    scene = _mission(idx)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_key(pygame.K_RETURN))
    scene.handle_event(_click(scene.confirm_rect().center))
    assert not scene._revealed and not scene.is_done()


@pytest.mark.parametrize("idx", [0, 3, 6])
def test_submit_reveals_in_place_and_waits(idx):
    from cognitive_data_arcade.games.topic_detective.phase_mission import PhaseMissionScene

    scene = _mission(idx)
    scene._selected = {scene._mission.answer}
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene._revealed and not scene.is_done()
    scene.update(10_000)
    assert not scene.is_done()
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()
    nxt = scene.next_scene()
    assert isinstance(nxt, PhaseMissionScene) and nxt._round_idx == idx + 1
    assert nxt._session_score == scene._round_result["score"] > 0


def test_wrong_topic_marks_both_answers():
    from cognitive_data_arcade.engine import colors

    scene = _mission(0)
    scene._selected = {"nauka"}
    scene._submit()
    assert scene._answer_marks() == {"nauka": False, "sport": True}
    surf = pygame.Surface((1024, 768))
    scene.draw(surf)

    def has(rect: pygame.Rect, color) -> bool:
        return any(
            tuple(surf.get_at((x, y)))[:3] == color
            for x in range(rect.left, rect.right)
            for y in range(rect.top, rect.bottom)
        )

    assert has(_option(scene, "nauka"), colors.ERROR)
    assert has(_option(scene, "sport"), colors.DONE)
    assert "Niestety" in _texts(scene)


def test_assign_reveal_shows_the_lda_bars():
    scene = _mission(3)
    scene._selected = {scene._mission.answer}
    scene._submit()
    texts = _texts(scene)
    for weight in scene._mission.payload["weights"].values():
        assert f"{round(weight * 100)}%" in texts


def test_one_enter_moves_one_screen(pm):
    from cognitive_data_arcade.games.topic_detective.game import TopicDetectiveScene

    game = TopicDetectiveScene(pm, PL)
    first = game._current
    first._selected = {"sport"}
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert game._current is first and first._revealed and not first.is_done()


def test_click_that_closes_the_hint_does_nothing_else():
    scene = _mission(0)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click((300, 300), button=3))
    assert scene._hint_visible
    scene.handle_event(_click(_option(scene, "sport").center))
    assert not scene._hint_visible
    assert scene._selected == set()


def test_hint_is_shown():
    scene = _mission(0)
    scene.handle_event(_click((300, 300), button=3))
    joined = " ".join(_texts(scene))
    assert scene._mission.hint_pl.split()[0] in joined


def test_longest_texts_stay_inside():
    from cognitive_data_arcade.games.topic_detective.missions import build_session
    from cognitive_data_arcade.games.topic_detective.topic_data import DOCUMENTS

    scene = _mission(3)
    longest = max(DOCUMENTS, key=lambda d: len(d["text_pl"]))
    scene._mission.payload["text_pl"] = longest["text_pl"]
    assert _inside(scene) == []
    joined = " ".join(_texts(scene))
    assert longest["text_pl"].split()[-1] in joined  # the document is not cut

    wordy = max(range(8), key=lambda i: len(build_session()[i].hint_pl))
    scene = _mission(wordy)
    scene._selected = {scene._mission.answer}
    scene._submit()
    assert _inside(scene) == []
    assert scene._mission.hint_pl.split()[-1] in " ".join(_texts(scene))


def test_session_screen_stays_inside(pm):
    session = _play_to_session(pm)
    assert _inside(session) == []
    texts = _texts(session)
    assert "Zakończ" in texts and "Zagraj ponownie" in texts


@pytest.mark.parametrize(("score", "stars"), [(130, 3), (120, 3), (80, 2), (79, 1), (0, 1)])
def test_stars_keep_their_thresholds(score, stars):
    from cognitive_data_arcade.games.topic_detective.phase_result import _stars

    assert _stars(score) == stars


def test_game_starts_in_round_one(pm):
    from cognitive_data_arcade.games.topic_detective.game import TopicDetectiveScene
    from cognitive_data_arcade.games.topic_detective.phase_mission import PhaseMissionScene

    game = TopicDetectiveScene(pm, PL)
    assert isinstance(game._current, PhaseMissionScene)
    assert game._current._round_idx == 0


def test_replay_starts_round_one_of_a_new_session(pm):
    from cognitive_data_arcade.games.topic_detective.phase_mission import PhaseMissionScene

    session = _play_to_session(pm)
    session.draw(pygame.Surface((1024, 768)))
    session.handle_event(_click(session.replay_rect().center))
    nxt = session.next_scene()
    assert isinstance(nxt, PhaseMissionScene)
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
    from cognitive_data_arcade.games.topic_detective.game import TopicDetectiveScene
    from cognitive_data_arcade.games.topic_detective.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = TopicDetectiveScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    game._current = _play_to_session(pm)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def test_hints_point_to_the_fingerprints_and_use_typographic_signs():
    from cognitive_data_arcade.games.topic_detective.missions import build_session

    for m in build_session():
        text = m.hint_pl
        assert " -- " not in text and "panel" not in text and "z rywalizacja" not in text, text
        assert not re.search(r"(?<![\w])-\d", text), text


def test_topics_have_no_colour_field():
    from cognitive_data_arcade.games.topic_detective.topic_data import TOPICS

    assert all("color" not in t for t in TOPICS.values())


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(25, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(25, pm, PL)(), HowToPlayScene)
