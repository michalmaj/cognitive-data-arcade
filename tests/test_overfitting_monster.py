from __future__ import annotations

import numpy as np


def test_scenarios_count():
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS

    assert len(SCENARIOS) == 5


def test_generate_data_shape():
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS, generate_data

    for s in SCENARIOS:
        X, y = generate_data(s, seed=42)
        assert X.shape == (s.n_points, 2), f"{s.name_pl}: shape mismatch"
        assert y.shape == (s.n_points,)


def test_generate_data_normalised():
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS, generate_data

    for s in SCENARIOS:
        X, _ = generate_data(s, seed=0)
        assert float(X.min()) >= -1e-6
        assert float(X.max()) <= 1.0 + 1e-6


def test_generate_data_two_classes():
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS, generate_data

    for s in SCENARIOS:
        _, y = generate_data(s, seed=7)
        assert 0 in y and 1 in y, f"{s.name_pl}: both classes must be present"


def test_generate_data_deterministic():
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS, generate_data

    X1, y1 = generate_data(SCENARIOS[0], seed=99)
    X2, y2 = generate_data(SCENARIOS[0], seed=99)
    np.testing.assert_array_equal(X1, X2)


def test_split_data_sizes():
    from cognitive_data_arcade.games.overfitting_monster.classifier import split_data

    X = np.random.default_rng(0).random((80, 2))
    y = np.array([0] * 40 + [1] * 40, dtype=np.int32)
    X_tr, y_tr, X_te, y_te = split_data(X, y, split_pct=70, seed=1)
    assert len(X_tr) + len(X_te) == 80
    assert abs(len(X_tr) - 56) <= 1  # 70% of 80 = 56


def test_split_data_deterministic():
    from cognitive_data_arcade.games.overfitting_monster.classifier import split_data

    X = np.random.default_rng(0).random((60, 2))
    y = np.zeros(60, dtype=np.int32)
    r1 = split_data(X, y, split_pct=70, seed=5)
    r2 = split_data(X, y, split_pct=70, seed=5)
    np.testing.assert_array_equal(r1[0], r2[0])


def test_knn_accuracies_keys():
    from cognitive_data_arcade.games.overfitting_monster.classifier import knn_accuracies

    X_tr = np.array([[0.1, 0.1], [0.2, 0.2], [0.8, 0.8], [0.9, 0.9]])
    y_tr = np.array([0, 0, 1, 1], dtype=np.int32)
    X_te = np.array([[0.15, 0.15], [0.85, 0.85]])
    y_te = np.array([0, 1], dtype=np.int32)
    result = knn_accuracies(X_tr, y_tr, X_te, y_te, k=1)
    assert set(result.keys()) == {"train", "test"}
    assert 0.0 <= result["train"] <= 1.0
    assert 0.0 <= result["test"] <= 1.0


def test_knn_k1_train_perfect():
    from cognitive_data_arcade.games.overfitting_monster.classifier import knn_accuracies

    # k=1: each point is its own nearest neighbour -> always 100% train accuracy
    X_tr = np.array([[0.1, 0.1], [0.5, 0.5], [0.9, 0.9]])
    y_tr = np.array([0, 0, 1], dtype=np.int32)
    X_te = np.array([[0.2, 0.2]])
    y_te = np.array([0], dtype=np.int32)
    result = knn_accuracies(X_tr, y_tr, X_te, y_te, k=1)
    assert result["train"] == 1.0


def test_compute_gap_stars():
    from cognitive_data_arcade.games.overfitting_monster.classifier import compute_gap_stars

    assert compute_gap_stars(0.90, 0.88) == 3  # gap = 2 pp
    assert compute_gap_stars(0.90, 0.80) == 2  # gap = 10 pp
    assert compute_gap_stars(0.95, 0.70) == 1  # gap = 25 pp


def test_compute_round_score():
    from cognitive_data_arcade.games.overfitting_monster.classifier import compute_round_score

    assert compute_round_score(0.85, stars=3) == 85 + 20  # 105
    assert compute_round_score(0.85, stars=2) == 85 + 10  # 95
    assert compute_round_score(0.85, stars=1) == 85 + 0  # 85


