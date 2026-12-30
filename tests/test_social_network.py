from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def test_generate_random_node_count():
    from cognitive_data_arcade.games.social_network.graph import generate_random

    g = generate_random(15, 0.3, 0, 512)
    assert len(g.nodes) == 15


def test_generate_scale_free_node_count():
    from cognitive_data_arcade.games.social_network.graph import generate_scale_free

    g = generate_scale_free(15, 2, 512, 512)
    assert len(g.nodes) == 15


def test_generate_scale_free_min_edges():
    from cognitive_data_arcade.games.social_network.graph import generate_scale_free

    n, m = 10, 2
    g = generate_scale_free(n, m, 512, 512)
    assert len(g.edges) >= (n - m) * m


def test_sir_step_infection_spreads():
    from cognitive_data_arcade.games.social_network.graph import Graph, Node, sir_step

    nodes = [Node(x=0, y=0, state="I"), Node(x=1, y=0, state="S")]
    g = Graph(nodes=nodes, edges=[(0, 1)])
    g2 = sir_step(g, p_infect=1.0, p_recover=0.0)
    assert g2.nodes[1].state == "I"


def test_sir_step_recovery():
    from cognitive_data_arcade.games.social_network.graph import Graph, Node, sir_step

    nodes = [Node(x=0, y=0, state="I")]
    g = Graph(nodes=nodes, edges=[])
    g2 = sir_step(g, p_infect=0.0, p_recover=1.0)
    assert g2.nodes[0].state == "R"


def test_sir_step_pure():
    from cognitive_data_arcade.games.social_network.graph import Graph, Node, sir_step

    nodes = [Node(x=0, y=0, state="I"), Node(x=1, y=0, state="S")]
    g = Graph(nodes=nodes, edges=[(0, 1)])
    original_states = [n.state for n in g.nodes]
    _ = sir_step(g, p_infect=1.0, p_recover=0.0)
    assert [n.state for n in g.nodes] == original_states


def test_hub_node_max_degree():
    from cognitive_data_arcade.games.social_network.graph import Graph, Node, hub_node_index

    nodes = [Node(x=0, y=0, degree=1), Node(x=1, y=0, degree=4), Node(x=2, y=0, degree=2)]
    g = Graph(nodes=nodes, edges=[])
    assert hub_node_index(g) == 1


def test_game_scene_instantiates():
    from cognitive_data_arcade.games.social_network.game import SocialNetworkScene

    scene = SocialNetworkScene()
    assert scene is not None


def test_game_renders():
    import pygame

    from cognitive_data_arcade.games.social_network.game import SocialNetworkScene

    pygame.display.init()
    surface = pygame.Surface((1024, 720))
    scene = SocialNetworkScene()
    scene.draw(surface)  # must not raise


def test_add_node_limit():
    import pygame

    from cognitive_data_arcade.games.social_network.game import SocialNetworkScene

    scene = SocialNetworkScene()
    # default mode is "add_node"; fire 35 clicks inside left panel area
    for i in range(35):
        x = 50 + (i % 10) * 30
        y = 100 + (i // 10) * 30
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (x, y)})
        scene.handle_event(event)
    assert len(scene._left.nodes) <= 30


def test_add_edge_no_duplicate():
    import pygame

    from cognitive_data_arcade.games.social_network.game import SocialNetworkScene

    scene = SocialNetworkScene()
    # Add 2 nodes at known positions
    e1 = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (100, 150)})
    e2 = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (200, 150)})
    scene.handle_event(e1)
    scene.handle_event(e2)
    assert len(scene._left.nodes) == 2
    # Switch to add_edge mode directly (white-box)
    scene._mode = "add_edge"
    # Try to create the same edge twice
    for _ in range(2):
        scene.handle_event(e1)  # select node 0
        scene.handle_event(e2)  # select node 1 -> create/attempt edge
    assert len(scene._left.edges) == 1


def test_menu_has_lesson_27():
    from cognitive_data_arcade.ui.menu import _LESSONS

    lesson_nums = [num for num, _ in _LESSONS]
    assert 27 in lesson_nums


