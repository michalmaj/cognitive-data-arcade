import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def test_diversity_uniform():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        diversity,
        uniform_profile,
    )

    p = uniform_profile()
    assert abs(diversity(p) - 0.8) < 0.01


def test_diversity_single_category():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        CATEGORIES,
        diversity,
    )

    p = {cat: 0.0 for cat in CATEGORIES}
    p["SPORT"] = 1.0
    assert diversity(p) == 0.0


def test_profile_from_clicks_normalises():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        CATEGORIES,
        profile_from_clicks,
    )

    clicks = {cat: 0 for cat in CATEGORIES}
    clicks["SPORT"] = 8
    clicks["NAUKA"] = 2
    p = profile_from_clicks(clicks)
    assert abs(p["SPORT"] - 0.8) < 0.01
    assert abs(sum(p.values()) - 1.0) < 1e-9


def test_profile_from_clicks_empty_returns_uniform():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        CATEGORIES,
        profile_from_clicks,
        uniform_profile,
    )

    clicks = {cat: 0 for cat in CATEGORIES}
    p = profile_from_clicks(clicks)
    u = uniform_profile()
    for cat in CATEGORIES:
        assert abs(p[cat] - u[cat]) < 1e-9


def test_curated_profile_counts_slots():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        curated_profile,
    )

    slots = ["SPORT", "SPORT", "SPORT", "NAUKA", "POLITYKA", "MUZYKA"]
    p = curated_profile(slots)
    assert abs(p["SPORT"] - 0.5) < 0.01
    assert abs(sum(p.values()) - 1.0) < 1e-9


def test_generate_slots_dominated_by_heavy_category():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        CATEGORIES,
        generate_slots,
    )

    profile = {cat: 0.0 for cat in CATEGORIES}
    profile["SPORT"] = 1.0
    slots = generate_slots(profile, n=6, seed=42)
    assert all(s == "SPORT" for s in slots)


def test_game_state_defaults():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        CATEGORIES,
        GameState,
    )

    gs = GameState()
    assert set(gs.bubble.keys()) == set(CATEGORIES)
    assert abs(sum(gs.bubble.values()) - 1.0) < 1e-9
    assert gs.score_curator == 0
    assert gs.score_algo == 0
    assert gs.diversity_act1 == 0.0
    assert gs.diversity_act2 == 0.0
    assert gs.diversity_act3 == 0.0
    assert gs.algo_clicked_cats == []


def test_engagement_values():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        CATEGORIES,
        ENGAGEMENT,
    )

    assert all(cat in ENGAGEMENT for cat in CATEGORIES)
    assert ENGAGEMENT["SPORT"] == max(ENGAGEMENT.values())


def test_phase_user_click_increments_category():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_user import PhaseUserScene

    scene = PhaseUserScene(GameState())
    # click on first bar (SPORT row y=120..189)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(512, 155)))
    assert scene._clicks["SPORT"] == 1
    pygame.quit()


def test_phase_user_timer_expires_with_enough_clicks():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_user import (
        DONE_MIN_CLICKS,
        PhaseUserScene,
    )

    scene = PhaseUserScene(GameState())
    for _ in range(DONE_MIN_CLICKS):
        scene._clicks["SPORT"] += 1
    scene.update(35_000.0)  # 35s > 30s limit
    assert scene.is_done()
    assert scene.next_scene() is not None
    pygame.quit()


def test_phase_user_timer_extends_when_too_few_clicks():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_user import PhaseUserScene

    scene = PhaseUserScene(GameState())
    # no clicks, advance past 30s — should NOT be done (extends timer)
    scene.update(31_000.0)
    assert not scene.is_done()
    pygame.quit()


def test_act_result_space_advances():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_act_result import (
        PhaseActResultScene,
    )
    from cognitive_data_arcade.games.recommendation_bubble.phase_curator import (
        PhaseCuratorScene,
    )

    scene = PhaseActResultScene(GameState(), 1)
    assert not scene.is_done()
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), PhaseCuratorScene)
    pygame.quit()


def test_act_result_algo_next():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_act_result import (
        PhaseActResultScene,
    )
    from cognitive_data_arcade.games.recommendation_bubble.phase_algo import PhaseAlgoScene

    scene = PhaseActResultScene(GameState(), 2)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0))
    assert isinstance(scene.next_scene(), PhaseAlgoScene)
    pygame.quit()


