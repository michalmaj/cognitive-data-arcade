from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.games.stroop.config import COLORS, EASY, HARD, MEDIUM, StroopConfig
from cognitive_data_arcade.games.stroop.game import StroopGame
from cognitive_data_arcade.profile.manager import ProfileManager
from tests.stimulus_pixels import BlackFill, black_canvas, region_bytes

_FAST_CONFIG = StroopConfig(
    num_trials=12,
    trials_per_block=12,
    num_colors=4,
    iti_min_ms=10,
    iti_max_ms=20,
    feedback_duration_ms=10,
    timeout_ms=500,
    ap_per_correct=2,
)

_SPACE = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ")


def _make_game(tmp_path: Path) -> StroopGame:
    pm = ProfileManager(tmp_path / "profile.json")
    pm.load()
    game = StroopGame(
        config=_FAST_CONFIG,
        profile_manager=pm,
        strings=PL,
        participant_id="tester",
        session_id="test-session",
        csv_path=tmp_path / "stroop.csv",
    )
    return game


def _advance_to_stimulus(game: StroopGame) -> None:
    """Bring game from INSTRUCTIONS (its first screen) all the way to STIMULUS."""
    game.handle_event(_SPACE)  # INSTRUCTIONS → COUNTDOWN
    game.update(3100.0)  # COUNTDOWN → ITI
    game.update(25.0)  # ITI → STIMULUS (max iti=20 ms)