def test_sir_step_with_rng_is_reproducible_and_leaves_global_random_alone():
    import random

    from cognitive_data_arcade.games.social_network.graph import generate_scale_free, sir_step

    random.seed(3)
    g = generate_scale_free(20, 2, panel_x=0, panel_w=500)
    g.nodes[0].state = "I"
    before = random.getstate()
    a = sir_step(g, 0.5, 0.2, rng=random.Random(5))
    b = sir_step(g, 0.5, 0.2, rng=random.Random(5))
    assert [n.state for n in a.nodes] == [n.state for n in b.nodes]
    assert random.getstate() == before


def _net_graph():
    from cognitive_data_arcade.games.social_network.graph import Graph, Node

    nodes = [Node(100, 100, "S"), Node(200, 100, "I"), Node(300, 100, "R")]
    return Graph(nodes=nodes, edges=[(0, 1), (1, 2)])


def test_recovered_nodes_are_rings_and_infected_dots(monkeypatch):
    import pygame

    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.social_network import net_view

    calls = []
    real = pygame.draw.circle

    def spy(surface, color, center, radius, width=0, *args, **kwargs):
        calls.append((tuple(color)[:3], width))
        return real(surface, color, center, radius, width, *args, **kwargs)

    monkeypatch.setattr(net_view.pygame.draw, "circle", spy)
    net_view.draw_network(pygame.Surface((400, 200)), _net_graph())
    assert (tuple(colors.ERROR)[:3], 0) in calls
    assert (tuple(colors.DONE)[:3], 3) in calls
    assert all(w != 0 for c, w in calls if c == tuple(colors.DONE)[:3])


def test_node_at_uses_the_offset():
    from cognitive_data_arcade.games.social_network import net_view

    g = _net_graph()
    assert net_view.node_at(g, (200, 100)) == 1
    assert net_view.node_at(g, (250, 150), offset=(50, 50)) == 1
    assert net_view.node_at(g, (200, 100), offset=(50, 50)) is None


def test_legend_names_the_three_states():
    from cognitive_data_arcade.games.social_network import net_view
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        net_view.draw_sir_legend(canvas, (24, 700), r_label="sprostowany")
    texts = [b.text for b in canvas.blits]
    assert texts == ["S podatny", "I zarażony", "R sprostowany"]


# --- the lab look (batch 7) ----------------------------------------------------------


def _pm(tmp_path):
    import pygame

    from cognitive_data_arcade.profile.manager import ProfileManager

    pygame.init()
    return ProfileManager(tmp_path / "profile.json")


def _click(pos, button=1):
    import pygame

    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos)


def _key(key):
    import pygame

    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    return canvas


def _texts(scene):
    return [b.text for b in _traced(scene).blits]


def _scene():
    import pygame

    from cognitive_data_arcade.games.social_network.game import SocialNetworkScene

    pygame.init()
    return SocialNetworkScene()


def _built():
    from tools.gallery import _sn_built

    return _sn_built()


def test_click_in_the_left_network_area_adds_a_node():
    from cognitive_data_arcade.games.social_network.game import LEFT_CARD, net_area

    s = _scene()
    s.handle_event(_click(net_area(LEFT_CARD).center))
    assert len(s._left.nodes) == 1


def test_click_outside_it_adds_none():
    from cognitive_data_arcade.games.social_network.game import RIGHT_CARD, TOOLS

    s = _scene()
    s.handle_event(_click(RIGHT_CARD.center))
    s.handle_event(_click((TOOLS.right - 8, TOOLS.bottom - 8)))
    assert s._left.nodes == []


def test_mode_switch_selects_edge_mode():
    s = _scene()
    s._add_node(150.0, 200.0)
    s._add_node(300.0, 200.0)
    s.handle_event(_click(s._seg_edge.center))
    assert s._mode == "add_edge"
    s.handle_event(_click((150, 200)))
    s.handle_event(_click((300, 200)))
    assert s._left.edges == [(0, 1)]


import pytest  # noqa: E402