def test_phase_curator_swap_decrements_counter():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_curator import PhaseCuratorScene

    scene = PhaseCuratorScene(GameState())
    initial_swaps = scene._swaps_left
    scene._selected_slot = 0
    scene._do_swap("NAUKA")
    assert scene._swaps_left == initial_swaps - 1
    pygame.quit()


def test_phase_curator_no_swap_when_exhausted():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_curator import PhaseCuratorScene

    scene = PhaseCuratorScene(GameState())
    scene._swaps_left = 0
    scene._selected_slot = 0
    original = scene._slots[0]
    scene._do_swap("NAUKA")
    assert scene._slots[0] == original
    pygame.quit()


def test_phase_curator_score_stored_in_state():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_curator import PhaseCuratorScene

    scene = PhaseCuratorScene(GameState())
    scene.update(50_000.0)  # 50s > 45s limit
    assert scene.is_done()
    assert scene._state.score_curator >= 0
    pygame.quit()


def test_phase_algo_click_adds_engagement():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import ENGAGEMENT, GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_algo import PhaseAlgoScene

    scene = PhaseAlgoScene(GameState())
    # force first tile to SPORT for deterministic test
    scene._displayed[0] = "SPORT"
    rect = scene._tile_rect(0)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert scene._score == ENGAGEMENT["SPORT"]
    pygame.quit()


def test_phase_algo_tile_replaced_after_click():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_algo import PhaseAlgoScene

    scene = PhaseAlgoScene(GameState())
    rect = scene._tile_rect(0)
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert len(scene._displayed) == 6
    pygame.quit()


def test_phase_algo_score_stored_after_timeout():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_algo import PhaseAlgoScene

    scene = PhaseAlgoScene(GameState())
    scene.update(35_000.0)
    assert scene.is_done()
    assert scene._state.score_algo == scene._score
    pygame.quit()


def test_phase_result_stars_formula():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_result import PhaseResultScene

    gs = GameState()
    gs.score_curator = 70
    assert PhaseResultScene(gs)._stars == 3
    gs2 = GameState()
    gs2.score_curator = 50
    assert PhaseResultScene(gs2)._stars == 2
    gs3 = GameState()
    gs3.score_curator = 20
    assert PhaseResultScene(gs3)._stars == 1
    pygame.quit()


def test_phase_result_renders():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState
    from cognitive_data_arcade.games.recommendation_bubble.phase_result import PhaseResultScene

    scene = PhaseResultScene(GameState())
    surface = pygame.Surface((1024, 720))
    scene.draw(surface)
    pygame.quit()


def test_game_scene_instantiates():
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene

    scene = RecommendationBubbleScene()
    assert scene is not None
    pygame.quit()


def test_game_renders_3_frames():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene

    scene = RecommendationBubbleScene()
    for _ in range(3):
        scene.update(16.0)
        scene.draw(surface)
    pygame.quit()


def test_lesson_29_structure():
    from cognitive_data_arcade.lessons.lesson_29 import CONTENT

    for lang in ("pl", "en"):
        assert len(CONTENT[lang]["theory"]) >= 4
        assert len(CONTENT[lang]["notes"]) >= 2
        assert len(CONTENT[lang]["tasks"]) == 3


def test_menu_has_lesson_29():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [n for n, _ in _LESSONS]
    assert 29 in nums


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


def _state():
    from cognitive_data_arcade.games.recommendation_bubble.game_state import GameState

    pygame.init()
    return GameState()


def _user(clicks: int = 0):
    from cognitive_data_arcade.games.recommendation_bubble.phase_user import PhaseUserScene

    scene = PhaseUserScene(_state())
    scene._clicks["SPORT"] = clicks
    return scene


def _curator():
    from cognitive_data_arcade.games.recommendation_bubble.phase_curator import (
        PhaseCuratorScene,
    )

    return PhaseCuratorScene(_state())


def _algo():
    from cognitive_data_arcade.games.recommendation_bubble.phase_algo import PhaseAlgoScene

    return PhaseAlgoScene(_state())


def test_done_needs_five_clicks_in_act_one():
    scene = _user(4)
    scene.handle_event(_click(scene._done_rect().center))
    assert not scene.is_done()
    scene._clicks["NAUKA"] = 1
    scene.handle_event(_click(scene._done_rect().center))
    assert scene.is_done()


def test_done_shows_only_after_five_clicks():
    assert "Gotowe" not in _texts(_user(4))
    assert "Gotowe" in _texts(_user(5))


