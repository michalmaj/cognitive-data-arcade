from __future__ import annotations

from pathlib import Path

import pygame

from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.games.nback.config import NBackConfig, Trial
from cognitive_data_arcade.games.nback.game import NBackGame, _Phase
from cognitive_data_arcade.profile.manager import ProfileManager


def _cfg(**kw) -> NBackConfig:
    defaults = dict(
        n=1,
        trials_per_block=4,
        num_blocks=2,
        stimulus_ms=100,
        isi_ms=100,
        iti_ms=100,
        between_blocks_ms=100,
        feedback_ms=100,
        target_rate=0.0,
    )
    defaults.update(kw)
    return NBackConfig(**defaults)


def _make(tmp_path: Path, config: NBackConfig | None = None) -> NBackGame:
    pygame.init()
    if config is None:
        config = _cfg()
    pm = ProfileManager(tmp_path / "profile.json")
    return NBackGame(config, pm, EN, "pid", "sid", tmp_path / "out.csv")


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def _tick(game: NBackGame, ms: float) -> None:
    game.update(ms)


def test_initial_phase_is_iti(tmp_path: Path) -> None:
    game = _make(tmp_path)
    assert game._phase == _Phase.ITI


def test_iti_to_stimulus(tmp_path: Path) -> None:
    game = _make(tmp_path)
    _tick(game, 101)
    assert game._phase == _Phase.STIMULUS


def test_stimulus_to_response_window(tmp_path: Path) -> None:
    game = _make(tmp_path)
    _tick(game, 101)
    _tick(game, 101)
    assert game._phase == _Phase.RESPONSE_WINDOW


def test_response_window_commits_trial(tmp_path: Path) -> None:
    game = _make(tmp_path)
    _tick(game, 101)
    _tick(game, 101)
    _tick(game, 101)
    assert len(game._records) == 1


def test_a_key_registers_in_stimulus(tmp_path: Path) -> None:
    game = _make(tmp_path)
    _tick(game, 101)
    game.handle_event(_key(pygame.K_a))
    assert game._key_a is True


def test_l_key_registers_in_response_window(tmp_path: Path) -> None:
    game = _make(tmp_path)
    _tick(game, 101)
    _tick(game, 101)
    game.handle_event(_key(pygame.K_l))
    assert game._key_l is True


def test_key_ignored_during_iti(tmp_path: Path) -> None:
    game = _make(tmp_path)
    game.handle_event(_key(pygame.K_a))
    assert game._key_a is False


def test_pos_correct_on_hit(tmp_path: Path) -> None:
    game = _make(tmp_path)
    game._trials[1] = Trial(
        position=game._trials[0].position,
        letter=game._trials[1].letter,
        pos_match=True,
        let_match=False,
    )
    # Trial 1: ITI->STIMULUS->RESPONSE_WINDOW->commit->FEEDBACK->ITI
    _tick(game, 101)  # ITI -> STIMULUS
    _tick(game, 101)  # STIMULUS -> RESPONSE_WINDOW
    _tick(game, 101)  # RESPONSE_WINDOW expires -> FEEDBACK
    _tick(game, 101)  # FEEDBACK -> ITI
    # Trial 2: now in ITI
    _tick(game, 101)  # ITI -> STIMULUS
    game.handle_event(_key(pygame.K_a))
    _tick(game, 101)  # STIMULUS -> RESPONSE_WINDOW
    _tick(game, 101)  # RESPONSE_WINDOW expires -> commit
    assert game._records[1].pos_correct is True


def test_false_alarm_recorded_correctly(tmp_path: Path) -> None:
    game = _make(tmp_path)
    _tick(game, 101)
    game.handle_event(_key(pygame.K_a))
    _tick(game, 101)
    _tick(game, 101)
    r = game._records[0]
    assert r.key_a_pressed is True
    assert r.pos_match is False
    assert r.pos_correct is False


def test_correct_rejection_recorded(tmp_path: Path) -> None:
    game = _make(tmp_path)
    _tick(game, 101)
    _tick(game, 101)
    _tick(game, 101)
    r = game._records[0]
    assert r.key_a_pressed is False
    assert r.pos_match is False
    assert r.pos_correct is True


def test_between_blocks_auto_advances(tmp_path: Path) -> None:
    game = _make(tmp_path)
    # Each trial: ITI->STIMULUS->RESPONSE_WINDOW->FEEDBACK (4 ticks @ 101ms)
    for _ in range(4):
        _tick(game, 101)  # -> STIMULUS
        _tick(game, 101)  # -> RESPONSE_WINDOW
        _tick(game, 101)  # commit -> FEEDBACK
        _tick(game, 101)  # FEEDBACK -> ITI (or BETWEEN_BLOCKS for last trial)
    assert game._phase == _Phase.BETWEEN_BLOCKS
    _tick(game, 101)
    assert game._phase == _Phase.ITI


def test_adaptive_n_increases_on_high_accuracy(tmp_path: Path) -> None:
    game = _make(tmp_path, _cfg(n=None, target_rate=0.0))
    assert game._current_n == 1
    # Each trial: ITI->STIMULUS->RESPONSE_WINDOW->FEEDBACK (4 ticks)
    for _ in range(4):
        _tick(game, 101)
        _tick(game, 101)
        _tick(game, 101)
        _tick(game, 101)
    assert game._current_n == 2


def test_adaptive_n_decreases_on_low_accuracy(tmp_path: Path) -> None:
    game = _make(tmp_path, _cfg(n=None))
    game._current_n = 2
    game._trials = [Trial(0, "B", pos_match=True, let_match=True) for _ in range(4)]
    # Each trial: ITI->STIMULUS->RESPONSE_WINDOW->FEEDBACK (4 ticks)
    for _ in range(4):
        _tick(game, 101)
        _tick(game, 101)
        _tick(game, 101)
        _tick(game, 101)
    assert game._current_n == 1