def test_slider_initial_value():
    # SliderWidget must not import pygame at module level — import inside function
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.overfitting_monster.widgets import SliderWidget

    rect = pygame.Rect(100, 100, 200, 20)
    s = SliderWidget(rect, min_val=1, max_val=15, value=7)
    assert s.value == 7


def test_slider_clamping():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.overfitting_monster.widgets import SliderWidget

    rect = pygame.Rect(0, 0, 300, 20)
    s = SliderWidget(rect, min_val=50, max_val=80, value=70)
    s.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(150, 10)))
    # Drag far to the right (should clamp to max)
    s.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(500, 10), buttons=(1, 0, 0)))
    assert s.value == 80
    # Drag far to the left (should clamp to min)
    s.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(-100, 10), buttons=(1, 0, 0)))
    assert s.value == 50


def test_click_beside_a_slider_leaves_it_alone():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.overfitting_monster.widgets import SliderWidget

    s = SliderWidget(pygame.Rect(400, 0, 200, 20), min_val=50, max_val=80, value=70)
    s.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(100, 10)))
    s.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(700, 10), buttons=(1, 0, 0)))
    assert s.value == 70


def test_overfitting_monster_scene_instantiates():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.overfitting_monster.game import OverfittingMonsterScene

    scene = OverfittingMonsterScene()
    assert not scene.is_done()
    assert scene.next_scene() is None


def test_polish_diacritics_in_scenarios():
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS

    required = ["ó", "ę", "ą", "ś", "ź", "ż", "ń", "ł", "ć"]
    all_text = " ".join(s.name_pl + s.hint_pl + s.insight_pl for s in SCENARIOS)
    missing = [ch for ch in required if ch not in all_text]
    assert not missing, f"Missing Polish diacritics in scenarios: {missing}"


# ── Batch 5: round bar, finishing, Enter, the result plot (module 4 polish) ──

import pygame as _pg  # noqa: E402
import pytest  # noqa: E402

from cognitive_data_arcade.engine.i18n import PL  # noqa: E402
from cognitive_data_arcade.profile.manager import ProfileManager  # noqa: E402


@pytest.fixture
def pm(tmp_path):
    _pg.init()
    return ProfileManager(tmp_path / "profile.json")


def _key(key: int) -> _pg.event.Event:
    return _pg.event.Event(_pg.KEYDOWN, key=key, mod=0, unicode="")


def _click(pos: tuple[int, int], button: int = 1) -> _pg.event.Event:
    return _pg.event.Event(_pg.MOUSEBUTTONDOWN, button=button, pos=pos)


def _round(idx: int = 0):
    from cognitive_data_arcade.games.overfitting_monster.phase_draw import PhaseDrawScene
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS

    _pg.init()
    order = list(range(len(SCENARIOS)))
    return PhaseDrawScene(SCENARIOS[order[idx]], idx, 7, 0, [], order)


def _play_to_session():
    scene = _round()
    for _ in range(5):
        scene._confirm()
        result = scene.next_scene()
        result._advance()
        scene = result.next_scene()
    return scene


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    return canvas


def _display(X_train, y_train, X_test, y_test, *, k=1, split_pct=70, train=1.0, test=1.0):
    from cognitive_data_arcade.games.overfitting_monster.classifier import (
        compute_gap_stars,
        compute_round_score,
    )
    from cognitive_data_arcade.games.overfitting_monster.phase_round_result import RoundDisplay
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS

    stars = compute_gap_stars(train, test)
    return RoundDisplay(
        scenario=SCENARIOS[0],
        k=k,
        split_pct=split_pct,
        X_train=np.array(X_train, dtype=float),
        y_train=np.array(y_train),
        X_test=np.array(X_test, dtype=float),
        y_test=np.array(y_test),
        train_acc=train,
        test_acc=test,
        stars=stars,
        score=compute_round_score(test, stars),
    )


def _near(surface, color, limit=30):
    """The (x, y) of every pixel within *limit* (RGB distance) of *color*."""
    w, h = surface.get_size()
    out = []
    for yy in range(h):
        for xx in range(w):
            r, g, b = tuple(surface.get_at((xx, yy)))[:3]
            if (r - color[0]) ** 2 + (g - color[1]) ** 2 + (b - color[2]) ** 2 <= limit**2:
                out.append((xx, yy))
    return out