def test_done_ends_the_curator_act_at_once():
    scene = _curator()
    assert "Gotowe" in _texts(scene)
    scene.handle_event(_click(scene._done_rect().center))
    assert scene.is_done()


def test_algorithm_act_has_no_done_button():
    assert "Gotowe" not in _texts(_algo())


def test_act_results_lead_through_the_acts():
    from cognitive_data_arcade.games.recommendation_bubble.phase_act_result import (
        PhaseActResultScene,
    )
    from cognitive_data_arcade.games.recommendation_bubble.phase_algo import PhaseAlgoScene
    from cognitive_data_arcade.games.recommendation_bubble.phase_curator import (
        PhaseCuratorScene,
    )
    from cognitive_data_arcade.games.recommendation_bubble.phase_result import PhaseResultScene

    scene = _user(5)
    for act, following in ((1, PhaseCuratorScene), (2, PhaseAlgoScene), (3, PhaseResultScene)):
        scene._finalise()
        result = scene.next_scene()
        assert isinstance(result, PhaseActResultScene)
        assert result._act == act
        result.handle_event(_key(pygame.K_RETURN))
        scene = result.next_scene()
        assert isinstance(scene, following)


def test_game_starts_in_act_one():
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene
    from cognitive_data_arcade.games.recommendation_bubble.phase_user import PhaseUserScene

    pygame.init()
    game = RecommendationBubbleScene()
    assert isinstance(game._current, PhaseUserScene)


def test_one_enter_moves_one_screen():
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene
    from cognitive_data_arcade.games.recommendation_bubble.phase_curator import (
        PhaseCuratorScene,
    )

    pygame.init()
    game = RecommendationBubbleScene()
    game._current._clicks["SPORT"] = 5
    game._current._finalise()
    game.update(0)
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert isinstance(game._current, PhaseCuratorScene)
    game.handle_event(_key(pygame.K_RETURN))  # no primary button in an act
    game.update(0)
    assert isinstance(game._current, PhaseCuratorScene)
    assert not game._current.is_done()


def test_act_ends_once():
    scene = _user(5)
    scene.handle_event(_click(scene._done_rect().center))
    first = scene.next_scene()
    scene.update(60_000)
    scene._finalise()
    assert scene.next_scene() is first

    curator = _curator()
    curator.handle_event(_click(curator._done_rect().center))
    first = curator.next_scene()
    curator.update(60_000)
    assert curator.next_scene() is first


def _advance(game) -> None:
    game._current._finalise()
    game.update(0)
    game._current._advance()
    game.update(0)


def _play_session(game) -> None:
    from cognitive_data_arcade.games.recommendation_bubble.phase_algo import PhaseAlgoScene

    game._current._clicks["SPORT"] = 5
    _advance(game)
    swap = game._current
    swap._selected_slot = 0
    swap._do_swap("NAUKA")
    _advance(game)
    algo = game._current
    assert isinstance(algo, PhaseAlgoScene)
    algo._displayed[0] = "SPORT"
    algo.handle_event(_click(algo._tile_rect(0).center))
    _advance(game)


def test_replay_starts_a_new_session_in_the_same_scene(pm):
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene
    from cognitive_data_arcade.games.recommendation_bubble.phase_user import PhaseUserScene

    game = RecommendationBubbleScene(pm, PL)
    _play_session(game)
    game._current._replay()
    game.update(0)
    assert isinstance(game._current, PhaseUserScene)
    assert game._current._state.score_curator == 0
    assert sum(game._current._clicks.values()) == 0