def test_adaptive_n_clamped_at_min(tmp_path: Path) -> None:
    game = _make(tmp_path, _cfg(n=None))
    game._current_n = 1
    game._trials = [Trial(0, "B", pos_match=True, let_match=True) for _ in range(4)]
    # Each trial: ITI->STIMULUS->RESPONSE_WINDOW->FEEDBACK (4 ticks)
    for _ in range(4):
        _tick(game, 101)
        _tick(game, 101)
        _tick(game, 101)
        _tick(game, 101)
    assert game._current_n >= 1


def test_adaptive_n_clamped_at_max(tmp_path: Path) -> None:
    game = _make(tmp_path, _cfg(n=None, target_rate=0.0))
    game._current_n = 3
    # Each trial: ITI->STIMULUS->RESPONSE_WINDOW->FEEDBACK (4 ticks)
    for _ in range(4):
        _tick(game, 101)
        _tick(game, 101)
        _tick(game, 101)
        _tick(game, 101)
    assert game._current_n <= 3


def test_game_done_after_all_blocks(tmp_path: Path) -> None:
    game = _make(tmp_path)
    # 2 blocks × 4 trials; each trial: ITI->STIMULUS->RESPONSE_WINDOW->FEEDBACK (4 ticks)
    for _ in range(8):
        _tick(game, 101)  # -> STIMULUS (or BETWEEN_BLOCKS exit)
        _tick(game, 101)  # -> RESPONSE_WINDOW
        _tick(game, 101)  # commit -> FEEDBACK
        _tick(game, 101)  # FEEDBACK -> next phase
        if game._phase == _Phase.BETWEEN_BLOCKS:
            _tick(game, 101)  # BETWEEN_BLOCKS -> ITI
    assert game.is_done()


def test_next_scene_none_while_running(tmp_path: Path) -> None:
    game = _make(tmp_path)
    assert game.next_scene() is None


def test_draw_without_crash(tmp_path: Path) -> None:
    pygame.init()
    surface = pygame.Surface((1024, 768))
    game = _make(tmp_path)
    game.draw(surface)
    _tick(game, 101)
    game.draw(surface)


def test_feedback_phase_after_commit(tmp_path) -> None:
    """After a trial response window expires, game enters FEEDBACK phase."""
    game = _make(tmp_path)
    # advance: ITI->STIMULUS->RESPONSE_WINDOW->commit
    _tick(game, 101)  # ITI -> STIMULUS
    _tick(game, 101)  # STIMULUS -> RESPONSE_WINDOW
    _tick(game, 101)  # response window expires -> commit -> FEEDBACK
    assert game._phase == _Phase.FEEDBACK


def test_feedback_advances_to_iti(tmp_path) -> None:
    """FEEDBACK phase transitions to ITI after feedback_ms."""
    game = _make(tmp_path)
    # reach FEEDBACK
    _tick(game, 101)
    _tick(game, 101)
    _tick(game, 101)
    assert game._phase == _Phase.FEEDBACK
    _tick(game, 601)  # 600ms feedback -> ITI
    assert game._phase == _Phase.ITI


def _at_stimulus(game: NBackGame, position: int = 4, letter: str = "K") -> None:
    game._trials[0] = Trial(position=position, letter=letter, pos_match=False, let_match=False)
    game._trial_in_block = 0
    game._phase = _Phase.STIMULUS


def test_stimulus_pixels_are_unchanged(tmp_path: Path) -> None:
    """The grid, the lit cell and the letter keep their colours, sizes and places (P7)."""
    from cognitive_data_arcade.engine.fonts import get_font_px
    from tests.stimulus_pixels import BlackFill, black_canvas, region_bytes

    game = _make(tmp_path)
    _at_stimulus(game, position=5, letter="K")
    shown = BlackFill((1024, 768))
    game.draw(shown)

    expected = black_canvas()
    for cell in range(9):
        row, col = divmod(cell, 3)
        color = (243, 156, 18) if cell == 5 else (50, 50, 80)
        rect = (312 + col * 140, 144 + row * 140, 120, 120)
        pygame.draw.rect(expected, color, rect, border_radius=8)
    letter = get_font_px(74, "semibold").render("K", True, (240, 240, 240))
    expected.blit(letter, (512 - letter.get_width() // 2, 564))
    region = pygame.Rect(296, 132, 432, 540)
    assert region_bytes(shown, region) == region_bytes(expected, region)


def test_background_is_canvas(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine import colors

    game = _make(tmp_path)
    surface = pygame.Surface((1024, 768))
    game.draw(surface)
    assert tuple(surface.get_at((1000, 400)))[:3] == colors.CANVAS


def test_hint_is_polish(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine.i18n import PL
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        pm = ProfileManager(tmp_path / "profile.json")
        game = NBackGame(_cfg(), pm, PL, "pid", "sid", tmp_path / "out.csv")
        _at_stimulus(game)
        canvas = TracingCanvas(CANVAS_SIZE)
        game.draw(canvas)
    texts = " ".join(b.text for b in canvas.blits)
    assert "pozycja" in texts and "litera" in texts
    assert "position" not in texts and "letter" not in texts


def test_feedback_draws_a_mark(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine import colors

    game = _make(tmp_path)
    game._phase = _Phase.FEEDBACK
    game._last_pos_correct, game._last_let_correct = True, False
    surface = pygame.Surface((1024, 768))
    game.draw(surface)
    r = game._mark_rect
    pixels = {
        tuple(surface.get_at((x, y)))[:3]
        for x in range(r.left, r.right)
        for y in range(r.top, r.bottom)
    }
    assert colors.ERROR in pixels
