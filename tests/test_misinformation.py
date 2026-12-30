import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def test_network_configs_count():
    from cognitive_data_arcade.games.misinformation.networks import ROUNDS

    assert len(ROUNDS) == 3


def test_network_node_counts():
    from cognitive_data_arcade.games.misinformation.networks import ROUNDS

    for cfg in ROUNDS:
        assert cfg.n > 0


def test_generate_network_random():
    from cognitive_data_arcade.games.misinformation.networks import ROUNDS, build_graph

    g = build_graph(ROUNDS[0])
    assert len(g.nodes) == 15


def test_generate_network_scale_free():
    from cognitive_data_arcade.games.misinformation.networks import ROUNDS, build_graph

    g = build_graph(ROUNDS[1])
    assert len(g.nodes) == 20


def test_network_reproducible():
    from cognitive_data_arcade.games.misinformation.networks import ROUNDS, build_graph

    g1 = build_graph(ROUNDS[0])
    g2 = build_graph(ROUNDS[0])
    assert g1.edges == g2.edges


def test_game_scene_instantiates():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene

    scene = MisinformationScene()
    assert scene is not None
    pygame.quit()


def test_game_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene

    scene = MisinformationScene()
    scene.draw(surface)  # must not raise
    pygame.quit()


def test_menu_has_lesson_28():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [n for n, _ in _LESSONS]
    assert 28 in nums


# --- batch 7: the playable fact-checker, act results, the session ------------------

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


def _act(round_idx: int = 0, act: str = "spreader", records=None):
    from cognitive_data_arcade.games.misinformation.networks import ROUNDS
    from cognitive_data_arcade.games.misinformation.phase_act import PhaseActScene

    pygame.init()
    return PhaseActScene(ROUNDS[round_idx], round_idx, act, list(records or []))


def _screen_pos(scene, idx: int) -> tuple[int, int]:
    from cognitive_data_arcade.games.misinformation.phase_act import OFFSET

    node = scene._graph.nodes[idx]
    return round(node.x) + OFFSET[0], round(node.y) + OFFSET[1]


def _states(graph) -> list[str]:
    return [n.state for n in graph.nodes]


def _graph(states: list[str]):
    from cognitive_data_arcade.games.social_network.graph import Graph, Node

    return Graph(nodes=[Node(float(i * 10), 0.0, st) for i, st in enumerate(states)], edges=[])


@pytest.mark.parametrize("round_idx", [0, 1, 2])
def test_head_start_is_fixed_and_in_range(round_idx):
    from cognitive_data_arcade.games.misinformation.session import head_start, reached_frac

    start = head_start(round_idx)
    assert 0.40 <= reached_frac(start) <= 0.55
    assert any(n.state == "I" for n in start.nodes)
    assert _states(head_start(round_idx)) == _states(start)


def test_head_start_leaves_global_random_alone():
    import random

    from cognitive_data_arcade.games.misinformation.session import head_start

    random.seed(11)
    before = random.getstate()
    head_start(1)
    assert random.getstate() == before


def test_factchecker_starts_from_the_head_start():
    from cognitive_data_arcade.games.misinformation.session import head_start

    scene = _act(1, "factchecker")
    assert _states(scene._graph) == _states(head_start(1))
    assert _states(scene._start) == _states(head_start(1))


def test_factchecker_does_not_end_on_the_first_frame():
    scene = _act(0, "factchecker")
    scene.update(16)
    assert not scene.is_done()


def test_factchecker_ends_when_no_node_is_infected():
    from cognitive_data_arcade.games.misinformation.session import protected_frac

    scene = _act(2, "factchecker")
    for node in scene._graph.nodes:
        if node.state == "I":
            node.state = "R"
    scene.update(0)
    assert scene.is_done()
    record = scene.next_scene()._records[-1]
    assert record.act == "factchecker"
    assert record.percent == int(protected_frac(scene._start, scene._graph) * 100)


def test_cured_nodes_are_not_protected():
    from cognitive_data_arcade.games.misinformation.session import protected_frac

    start = _graph(["I", "S", "S", "S", "S"])
    end = _graph(["R", "S", "R", "R", "S"])
    assert protected_frac(start, end) == 0.5