def test_second_session_awards_ap_like_the_first(pm):
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene

    game = RecommendationBubbleScene(pm, PL)
    _play_session(game)
    game._current._replay()
    game.update(0)
    _play_session(game)
    score = game._current._state.score_curator
    assert score > 0
    before = pm.load().arcade_points
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert game.is_done()
    assert pm.load().arcade_points - before == min(100, score)


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = RecommendationBubbleScene(pm, PL)
    _play_session(game)
    session = game._current
    if how == "click":
        session.handle_event(_click(session._button_rects()[1].center))
    else:
        session.handle_event(_key(pygame.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_space_does_not_finish_the_session(pm):
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene

    game = RecommendationBubbleScene(pm, PL)
    _play_session(game)
    game._current.handle_event(_key(pygame.K_SPACE))
    assert not game._current.is_done()


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.recommendation_bubble.game import RecommendationBubbleScene
    from cognitive_data_arcade.games.recommendation_bubble.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = RecommendationBubbleScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    _play_session(game)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def _session(d3: float = 1 - 7 / 9, algo=None):
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        diversity,
        profile_from_clicks,
    )
    from cognitive_data_arcade.games.recommendation_bubble.phase_result import PhaseResultScene

    state = _state()
    clicks = {"SPORT": 6, "POLITYKA": 2, "NAUKA": 1, "MUZYKA": 1, "MODA": 0}
    state.bubble = profile_from_clicks(clicks)
    state.diversity_act1 = diversity(state.bubble)
    state.curator_slots = ["SPORT", "POLITYKA", "NAUKA", "MUZYKA", "MODA", "SPORT"]
    state.diversity_act2 = 0.67
    state.score_curator = 66
    state.algo_clicked_cats = algo or ["SPORT"] * 7 + ["POLITYKA", "NAUKA"]
    state.score_algo = 905
    state.diversity_act3 = d3
    return PhaseResultScene(state)


def test_session_shows_diversity_for_each_act():
    texts = _texts(_session())
    assert sum(1 for t in texts if t.startswith("D = ") and t.endswith("%")) == 3


@pytest.mark.parametrize(("d3", "word"), [(0.2, "mocna"), (0.5, "umiarkowana"), (0.7, "słaba")])
def test_bubble_verdict_is_text_with_its_meaning(d3, word):
    texts = _texts(_session(d3))
    assert f"Bańka: {word}" in texts
    joined = " ".join(texts)
    assert "Kurator: 66 pkt · Zaangażowanie: 905" in joined


def test_insight_names_the_dominant_category():
    joined = " ".join(_texts(_session(algo=["MODA"] * 8 + ["SPORT"])))
    assert "Moda" in joined
    assert "SPORT" not in joined


def test_category_colours_come_from_tokens():
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.recommendation_bubble import game_state
    from cognitive_data_arcade.games.recommendation_bubble.look import (
        CATEGORY_COLORS,
        CATEGORY_LABELS,
    )

    assert {
        "SPORT": colors.mix(colors.ACCENT_LIGHT, colors.ERROR, 0.5),
        "POLITYKA": colors.DONE,
        "NAUKA": colors.LAB,
        "MUZYKA": colors.PUZZLE,
        "MODA": colors.ACCENT_LIGHT,
    } == CATEGORY_COLORS
    assert list(CATEGORY_LABELS.values()) == ["Sport", "Polityka", "Nauka", "Muzyka", "Moda"]
    assert not hasattr(game_state, "CAT_COLORS")


def test_every_bar_tile_and_slot_is_named():
    from cognitive_data_arcade.games.recommendation_bubble.look import CATEGORY_LABELS

    for scene in (_user(5), _curator(), _algo()):
        texts = _texts(scene)
        assert any(label in texts for label in CATEGORY_LABELS.values()), texts


def _all_screens():
    from cognitive_data_arcade.games.recommendation_bubble.phase_act_result import (
        PhaseActResultScene,
    )

    curator = _curator()
    curator._selected_slot = 0
    user = _user(5)
    user._limit += 10_000  # the extension hint
    user._show_hint = True
    results = [PhaseActResultScene(_session()._state, act) for act in (1, 2, 3)]
    return [user, curator, _algo(), *results, _session()]


def test_screen_text_stays_inside():
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    zones = [pygame.Rect(0, 0, 1024, BAR_H), CARD, COLUMN, pygame.Rect(0, 728, 1024, 40)]
    for scene in _all_screens():
        for blit in _traced(scene).blits:
            assert any(z.contains(blit.rect) for z in zones), (blit.text, blit.rect)


@pytest.mark.parametrize("d3", [0.2, 0.5, 0.7])
def test_longest_texts_stay_inside(d3):
    from cognitive_data_arcade.ui.round_bar import COLUMN

    for algo in (None, ["SPORT", "NAUKA", "MODA"]):
        for blit in _traced(_session(d3, algo)).blits:
            rect = pygame.Rect(blit.rect)
            if rect.x >= COLUMN.x and rect.y >= COLUMN.y:
                assert COLUMN.contains(rect), (blit.text, rect)


def test_screens_use_typographic_dashes():
    for scene in _all_screens():
        for text in _texts(scene):
            assert " -- " not in text and " - " not in text, text


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(29, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(29, pm, PL)(), HowToPlayScene)


def test_info_names_enter():
    from cognitive_data_arcade.games.recommendation_bubble.info import get_game_info

    assert "Enter" in [k for k, _ in get_game_info(PL).key_bindings]
