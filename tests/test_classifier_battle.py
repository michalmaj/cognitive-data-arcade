from __future__ import annotations


def test_scenarios_count():
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS

    assert len(SCENARIOS) == 5


def test_generate_data_shape():
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data

    s = SCENARIOS[0]
    X, y = generate_data(s, seed=42)
    assert X.shape == (s.n_points, 2)
    assert y.shape == (s.n_points,)


def test_generate_data_normalised():
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data

    for s in SCENARIOS:
        X, y = generate_data(s, seed=0)
        assert float(X.min()) >= -1e-6
        assert float(X.max()) <= 1.0 + 1e-6


def test_generate_data_deterministic():
    import numpy as np

    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data

    X1, y1 = generate_data(SCENARIOS[2], seed=99)
    X2, y2 = generate_data(SCENARIOS[2], seed=99)
    np.testing.assert_array_equal(X1, X2)


def test_generate_data_two_classes():
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data

    for s in SCENARIOS:
        _, y = generate_data(s, seed=7)
        assert 0 in y and 1 in y, f"{s.name_pl}: both classes must be present"


def test_player_accuracy_range():
    from cognitive_data_arcade.games.classifier_battle.classifier import player_accuracy
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data

    X, y = generate_data(SCENARIOS[0], seed=1)
    # vertical line at x=0.5 in normalised space, spanning full height
    polyline = [(0.5, 0.0), (0.5, 1.0)]
    acc = player_accuracy(polyline, X, y)
    assert 0.0 <= acc <= 1.0


def test_player_accuracy_perfect_blobs():
    from cognitive_data_arcade.games.classifier_battle.classifier import player_accuracy
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data

    # blobs: class 0 centred at (0.25, 0.5), class 1 at (0.75, 0.5)
    # a vertical line at x=0.5 should separate them well
    X, y = generate_data(SCENARIOS[0], seed=42)
    polyline = [(0.5, 0.0), (0.5, 1.0)]
    acc = player_accuracy(polyline, X, y)
    assert acc >= 0.80, f"Expected >= 0.80 for clean blobs, got {acc:.2f}"


def test_classifier_accuracies_keys():
    from cognitive_data_arcade.games.classifier_battle.classifier import classifier_accuracies
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data

    X, y = generate_data(SCENARIOS[0], seed=0)
    accs = classifier_accuracies(X, y, seed=0)
    assert set(accs.keys()) == {"liniowy", "knn", "drzewo"}


def test_classifier_accuracies_range():
    from cognitive_data_arcade.games.classifier_battle.classifier import classifier_accuracies
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data

    X, y = generate_data(SCENARIOS[0], seed=0)
    accs = classifier_accuracies(X, y, seed=0)
    for name, acc in accs.items():
        assert 0.0 <= acc <= 1.0, f"{name}: {acc}"


def test_compute_round_score_no_bonus():
    from cognitive_data_arcade.games.classifier_battle.classifier import compute_round_score

    # player at 60%, classifiers all at 80% -> no bonus
    accs = {"liniowy": 0.80, "knn": 0.80, "drzewo": 0.80}
    score = compute_round_score(0.60, accs)
    assert score == 60


def test_compute_round_score_beat_linear():
    from cognitive_data_arcade.games.classifier_battle.classifier import compute_round_score

    # player at 85%, linear at 75%, knn at 90%
    accs = {"liniowy": 0.75, "knn": 0.90, "drzewo": 0.80}
    score = compute_round_score(0.85, accs)
    assert score == 85 + 15  # beat linear only


def test_compute_round_score_beat_knn():
    from cognitive_data_arcade.games.classifier_battle.classifier import compute_round_score

    # player at 95%, all classifiers at 80%
    accs = {"liniowy": 0.80, "knn": 0.80, "drzewo": 0.80}
    score = compute_round_score(0.95, accs)
    assert score == 95 + 15 + 20  # beat both


def test_draw_canvas_smoke():
    import pygame

    pygame.init()
    pygame.display.set_mode((1, 1))
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data
    from cognitive_data_arcade.games.classifier_battle.widgets import DrawCanvas

    canvas = DrawCanvas(pygame.Rect(0, 0, 750, 600))
    X, y = generate_data(SCENARIOS[0], seed=0)
    canvas.load_data(X, y)
    surf = pygame.Surface((750, 600))
    canvas.draw(surf)
    assert not canvas.is_valid()  # no polyline yet
    pygame.quit()


def test_classifier_battle_scene_smoke(tmp_path):
    import pygame

    pygame.init()
    pygame.display.set_mode((1024, 720))
    from cognitive_data_arcade.games.classifier_battle.game import ClassifierBattleScene

    s = ClassifierBattleScene()
    surf = pygame.Surface((1024, 720))
    s.draw(surf)
    assert not s.is_done()
    pygame.quit()