def test_game_starts_in_round_one(pm):
    from cognitive_data_arcade.games.overfitting_monster.game import OverfittingMonsterScene
    from cognitive_data_arcade.games.overfitting_monster.phase_draw import PhaseDrawScene

    game = OverfittingMonsterScene(pm, PL)
    assert isinstance(game._current, PhaseDrawScene)
    assert game._current._round_idx == 0
    assert sorted(game._current._scenario_order) == [0, 1, 2, 3, 4]


def test_start_session_keeps_the_seeded_order():
    from cognitive_data_arcade.games.overfitting_monster.phase_draw import start_session

    _pg.init()
    scene = start_session(123)
    assert scene._session_seed == 123
    assert scene._scenario_order == np.random.default_rng(123).permutation(5).tolist()


def test_replay_starts_round_one_of_a_new_session(pm):
    from cognitive_data_arcade.games.overfitting_monster.phase_draw import PhaseDrawScene

    session = _play_to_session()
    session.draw(_pg.Surface((1024, 768)))
    session.handle_event(_click(session.replay_rect().center))
    nxt = session.next_scene()
    assert isinstance(nxt, PhaseDrawScene)
    assert nxt._round_idx == 0 and nxt._session_score == 0 and nxt._round_results == []


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.games.overfitting_monster.game import OverfittingMonsterScene
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = OverfittingMonsterScene(pm, PL)
    session = _play_to_session()
    game._current = session
    session.draw(_pg.Surface((1024, 768)))
    if how == "click":
        game.handle_event(_click(session.finish_rect().center))
    else:
        game.handle_event(_key(_pg.K_RETURN))
    game.update(0)
    assert game.is_done()
    assert isinstance(game.next_scene(), SessionSummaryScene)


def test_enter_confirms_the_round():
    from cognitive_data_arcade.games.overfitting_monster.phase_round_result import (
        PhaseRoundResultScene,
    )

    scene = _round()
    scene.handle_event(_key(_pg.K_RETURN))
    assert isinstance(scene.next_scene(), PhaseRoundResultScene)


def test_enter_moves_to_the_next_round():
    from cognitive_data_arcade.games.overfitting_monster.phase_draw import PhaseDrawScene

    scene = _round()
    scene._confirm()
    result = scene.next_scene()
    result.handle_event(_key(_pg.K_RETURN))
    assert isinstance(result.next_scene(), PhaseDrawScene)
    assert result.next_scene()._round_idx == 1


def test_one_enter_moves_one_screen(pm):
    from cognitive_data_arcade.games.overfitting_monster.game import OverfittingMonsterScene
    from cognitive_data_arcade.games.overfitting_monster.phase_round_result import (
        PhaseRoundResultScene,
    )

    game = OverfittingMonsterScene(pm, PL)
    game.handle_event(_key(_pg.K_RETURN))
    game.update(0)
    assert isinstance(game._current, PhaseRoundResultScene)
    assert not game._current.is_done()


def test_result_plot_is_not_upside_down():
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.overfitting_monster.phase_round_result import (
        _render_boundary,
    )

    _pg.init()
    d = _display([[0.5, 0.1], [0.5, 0.9]], [0, 1], [[0.5, 0.8]], [1])
    surf = _render_boundary(d)
    ys = [y for _, y in _near(surf, colors.PUZZLE)]
    assert ys, "the class-0 point is not drawn"
    assert sum(ys) / len(ys) < surf.get_height() / 2


def test_result_points_sit_where_the_round_drew_them():
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.overfitting_monster.phase_draw import plot_rect
    from cognitive_data_arcade.games.overfitting_monster.phase_round_result import (
        FIGURE_POS,
        _render_boundary,
    )

    _pg.init()
    d = _display([[0.5, 0.1], [0.5, 0.9]], [0, 1], [[0.5, 0.8]], [1])
    pts = _near(_render_boundary(d), colors.PUZZLE)
    cx = sum(x for x, _ in pts) / len(pts) + FIGURE_POS[0]
    cy = sum(y for _, y in pts) / len(pts) + FIGURE_POS[1]
    plot = plot_rect()
    assert abs(cx - (plot.x + 0.5 * plot.w)) <= 3
    assert abs(cy - (plot.y + 0.1 * plot.h)) <= 3