def test_protect_goal_gives_the_bonus():
    from cognitive_data_arcade.games.misinformation.session import factchecker_record

    start = _graph(["I"] + ["S"] * 100)
    half = _graph(["R"] + ["S"] * 50 + ["R"] * 50)
    under = _graph(["R"] + ["S"] * 49 + ["R"] * 51)
    assert factchecker_record(0, start, half, 3).bonus == 10
    assert factchecker_record(0, start, under, 3).bonus == 0
    assert factchecker_record(0, start, half, 3).points == 60


def test_clicks_are_counted_in_both_acts():
    spreader = _act(0, "spreader")
    target = next(i for i, n in enumerate(spreader._graph.nodes) if n.state == "S")
    spreader.handle_event(_click(_screen_pos(spreader, target)))
    spreader.handle_event(_click((30, 700)))  # empty card space
    assert spreader._clicks == 1

    checker = _act(0, "factchecker")
    target = next(i for i, n in enumerate(checker._graph.nodes) if n.state == "I")
    checker.handle_event(_click(_screen_pos(checker, target)))
    assert checker._graph.nodes[target].state == "R"
    assert checker._clicks == 1


def test_spreader_rules_are_unchanged():
    scene = _act(0, "spreader")
    assert scene._graph.nodes[0].state == "I"
    target = next(i for i, n in enumerate(scene._graph.nodes) if n.state == "S")
    scene.handle_event(_click(_screen_pos(scene, target)))
    assert scene._graph.nodes[target].state == "I"
    for node in scene._graph.nodes[: int(len(scene._graph.nodes) * 0.6) + 1]:
        node.state = "I"
    scene.update(0)
    assert scene.is_done()
    record = scene.next_scene()._records[-1]
    assert record.bonus == 10


def test_act_ends_once():
    from cognitive_data_arcade.games.misinformation.session import ACT_SECS

    scene = _act(0, "factchecker")
    for node in scene._graph.nodes:
        if node.state == "I":
            node.state = "R"
    scene.update(ACT_SECS * 1000)
    first = scene.next_scene()
    scene.update(ACT_SECS * 1000)
    scene._end_act()
    assert scene.next_scene() is first
    assert len(first._records) == 1


def _advance_act(game) -> None:
    """End the current act, then pass its result: two screens."""
    game._current._end_act()
    game.update(0)
    game._current._advance()
    game.update(0)


def test_game_starts_with_round_one_spreader():
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene
    from cognitive_data_arcade.games.misinformation.phase_act import PhaseActScene

    pygame.init()
    game = MisinformationScene()
    assert isinstance(game._current, PhaseActScene)
    assert (game._current._round_idx, game._current._act) == (0, "spreader")


def test_act_results_lead_through_the_session():
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene
    from cognitive_data_arcade.games.misinformation.phase_act import PhaseActScene
    from cognitive_data_arcade.games.misinformation.phase_act_result import (
        PhaseActResultScene,
    )
    from cognitive_data_arcade.games.misinformation.phase_result import PhaseResultScene

    pygame.init()
    game = MisinformationScene()
    seen = []
    for _ in range(6):
        act = game._current
        assert isinstance(act, PhaseActScene)
        seen.append((act._round_idx, act._act))
        act._end_act()
        game.update(0)
        assert isinstance(game._current, PhaseActResultScene)
        game.handle_event(_key(pygame.K_RETURN))
        game.update(0)
    assert seen == [(r, a) for r in range(3) for a in ("spreader", "factchecker")]
    assert isinstance(game._current, PhaseResultScene)
    assert len(game._current._records) == 6


def test_one_enter_moves_one_screen():
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene
    from cognitive_data_arcade.games.misinformation.phase_act_result import (
        PhaseActResultScene,
    )

    pygame.init()
    game = MisinformationScene()
    game.handle_event(_key(pygame.K_RETURN))  # no button on an act screen
    game.update(0)
    assert game._current._act == "spreader"
    game._current._end_act()
    game.update(0)
    result = game._current
    assert isinstance(result, PhaseActResultScene)
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert game._current._act == "factchecker"
    assert not game._current.is_done()


def _play_session(game) -> None:
    for _ in range(6):
        _advance_act(game)


def test_replay_starts_a_new_session_in_the_same_scene(pm):
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene
    from cognitive_data_arcade.games.misinformation.phase_act import PhaseActScene

    game = MisinformationScene(pm, PL)
    _play_session(game)
    game._current._replay()
    game.update(0)
    assert isinstance(game._current, PhaseActScene)
    assert (game._current._round_idx, game._current._act) == (0, "spreader")
    assert game._current._records == []
    assert not isinstance(game._current, MisinformationScene)


