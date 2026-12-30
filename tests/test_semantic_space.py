from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def test_words_all_in_valid_clusters():
    from cognitive_data_arcade.games.semantic_space.word_data import CLUSTERS, WORDS

    for key, wd in WORDS.items():
        assert wd["cluster"] in CLUSTERS, f"{key} has unknown cluster {wd['cluster']}"


def test_coordinates_in_range():
    from cognitive_data_arcade.games.semantic_space.word_data import WORDS

    for key, wd in WORDS.items():
        assert 0.0 <= wd["x"] <= 1.0, f"{key} x={wd['x']} out of range"
        assert 0.0 <= wd["y"] <= 1.0, f"{key} y={wd['y']} out of range"


def test_similarities_all_50():
    from cognitive_data_arcade.games.semantic_space.word_data import SIMILARITIES, WORDS

    assert len(SIMILARITIES) == len(WORDS)
    for key in WORDS:
        assert key in SIMILARITIES, f"{key} missing from SIMILARITIES"
        assert len(SIMILARITIES[key]) == 8


def test_similarities_keys_exist():
    from cognitive_data_arcade.games.semantic_space.word_data import SIMILARITIES, WORDS

    for word, neighbors in SIMILARITIES.items():
        for neighbor_key, sim in neighbors:
            assert neighbor_key in WORDS, f"neighbor {neighbor_key!r} not in WORDS"
            assert 0.0 <= sim <= 1.0, f"sim {sim} out of range for {word}->{neighbor_key}"


def test_analogies_structure():
    from cognitive_data_arcade.games.semantic_space.word_data import ANALOGIES

    assert len(ANALOGIES) == 4
    for tup in ANALOGIES:
        assert len(tup) == 7, f"Expected 7-tuple, got {len(tup)}"
        a, b, c, answer, distractors, expl_pl, expl_en = tup
        assert isinstance(distractors, list) and len(distractors) == 3
        assert isinstance(expl_pl, str) and expl_pl
        assert isinstance(expl_en, str) and expl_en


def test_bridge_words_reference_valid_clusters():
    from cognitive_data_arcade.games.semantic_space.word_data import BRIDGE_WORDS, CLUSTERS, WORDS

    for word_key, clusters, difficulty in BRIDGE_WORDS:
        assert word_key in WORDS, f"{word_key} not in WORDS"
        for c in clusters:
            assert c in CLUSTERS, f"{c} not a valid cluster"
        assert difficulty in (2, 3)


def test_build_session_length():
    from cognitive_data_arcade.games.semantic_space.missions import build_session

    assert len(build_session()) == 8


def test_build_session_types():
    from cognitive_data_arcade.games.semantic_space.missions import build_session

    types = [m.type for m in build_session()]
    assert types.count("neighbors") == 2
    assert types.count("odd_one_out") == 2
    assert types.count("bridge") == 2
    assert types.count("analogy") == 2


def test_build_session_difficulty_ascending():
    from cognitive_data_arcade.games.semantic_space.missions import build_session

    session = build_session()
    assert session[0].difficulty == 1
    assert session[1].difficulty == 1
    assert session[-1].difficulty == 3


def test_neighbors_answers_in_words():
    from cognitive_data_arcade.games.semantic_space.missions import build_session
    from cognitive_data_arcade.games.semantic_space.word_data import WORDS

    for m in build_session():
        if m.type == "neighbors":
            for key in m.answers:
                assert key in WORDS


def test_analogy_missions_have_formula():
    from cognitive_data_arcade.games.semantic_space.missions import build_session

    for m in build_session():
        if m.type == "analogy":
            assert "=" in m.formula
            assert len(m.answers) == 1
            assert len(m.distractors) == 3


def test_game_scene_instantiates():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.semantic_space.game import SemanticSpaceScene

    scene = SemanticSpaceScene()
    assert not scene.is_done()
    assert scene.next_scene() is None


def test_phase_mission_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.semantic_space.missions import build_session
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

    session = build_session()
    scene = PhaseMissionScene(missions=session, round_idx=0, session_score=0, round_results=[])
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)  # must not raise


def test_phase_mission_space_no_submit_when_empty():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.semantic_space.missions import build_session
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

    session = build_session()
    scene = PhaseMissionScene(missions=session, round_idx=0, session_score=0, round_results=[])
    ev = pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_SPACE, "mod": 0, "unicode": " ", "scancode": 0}
    )
    scene.handle_event(ev)
    assert not scene.is_done()  # neighbors needs 3 selected first


def test_phase_mission_analogy_scene_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.semantic_space.missions import build_session
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

    session = build_session()
    # Mission 6 (idx=6) is analogy type
    scene = PhaseMissionScene(missions=session, round_idx=6, session_score=0, round_results=[])
    surf = pygame.Surface((1024, 720))
    scene.draw(surf)  # must not raise