def test_no_point_is_cut():
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.overfitting_monster.phase_draw import plot_rect
    from cognitive_data_arcade.games.overfitting_monster.widgets import draw_points
    from cognitive_data_arcade.ui.round_bar import CARD

    _pg.init()
    surf = _pg.Surface((1024, 768))
    plot = plot_rect()
    X = np.array([[0.0, 0.0], [1.0, 1.0]])
    draw_points(surf, plot, X, np.array([0, 1]), np.array([False, True]))
    for (x, y), color in (
        ((plot.left, plot.top), colors.PUZZLE),
        ((plot.right, plot.bottom), colors.LAB),
    ):
        assert tuple(surf.get_at((x, y)))[:3] == color
        assert CARD.contains(_pg.Rect(x - 7, y - 7, 14, 14))


@pytest.mark.parametrize(("split", "k"), [(50, 1), (80, 15)])
def test_extreme_values_stay_in_the_column(split, k):
    from cognitive_data_arcade.games.overfitting_monster.phase_round_result import (
        PhaseRoundResultScene,
    )
    from cognitive_data_arcade.ui.round_bar import BAR_H, COLUMN

    scene = _round()
    scene._split_slider._value = split
    scene._k_slider._value = k
    scene._recompute()
    scene._train_acc, scene._test_acc = 1.0, 0.0
    display = _display(
        [[0.2, 0.2], [0.8, 0.8]], [0, 1], [[0.2, 0.3]], [1], k=1, split_pct=split, test=0.0
    )
    result = PhaseRoundResultScene(display, 4, 7, 999, [], list(range(5)))
    for screen in (scene, result):
        for b in _traced(screen).blits:
            x, top, w, _ = b.rect
            if x >= COLUMN.x and top >= BAR_H:
                assert x + w <= COLUMN.right, b.text


def test_stars_are_shapes():
    scene = _round()
    scene._confirm()
    for screen in (scene, scene.next_scene(), _play_to_session()):
        for b in _traced(screen).blits:
            assert "★" not in b.text and "☆" not in b.text and "xx" not in b.text, b.text


def test_click_that_closes_the_hint_does_nothing_else():
    scene = _round()
    scene.draw(_pg.Surface((1024, 768)))
    scene.handle_event(_click((300, 300), button=3))
    assert scene._popup_visible
    scene.handle_event(_click(scene.confirm_rect().center))
    assert not scene._popup_visible
    assert not scene.is_done()


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(19, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(19, pm, PL)(), HowToPlayScene)


def test_hints_name_the_new_colours():
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS

    for sc in SCENARIOS:
        assert "czerwon" not in sc.hint_pl and "niebiesk" not in sc.hint_pl


def test_how_to_play_warns_about_the_gap():
    from cognitive_data_arcade.engine.i18n import EN
    from cognitive_data_arcade.games.overfitting_monster.info import get_game_info

    pl = get_game_info(PL)
    assert any("to znak overfittingu" in line for line in pl.description_lines)
    assert ("Enter", "zatwierdź / dalej") in pl.key_bindings
    assert any(keys == "Enter" for keys, _ in get_game_info(EN).key_bindings)


@pytest.mark.parametrize(
    ("train", "test"), [(0.9, 0.9), (0.95, 0.9), (0.9, 0.85), (0.95, 0.85), (0.95, 0.8), (1.0, 0.7)]
)
def test_verdict_agrees_with_the_stars(train, test):
    from cognitive_data_arcade.games.overfitting_monster.classifier import compute_gap_stars
    from cognitive_data_arcade.games.overfitting_monster.phase_round_result import verdict

    expected = {3: "Model dobrze generalizuje", 2: "Lekki overfitting", 1: "Poważny overfitting"}
    assert verdict(train, test)[0] == expected[compute_gap_stars(train, test)]