def test_second_session_awards_ap_like_the_first(pm):
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene

    game = MisinformationScene(pm, PL)
    _play_session(game)
    game._current._replay()  # "Zagraj ponownie" on the first session's result
    game.update(0)
    _play_session(game)
    total = sum(r.points for r in game._current._records)
    assert total > 0
    before = pm.load().arcade_points
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert game.is_done()
    assert pm.load().arcade_points - before == min(100, total // 7)


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = MisinformationScene(pm, PL)
    _play_session(game)
    session = game._current
    session.draw(pygame.Surface((1024, 768)))
    if how == "click":
        session.handle_event(_click(session._button_rects()[1].center))
    else:
        session.handle_event(_key(pygame.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_space_does_not_finish_the_session(pm):
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene

    game = MisinformationScene(pm, PL)
    _play_session(game)
    game._current.handle_event(_key(pygame.K_SPACE))
    assert not game._current.is_done()


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.misinformation.game import MisinformationScene
    from cognitive_data_arcade.games.misinformation.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = MisinformationScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    _play_session(game)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def _records():
    from cognitive_data_arcade.games.misinformation.session import ActRecord

    rows = [(80, 10, 4), (62, 10, 9), (70, 10, 3), (48, 0, 12), (60, 10, 2), (31, 0, 14)]
    return [
        ActRecord(i // 2, ("spreader", "factchecker")[i % 2], pct, bonus, clicks)
        for i, (pct, bonus, clicks) in enumerate(rows)
    ]


def _session():
    from cognitive_data_arcade.games.misinformation.phase_result import PhaseResultScene

    pygame.init()
    return PhaseResultScene(_records())


def test_session_table_has_clicks_and_no_difference_column():
    texts = _texts(_session())
    assert any("Klik" in t for t in texts)
    assert not any("Różnica" in t for t in texts)
    assert "391 / 660 pkt" in texts


def _all_screens():
    spreader = _act(0, "spreader")
    checker = _act(2, "factchecker")
    a = _act(0, "spreader")
    a._end_act()
    b = _act(2, "factchecker")
    b._end_act()
    return [spreader, checker, a.next_scene(), b.next_scene(), _session()]


def test_screens_have_no_gendered_copy():
    for scene in _all_screens():
        for text in _texts(scene):
            for word in ("Zaraziłeś", "zdążyłeś", "zauważyłeś"):
                assert word not in text, text


def test_screen_text_stays_inside():
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    zones = [pygame.Rect(0, 0, 1024, BAR_H), CARD, COLUMN, pygame.Rect(0, 728, 1024, 40)]
    for scene in _all_screens():
        for blit in _traced(scene).blits:
            assert any(z.contains(blit.rect) for z in zones), (blit.text, blit.rect)


@pytest.mark.parametrize("level", ["low", "mid", "high"])
def test_longest_texts_stay_inside(level):
    from cognitive_data_arcade.games.misinformation.phase_result import PhaseResultScene
    from cognitive_data_arcade.games.misinformation.session import ActRecord
    from cognitive_data_arcade.ui.round_bar import COLUMN

    pct = {"low": 10, "mid": 55, "high": 90}[level]
    records = _records()[:5] + [ActRecord(2, "factchecker", pct, 0, 5)]
    pygame.init()
    scene = PhaseResultScene(records)
    for blit in _traced(scene).blits:
        rect = pygame.Rect(blit.rect)
        if rect.x >= COLUMN.x and rect.y >= COLUMN.y:
            assert COLUMN.contains(rect), (blit.text, rect)


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(28, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(28, pm, PL)(), HowToPlayScene)


def test_info_names_enter():
    from cognitive_data_arcade.games.misinformation.info import get_game_info

    assert "Enter" in [k for k, _ in get_game_info(PL).key_bindings]


def test_act_column_rounds_like_the_record():
    scene = _act(0, "factchecker")
    nodes = scene._graph.nodes
    for i, node in enumerate(nodes):
        node.state = "I" if i < 7 else "S"
    frac = 7 / len(nodes)
    texts = _texts(scene)
    assert f"{int(frac * 100)}% sieci" in texts


def test_low_insight_matches_the_head_start():
    from cognitive_data_arcade.games.misinformation.phase_result import insight_for
    from cognitive_data_arcade.games.misinformation.session import ActRecord

    low = insight_for([ActRecord(2, "factchecker", 20, 0, 3)])
    assert "wszystkich" not in low