def test_phase_result_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.semantic_space.phase_result import PhaseResultScene

    results = [
        {"type": "neighbors", "correct": True, "score": 30},
        {"type": "odd_one_out", "correct": False, "score": 0},
        {"type": "bridge", "correct": True, "score": 25},
        {"type": "analogy", "correct": True, "score": 30},
    ]
    scene = PhaseResultScene(session_score=85, round_results=results)
    surf = pygame.Surface((1024, 720))
    assert not scene.is_done()
    scene.draw(surf)  # must not raise
    assert scene.next_scene() is None


def test_lesson_24_content_structure():
    from cognitive_data_arcade.lessons.lesson_24 import CONTENT

    for lang in ("pl", "en"):
        assert lang in CONTENT
        for key in ("theory", "notes", "tasks"):
            assert key in CONTENT[lang]
            assert len(CONTENT[lang][key]) >= 2


def test_menu_has_lesson_24():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [n for n, _ in _LESSONS]
    assert 24 in nums


# ── Batch 6: readable map, feedback in place, round-game look ──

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
    from cognitive_data_arcade.games.semantic_space.missions import build_session
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

    pygame.init()
    return PhaseMissionScene(build_session(), idx, 0, [])


def _node(word: str) -> tuple[int, int]:
    from cognitive_data_arcade.games.semantic_space.map_layout import node_positions

    return node_positions()[word]


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    return canvas


def _texts(scene) -> list[str]:
    return [b.text for b in _traced(scene).blits]


def _column_texts(scene) -> list[str]:
    from cognitive_data_arcade.ui.round_bar import COLUMN

    return [b.text for b in _traced(scene).blits if COLUMN.contains(pygame.Rect(b.rect))]


def _play_to_session(pm):
    from cognitive_data_arcade.games.semantic_space.phase_mission import start_session

    pygame.init()
    scene = start_session()
    for _ in range(8):
        m = scene._mission
        scene._selected = set(m.answers if m.type == "neighbors" else m.answers[:1])
        scene._submit()
        scene._advance()
        scene = scene.next_scene()
    scene._pm, scene._strings = pm, PL
    return scene


def test_labels_never_overlap_on_the_real_data():
    from cognitive_data_arcade.engine.fonts import get_font_px
    from cognitive_data_arcade.games.semantic_space.map_layout import (
        MAP_RECT,
        NODE_R,
        node_positions,
        place_labels,
    )
    from cognitive_data_arcade.games.semantic_space.word_data import WORDS

    pygame.init()
    positions = node_positions()
    plates = place_labels(positions, get_font_px(13))
    assert set(plates) == set(WORDS)
    boxes = {
        w: pygame.Rect(x - NODE_R, y - NODE_R, 2 * NODE_R, 2 * NODE_R)
        for w, (x, y) in positions.items()
    }
    words = list(plates)
    for i, a in enumerate(words):
        assert MAP_RECT.contains(plates[a]), a
        for b in words[i + 1 :]:
            assert not plates[a].colliderect(plates[b]), (a, b)
        for other, box in boxes.items():
            if other != a:
                assert not plates[a].colliderect(box), (a, other)


def test_cluster_colours_are_tokens():
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.semantic_space.map_layout import CLUSTER_COLORS
    from cognitive_data_arcade.games.semantic_space.word_data import CLUSTERS

    assert {
        "emocje": colors.mix(colors.ACCENT_LIGHT, colors.ERROR, 0.5),
        "zwierzeta": colors.DONE,
        "nauka": colors.LAB,
        "jedzenie": colors.PUZZLE,
        "sport": colors.ACCENT_LIGHT,
    } == CLUSTER_COLORS
    assert all("color" not in c for c in CLUSTERS.values())


@pytest.mark.parametrize("kind", ["odd_one_out", "analogy"])
def test_click_selects_and_does_not_submit(kind):
    scene = _mission(1 if kind == "odd_one_out" else 6)
    scene.draw(pygame.Surface((1024, 768)))
    if kind == "odd_one_out":
        scene.handle_event(_click(_node("kot")))
        assert scene._selected == {"kot"}
    else:
        rect, opt = scene.option_rects()[0]
        scene.handle_event(_click(rect.center))
        assert scene._selected == {opt}
    assert not scene._revealed and not scene.is_done()


def test_selection_limits_hold():
    scene = _mission(0)
    scene.draw(pygame.Surface((1024, 768)))
    for word in ("spokoj", "szczescie"):
        scene.handle_event(_click(_node(word)))
    scene.handle_event(_key(pygame.K_RETURN))
    assert not scene._revealed  # two of three
    scene.handle_event(_click(_node("milosc")))
    scene.handle_event(_click(_node("kot")))
    assert scene._selected == {"spokoj", "szczescie", "milosc"}

    odd = _mission(1)
    odd.draw(pygame.Surface((1024, 768)))
    odd.handle_event(_click(_node("pies")))  # not one of the four candidates
    assert odd._selected == set()