def test_get_game_info_pl():
    import pygame

    pygame.init()
    pygame.display.set_mode((1, 1))
    from cognitive_data_arcade.engine.i18n import get_strings
    from cognitive_data_arcade.engine.pause import GameInfo
    from cognitive_data_arcade.games.classifier_battle.info import get_game_info

    strings = get_strings("pl")
    info = get_game_info(strings)
    assert isinstance(info, GameInfo)
    assert info.title == "Classifier Battle"
    assert len(info.description_lines) >= 2
    pygame.quit()


def test_lesson_18_content():
    from cognitive_data_arcade.lessons.lesson_18 import CONTENT

    for lang in ("pl", "en"):
        assert lang in CONTENT
        for key in ("theory", "notes", "tasks"):
            assert key in CONTENT[lang]
            assert len(CONTENT[lang][key]) >= 2


def test_lesson_18_in_menu():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [num for num, _ in _LESSONS]
    assert 18 in nums, "Lesson 18 must be in _LESSONS"


def test_lesson_18_name_in_menu():
    from cognitive_data_arcade.ui.menu import _LESSONS

    name = next((n for num, n in _LESSONS if num == 18), None)
    assert name == "Classifier Battle"


def test_game_factory_for_18_returns_callable(tmp_path):
    import pygame

    pygame.init()
    pygame.display.set_mode((1024, 720))
    from cognitive_data_arcade.engine.i18n import get_strings
    from cognitive_data_arcade.profile.manager import ProfileManager
    from cognitive_data_arcade.ui.menu import LessonMenuScene

    strings = get_strings("pl")
    pm = ProfileManager(tmp_path / "profile.json")
    scene = LessonMenuScene(pm, strings)
    factory = scene._game_factory_for(18)
    assert callable(factory), "_game_factory_for(18) must return a callable"
    pygame.quit()


# ── Batch 5: round bar, finishing, Enter, the canvas inset (module 4 polish) ──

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