def test_correct_trial_increments_count(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    _advance_to_stimulus(game)
    expected_key = game._current_stimulus.expected_key
    event = pygame.event.Event(pygame.KEYDOWN, key=expected_key, mod=0, unicode="")
    game.handle_event(event)
    assert game._trial_index == 1
    assert game._records[0].correct is True
    assert game._records[0].reaction_time_ms > 0


def test_wrong_key_records_incorrect(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    _advance_to_stimulus(game)
    expected_key = game._current_stimulus.expected_key
    color_keys = [pygame.K_r, pygame.K_g, pygame.K_b, pygame.K_y]
    wrong_key = next(k for k in color_keys if k != expected_key)
    event = pygame.event.Event(pygame.KEYDOWN, key=wrong_key, mod=0, unicode="")
    game.handle_event(event)
    assert game._records[0].correct is False
    assert game._records[0].reaction_time_ms > 0


def test_timeout_records_minus_one(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    _advance_to_stimulus(game)
    game.update(600.0)  # 500 ms timeout + 100 ms buffer
    assert game._records[0].reaction_time_ms == -1.0
    assert game._records[0].correct is False
    assert game._records[0].actual_response == "none"


def test_game_done_after_num_trials(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    _advance_to_stimulus(game)
    for _ in range(_FAST_CONFIG.num_trials):
        event = pygame.event.Event(
            pygame.KEYDOWN, key=game._current_stimulus.expected_key, mod=0, unicode=""
        )
        game.handle_event(event)
        game.update(_FAST_CONFIG.feedback_duration_ms + 1)
        if not game.is_done():
            game.update(_FAST_CONFIG.iti_max_ms + 1)
    assert game.is_done()


def test_csv_written(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    _advance_to_stimulus(game)
    event = pygame.event.Event(
        pygame.KEYDOWN, key=game._current_stimulus.expected_key, mod=0, unicode=""
    )
    game.handle_event(event)
    assert (tmp_path / "stroop.csv").exists()


def test_next_scene_is_session_summary(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = _make_game(tmp_path)
    _advance_to_stimulus(game)
    for _ in range(_FAST_CONFIG.num_trials):
        event = pygame.event.Event(
            pygame.KEYDOWN, key=game._current_stimulus.expected_key, mod=0, unicode=""
        )
        game.handle_event(event)
        game.update(_FAST_CONFIG.feedback_duration_ms + 1)
        if not game.is_done():
            game.update(_FAST_CONFIG.iti_max_ms + 1)
    assert game.is_done()
    assert isinstance(game.next_scene(), SessionSummaryScene)


def test_word_color_semantics_across_conditions(tmp_path: Path) -> None:
    """Verify word_color is set correctly per condition in the trial record."""
    game = _make_game(tmp_path)
    _advance_to_stimulus(game)

    # Play enough trials to cover all three conditions
    # Run a full 12-trial block (one complete cycle)
    for _ in range(12):
        if game.is_done():
            break
        event = pygame.event.Event(
            pygame.KEYDOWN, key=game._current_stimulus.expected_key, mod=0, unicode=""
        )
        game.handle_event(event)
        game.update(_FAST_CONFIG.feedback_duration_ms + 1)
        if not game.is_done():
            game.update(_FAST_CONFIG.iti_max_ms + 1)

    for record in game._records:
        if record.condition == "neutral":
            assert record.word_color == "none", (
                f"Neutral trial should have word_color='none', got '{record.word_color}'"
            )
        elif record.condition == "congruent":
            assert record.word_color == record.ink_color, (
                f"Congruent trial: word_color '{record.word_color}' != ink_color '{record.ink_color}'"
            )
        elif record.condition == "incongruent":
            assert record.word_color != record.ink_color, (
                f"Incongruent trial: word_color '{record.word_color}' should differ from ink_color '{record.ink_color}'"
            )
            assert record.word_color != "none", "Incongruent word_color should not be 'none'"


def test_build_block_uses_only_active_colors(tmp_path: Path) -> None:
    from cognitive_data_arcade.games.stroop.config import StroopConfig

    config = StroopConfig(
        num_colors=2,
        num_trials=36,
        trials_per_block=36,
        iti_min_ms=10,
        iti_max_ms=20,
        feedback_duration_ms=10,
        timeout_ms=500,
    )
    pm = ProfileManager(tmp_path / "profile.json")
    pm.load()
    game = StroopGame(config, pm, PL, "p1", "s1", tmp_path / "s.csv")
    block = game._build_block()
    ink_names = {s.ink_name for s in block}
    assert ink_names <= {"red", "green"}
    assert len(block) == 6  # 2 colors × 3 conditions


def test_key_to_color_filtered_for_num_colors(tmp_path: Path) -> None:
    from cognitive_data_arcade.games.stroop.config import StroopConfig

    config = StroopConfig(
        num_colors=2,
        num_trials=36,
        trials_per_block=36,
        iti_min_ms=10,
        iti_max_ms=20,
        feedback_duration_ms=10,
        timeout_ms=500,
    )
    pm = ProfileManager(tmp_path / "profile.json")
    pm.load()
    game = StroopGame(config, pm, PL, "p1", "s1", tmp_path / "s.csv")
    assert pygame.K_r in game._key_to_color
    assert pygame.K_g in game._key_to_color
    assert pygame.K_b not in game._key_to_color
    assert pygame.K_y not in game._key_to_color


def test_stimulus_pixels_are_unchanged(tmp_path: Path) -> None:
    """The word stimulus keeps its font, size, ink colour and position (rule P7)."""
    from cognitive_data_arcade.engine.fonts import get_font_px
    from cognitive_data_arcade.games.stroop.config import COLORS
    from cognitive_data_arcade.games.stroop.game import _Stimulus

    pygame.init()
    game = _make_game(tmp_path)
    _advance_to_stimulus(game)
    _, _, red_rgb, red_key = next(c for c in COLORS if c[1] == "red")
    game._current_stimulus = _Stimulus("NIEBIESKI", "red", red_rgb, red_key, "incongruent", "blue")
    shown = BlackFill((1024, 768))
    game.draw(shown)

    expected = black_canvas()
    word = get_font_px(67, "semibold").render("NIEBIESKI", True, (231, 76, 60))
    expected.blit(word, (512 - word.get_width() // 2, 768 // 2 - 60))
    rect = pygame.Rect(0, 0, 600, 110)
    rect.center = (512, 768 // 2 - 60 + 40)
    assert region_bytes(shown, rect) == region_bytes(expected, rect)


def _game_at_stimulus(tmp_path: Path, config: StroopConfig) -> StroopGame:
    """A game showing the neutral "XXXXX" stimulus in the first colour, at *config*'s level."""
    from cognitive_data_arcade.games.stroop.game import _Phase, _Stimulus

    pm = ProfileManager(tmp_path / "profile.json")
    pm.load()
    game = StroopGame(config, pm, PL, "p", "s", tmp_path / "s.csv")
    _, name, rgb, key = COLORS[0]
    game._current_stimulus = _Stimulus("XXXXX", name, rgb, key, "neutral", "none")
    game._phase = _Phase.STIMULUS
    return game


def test_game_starts_at_instructions_with_the_chosen_level(tmp_path: Path) -> None:
    from cognitive_data_arcade.games.stroop.game import _Phase

    pm = ProfileManager(tmp_path / "profile.json")
    pm.load()
    game = StroopGame(EASY, pm, PL, "p", "s", tmp_path / "s.csv")
    assert game._phase == _Phase.INSTRUCTIONS and game._config.num_colors == 2
    game.handle_event(_SPACE)
    assert game._phase == _Phase.COUNTDOWN and game._config.num_colors == 2


@pytest.mark.parametrize("config", [EASY, MEDIUM, HARD], ids=["2", "3", "4"])
def test_key_band_lies_inside_the_canvas(tmp_path: Path, config: StroopConfig) -> None:
    from cognitive_data_arcade.games.stroop.game import _COLOR_TO_RESPONSE
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    pygame.init()
    with _patched():
        game = _game_at_stimulus(tmp_path, config)
        canvas = TracingCanvas(CANVAS_SIZE)
        game.draw(canvas)
    screen = pygame.Rect(0, 0, *CANVAS_SIZE)
    active = COLORS[: config.num_colors]
    assert set(game._color_rects) == {_COLOR_TO_RESPONSE[name] for _, name, _, _ in active}
    for word, name, _, _ in active:
        rect = game._color_rects[_COLOR_TO_RESPONSE[name]]
        assert screen.contains(rect) and rect.h >= 56
        drawn = [b for b in canvas.blits if b.text == word]
        assert drawn and all(rect.contains(pygame.Rect(b.rect)) for b in drawn)


def test_click_on_the_drawn_key_band_answers_that_colour(tmp_path: Path) -> None:
    from cognitive_data_arcade.games.stroop.game import _COLOR_TO_RESPONSE

    pygame.init()
    game = _make_game(tmp_path)
    _advance_to_stimulus(game)
    game.draw(pygame.Surface((1024, 768)))
    rect = game._color_rects[_COLOR_TO_RESPONSE[game._current_stimulus.ink_name]]
    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert game._records[0].correct is True


def test_feedback_draws_a_mark(tmp_path: Path) -> None:
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    pygame.init()
    with _patched():
        game = _make_game(tmp_path)
        _advance_to_stimulus(game)
        keys = [pygame.K_r, pygame.K_g, pygame.K_b, pygame.K_y]
        wrong = next(k for k in keys if k != game._current_stimulus.expected_key)
        game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=wrong, mod=0, unicode=""))
        canvas = TracingCanvas(CANVAS_SIZE)
        game.draw(canvas)
    r = game._mark_rect
    pixels = {
        tuple(canvas.get_at((x, y)))[:3]
        for x in range(r.left, r.right)
        for y in range(r.top, r.bottom)
    }
    assert colors.ERROR in pixels
    rt = [b for b in canvas.blits if b.text.endswith(" ms")]
    assert rt and all(tuple(b.color)[:3] == colors.TEXT for b in rt)


_CLICK = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(512, 384))


def test_click_on_the_instructions_starts_the_countdown(tmp_path: Path) -> None:
    from cognitive_data_arcade.games.stroop.game import _Phase

    game = _make_game(tmp_path)
    game.handle_event(_CLICK)
    assert game._phase == _Phase.COUNTDOWN


def test_click_on_the_break_continues_the_session(tmp_path: Path) -> None:
    from cognitive_data_arcade.games.stroop.game import _Phase

    game = _make_game(tmp_path)
    game._phase = _Phase.BETWEEN_BLOCKS
    game.handle_event(_CLICK)
    assert game._phase == _Phase.ITI


@pytest.mark.parametrize("phase", ["instructions", "between_blocks"])
def test_footer_says_a_click_also_works(tmp_path: Path, phase: str) -> None:
    from cognitive_data_arcade.games.stroop.game import _Phase
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    pygame.init()
    with _patched():
        game = _make_game(tmp_path)
        game._phase = _Phase(phase)
        canvas = TracingCanvas(CANVAS_SIZE)
        game.draw(canvas)
    assert any(b.text == PL.or_click for b in canvas.blits)