def test_target_is_not_selectable():
    scene = _mission(0)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click(_node("radosc")))
    assert scene._selected == set()


def test_bridge_shows_no_target():
    scene = _mission(4)
    assert not any("wynik" in t for t in _column_texts(scene))


def test_submit_reveals_in_place_and_waits():
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

    scene = _mission(0)
    scene._selected = {"spokoj", "szczescie", "milosc"}
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene._revealed and not scene.is_done()
    scene.update(10_000)
    assert not scene.is_done()
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()
    nxt = scene.next_scene()
    assert isinstance(nxt, PhaseMissionScene) and nxt._round_idx == 1
    assert nxt._session_score == 30


def test_partial_neighbours_read_czesciowo():
    scene = _mission(0)
    scene._selected = {"spokoj", "szczescie", "kot"}
    scene._submit()
    texts = _column_texts(scene)
    assert "Częściowo" in texts
    assert any(re.fullmatch(r"0,\d\d", t) for t in texts), texts


def test_one_enter_moves_one_screen(pm):
    from cognitive_data_arcade.games.semantic_space.game import SemanticSpaceScene

    game = SemanticSpaceScene(pm, PL)
    first = game._current
    first._selected = {"spokoj", "szczescie", "milosc"}
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert game._current is first and first._revealed and not first.is_done()


def test_click_that_closes_the_hint_does_nothing_else():
    scene = _mission(1)
    scene.draw(pygame.Surface((1024, 768)))
    scene.handle_event(_click((300, 300), button=3))
    assert scene._hint_visible
    scene.handle_event(_click(_node("kot")))
    assert not scene._hint_visible
    assert scene._selected == set()


def test_hint_shows_the_mission_hint():
    scene = _mission(0)
    scene.handle_event(_click((300, 300), button=3))
    joined = " ".join(_texts(scene))
    assert scene._mission.hint_pl.split()[0] in joined


def test_game_starts_in_round_one(pm):
    from cognitive_data_arcade.games.semantic_space.game import SemanticSpaceScene
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

    game = SemanticSpaceScene(pm, PL)
    assert isinstance(game._current, PhaseMissionScene)
    assert game._current._round_idx == 0


def test_replay_starts_round_one_of_a_new_session(pm):
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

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
    from cognitive_data_arcade.games.semantic_space.game import SemanticSpaceScene
    from cognitive_data_arcade.games.semantic_space.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = SemanticSpaceScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    game._current = _play_to_session(pm)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def test_session_screen_stays_inside(pm):
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    session = _play_to_session(pm)
    canvas = _traced(session)
    for b in canvas.blits:
        rect = pygame.Rect(b.rect)
        if rect.bottom <= BAR_H:
            continue
        assert CARD.contains(rect) or COLUMN.contains(rect), (b.text, b.rect)
    texts = [b.text for b in canvas.blits]
    assert "Zakończ" in texts and "Zagraj ponownie" in texts


def test_hints_use_typographic_signs():
    from cognitive_data_arcade.games.semantic_space.missions import build_session

    for m in build_session():
        assert " -- " not in m.hint_pl and "dynamika " not in m.hint_pl, m.hint_pl
        assert not re.search(r"(?<![\w])-\d", m.hint_pl), m.hint_pl


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(24, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(24, pm, PL)(), HowToPlayScene)


@pytest.mark.parametrize("idx", range(8))
def test_reveal_marks_leave_labels_and_other_nodes_alone(monkeypatch, idx):
    from cognitive_data_arcade.games.semantic_space import phase_mission
    from cognitive_data_arcade.games.semantic_space.map_layout import NODE_R

    drawn = []
    monkeypatch.setattr(phase_mission, "draw_mark", lambda surface, rect, ok: drawn.append(rect))
    scene = _mission(idx)
    # Mark every node: the right answers get checks, every other word a cross.
    scene._selected = set(scene._node_pos) - {scene._mission.target}
    scene._revealed = True
    scene._draw_map(pygame.Surface((1024, 768)))
    plates = scene._plates()
    boxes = {
        w: pygame.Rect(x - NODE_R, y - NODE_R, 2 * NODE_R, 2 * NODE_R)
        for w, (x, y) in scene._node_pos.items()
    }
    if scene._mission.type == "analogy":
        assert drawn == []
        return
    assert drawn
    for rect in drawn:
        own = next((w for w, box in boxes.items() if box.collidepoint(rect.center)), None)
        assert own is not None, f"mark {rect} is not on a node"
        assert boxes[own].contains(rect), own
        hit = [w for w, p in plates.items() if p.colliderect(rect)]
        assert hit == [], (own, hit)
