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


def test_button_labels_fit_inside_their_buttons():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.social_network.game import SocialNetworkScene

    s = SocialNetworkScene()
    pairs = [
        (s._btn_add_node, "+ Węzeł"),
        (s._btn_add_edge, "- Krawędź"),
        (s._btn_random, "Random"),
        (s._btn_scale_free, "Scale-free"),
        (s._btn_clear, "Wyczyść"),
        (s._btn_hub, "Od huba"),
        (s._btn_periphery, "Od peryferium"),
        (s._btn_step, "Krok"),
        (s._btn_auto, "Auto"),
        (s._btn_reset_spread, "Reset spreadu"),
    ]
    for rect, label in pairs:
        assert s._font_btn.size(label)[0] <= rect.w - 8, label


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