@pytest.mark.parametrize(
    ("button", "label"), [("random", "sieć losowa"), ("scale", "sieć bezskalowa")]
)
def test_generators_build_a_comparison_network_with_the_same_size(button, label):
    s = _scene()
    for x in (150, 250, 350):
        s._add_node(float(x), 200.0)
    rect = s._btn_random if button == "random" else s._btn_scale_free
    s.handle_event(_click(rect.center))
    assert s._right is not None and len(s._right.nodes) == 3
    assert label in _texts(s)


def test_epidemic_tools_follow_the_state():
    s = _built()
    s.handle_event(_click(s._btn_step.center))
    assert s._step_count == 0
    s.handle_event(_click(s._btn_hub.center))
    assert s._state == "spread"
    s.handle_event(_click(s._btn_step.center))
    assert s._step_count == 1
    right_before = s._right
    s.handle_event(_click(s._btn_random.center))
    assert s._right is right_before


@pytest.mark.parametrize("how", ["key", "click"])
def test_finish_opens_the_summary_panel(how):
    import pygame

    from cognitive_data_arcade.ui.phase_bar import _finish_rect

    s = _built()
    if how == "key":
        s.handle_event(_key(pygame.K_q))
    else:
        s.handle_event(_click(_finish_rect().center))
    assert s._show_summary
    texts = " | ".join(_texts(s))
    for part in ("Czas sesji", "Kroki SIR", "Maks. zarażonych (Twoja sieć)"):
        assert part in texts


def test_summary_then_a_key_opens_the_session_summary(tmp_path):
    import pygame

    from cognitive_data_arcade.engine.i18n import PL
    from cognitive_data_arcade.games.social_network.game import SocialNetworkScene
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    pm = _pm(tmp_path)
    s = SocialNetworkScene(pm, PL)
    s.handle_event(_key(pygame.K_q))
    s.handle_event(_key(pygame.K_SPACE))
    assert s.is_done()
    assert isinstance(s.next_scene(), SessionSummaryScene)


def test_no_english_labels():
    from tools.gallery import _sn_built

    s = _sn_built()
    epidemic = _sn_built()
    epidemic._start_spread(True)
    epidemic._do_sir_step()
    for scene in (s, epidemic):
        for text in _texts(scene):
            for word in ("Random", "Scale-free", "p_infect", "RANDOM", "SCALE"):
                assert word not in text, text


def test_screen_text_stays_inside():
    import pygame

    from cognitive_data_arcade.games.social_network.game import LEFT_CARD, RIGHT_CARD, TOOLS
    from cognitive_data_arcade.ui.phase_bar import BAR_H

    zones = [pygame.Rect(0, 0, 1024, BAR_H), LEFT_CARD, RIGHT_CARD, TOOLS,
             pygame.Rect(0, 728, 1024, 40)]  # fmt: skip
    for scene in (_scene(), _built()):
        for blit in _traced(scene).blits:
            assert any(z.contains(blit.rect) for z in zones), (blit.text, blit.rect)


def test_lesson_27_task_names_the_new_buttons():
    from cognitive_data_arcade.lessons.lesson_27 import CONTENT

    tasks = " ".join(CONTENT["pl"]["tasks"])
    assert "Wygeneruj sieć losową i bezskalową" in tasks
    assert "Random i Scale-free" not in tasks


def test_build_tools_are_disabled_during_the_epidemic(monkeypatch):
    from cognitive_data_arcade.games.social_network import game as sn

    s = _built()
    assert "kliknij w sieci, aby dodać węzeł" in _texts(s)
    s.handle_event(_click(s._btn_hub.center))
    calls = []
    monkeypatch.setattr(sn, "draw_segmented", lambda *a, **k: calls.append(k))
    texts = _texts(s)
    assert "kliknij w sieci, aby dodać węzeł" not in texts
    assert calls == [{"enabled": False}]


def test_summary_maximum_covers_the_whole_session():
    s = _built()
    s.handle_event(_click(s._btn_hub.center))
    for _ in range(3):
        s.handle_event(_click(s._btn_step.center))
    peak = s._max_i_left
    assert peak > 0
    s.handle_event(_click(s._btn_reset_spread.center))
    assert f"Maks. zarażonych (Twoja sieć): {peak:.0f}%" in s._summary_lines()