def _full_line(canvas) -> list[tuple[int, int]]:
    r = canvas.plot_rect
    return [(r.centerx, r.y + i * r.h // 20) for i in range(21)]


def _round(idx: int = 0):
    from cognitive_data_arcade.games.classifier_battle.phase_draw import PhaseDrawScene
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS

    return PhaseDrawScene(SCENARIOS[idx], idx, 7, 0, [])


def _play_to_session(pm):
    scene = _round()
    for _ in range(5):
        scene._canvas._polyline = _full_line(scene._canvas)
        scene._confirm()
        result = scene.next_scene()
        result._advance()
        scene = result.next_scene()
    scene._pm, scene._strings = pm, PL
    return scene


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas

    canvas = TracingCanvas(CANVAS_SIZE)
    scene.draw(canvas)
    return canvas


def test_game_starts_in_round_one(pm):
    from cognitive_data_arcade.games.classifier_battle.game import ClassifierBattleScene
    from cognitive_data_arcade.games.classifier_battle.phase_draw import PhaseDrawScene

    game = ClassifierBattleScene(pm, PL)
    assert isinstance(game._current, PhaseDrawScene)
    assert game._current._round_idx == 0


def test_replay_starts_round_one_of_a_new_session(pm):
    from cognitive_data_arcade.games.classifier_battle.phase_draw import PhaseDrawScene

    session = _play_to_session(pm)
    session.draw(_pg.Surface((1024, 768)))
    session.handle_event(_click(session.replay_rect().center))
    nxt = session.next_scene()
    assert isinstance(nxt, PhaseDrawScene)
    assert nxt._round_idx == 0 and nxt._session_score == 0 and nxt._round_results == []


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    session = _play_to_session(pm)
    session.draw(_pg.Surface((1024, 768)))
    if how == "click":
        session.handle_event(_click(session.finish_rect().center))
    else:
        session.handle_event(_key(_pg.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_enter_confirms_only_a_valid_line(pm):
    from cognitive_data_arcade.games.classifier_battle.phase_round_result import (
        PhaseRoundResultScene,
    )

    scene = _round()
    scene.handle_event(_key(_pg.K_RETURN))
    assert not scene.is_done()
    scene._canvas._polyline = _full_line(scene._canvas)
    scene.handle_event(_key(_pg.K_RETURN))
    assert isinstance(scene.next_scene(), PhaseRoundResultScene)


def test_enter_moves_to_the_next_round(pm):
    from cognitive_data_arcade.games.classifier_battle.phase_draw import PhaseDrawScene

    scene = _round()
    scene._canvas._polyline = _full_line(scene._canvas)
    scene._confirm()
    result = scene.next_scene()
    result.handle_event(_key(_pg.K_RETURN))
    assert isinstance(result.next_scene(), PhaseDrawScene)
    assert result.next_scene()._round_idx == 1


def test_one_enter_moves_one_screen(pm):
    from cognitive_data_arcade.games.classifier_battle.game import ClassifierBattleScene
    from cognitive_data_arcade.games.classifier_battle.phase_round_result import (
        PhaseRoundResultScene,
    )

    game = ClassifierBattleScene(pm, PL)
    game._current._canvas._polyline = _full_line(game._current._canvas)
    game.handle_event(_key(_pg.K_RETURN))
    game.update(0)
    assert isinstance(game._current, PhaseRoundResultScene)
    assert not game._current.is_done()


def test_no_point_is_cut():
    import numpy as np

    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.classifier_battle.widgets import DrawCanvas
    from cognitive_data_arcade.ui.round_bar import CARD

    _pg.init()
    canvas = DrawCanvas(CARD)
    canvas.load_data(np.array([[0.0, 0.0], [1.0, 1.0]]), np.array([0, 1]))
    surf = _pg.Surface((1024, 768))
    canvas.draw(surf)
    r = canvas.plot_rect
    for (x, y), color in (((r.left, r.top), colors.PUZZLE), ((r.right, r.bottom), colors.LAB)):
        assert tuple(surf.get_at((x, y)))[:3] == color
        assert canvas.rect.contains(_pg.Rect(x - 7, y - 7, 14, 14))


def test_line_is_judged_where_it_is_drawn():
    from cognitive_data_arcade.games.classifier_battle.widgets import DrawCanvas
    from cognitive_data_arcade.ui.round_bar import CARD

    canvas = DrawCanvas(CARD)
    canvas._polyline = _full_line(canvas)
    xs = [x for x, _ in canvas.polyline_normalised]
    assert all(abs(x - 0.5) <= 0.01 for x in xs)


def test_click_that_closes_the_hint_does_nothing_else(pm):
    scene = _round()
    scene._canvas._polyline = _full_line(scene._canvas)
    scene.draw(_pg.Surface((1024, 768)))
    scene.handle_event(_click((300, 300), button=3))
    assert scene._popup_visible
    scene.handle_event(_click(scene.confirm_rect().center))
    assert not scene._popup_visible
    assert not scene.is_done()


def test_extreme_values_stay_in_the_column(pm):
    from cognitive_data_arcade.games.classifier_battle.phase_round_result import (
        PhaseRoundResultScene,
        RoundDisplay,
    )
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS, generate_data
    from cognitive_data_arcade.ui.round_bar import BAR_H, COLUMN
    from tools.gallery import _patched

    X, y = generate_data(SCENARIOS[1], 7)
    display = RoundDisplay(
        scenario=SCENARIOS[1],
        player_acc=1.0,
        clf_accs={"liniowy": 1.0, "knn": 1.0, "drzewo": 1.0},
        score=150,
        polyline_norm=[(0.5, 0.0), (0.5, 1.0)],
        X=X,
        y=y,
    )
    with _patched():
        canvas = _traced(PhaseRoundResultScene(display, 4, 7, 600, []))
    for b in canvas.blits:
        x, top, w, _ = b.rect
        if x >= COLUMN.x and top >= BAR_H:
            assert x + w <= COLUMN.right, b.text


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(18, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(18, pm, PL)(), HowToPlayScene)


def test_hints_name_the_new_colours():
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS

    for sc in SCENARIOS:
        assert "czerwon" not in sc.hint_pl and "niebiesk" not in sc.hint_pl


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.classifier_battle.game import ClassifierBattleScene
    from cognitive_data_arcade.games.classifier_battle.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = ClassifierBattleScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    game._current = _play_to_session(pm)
    wrapper.handle_event(_key(_pg.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)



def test_session_table_never_shows_minus_zero():
    from cognitive_data_arcade.games.classifier_battle.phase_session_result import (
        PhaseSessionResultScene,
    )

    _pg.init()
    tie = {"liniowy": 0.5, "knn": 0.6000000000000001, "drzewo": 0.55}
    rows = [
        {"round_idx": 0, "scenario_name": "A", "player_acc": 0.6, "clf_accs": tie, "score": 60},
        {"round_idx": 1, "scenario_name": "B", "player_acc": 0.65, "clf_accs": tie, "score": 65},
        {"round_idx": 2, "scenario_name": "C", "player_acc": 0.55, "clf_accs": tie, "score": 55},
    ]
    diffs = [row[4] for row in PhaseSessionResultScene(180, rows)._rows()]
    assert diffs == ["0%", "+5%", "−5%"]


def test_line_stays_inside_the_plot():
    from cognitive_data_arcade.games.classifier_battle.widgets import DrawCanvas
    from cognitive_data_arcade.ui.round_bar import CARD

    _pg.init()
    canvas = DrawCanvas(CARD)
    r = canvas.plot_rect
    canvas.handle_event(_click((r.centerx, r.centery)))
    for pos in ((r.centerx, 5), (2000, 900), (-50, r.centery)):
        canvas.handle_event(_pg.event.Event(_pg.MOUSEMOTION, pos=pos, buttons=(1, 0, 0)))
    for x, y in canvas.polyline:
        assert r.left <= x <= r.right and r.top <= y <= r.bottom, (x, y)
