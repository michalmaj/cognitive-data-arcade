from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine import fonts as _fonts_module
from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.games.visual_search.config import TIMEOUT_MS, VSConfig
from cognitive_data_arcade.games.visual_search.game import (
    VisualSearchGame,
    _generate_block,
)
from cognitive_data_arcade.profile.manager import ProfileManager


@pytest.fixture(autouse=True)
def pg() -> None:
    pygame.init()
    _fonts_module._cache.clear()
    _fonts_module._found_name = None
    yield
    pygame.quit()


def _make_game(tmp_path: Path, mode: str = "letters", difficulty: str = "easy") -> VisualSearchGame:
    pm = ProfileManager(tmp_path / "profile.json")
    cfg = VSConfig(mode=mode, difficulty=difficulty)
    csv_path = tmp_path / "vs.csv"
    return VisualSearchGame(cfg, pm, PL, "pid", "sid", csv_path)


def test_generate_block_even_split() -> None:
    trials = _generate_block(8, condition="feature")
    present = [t for t in trials if t["target_present"]]
    absent = [t for t in trials if not t["target_present"]]
    assert len(present) == 4
    assert len(absent) == 4


def test_generate_block_condition_set() -> None:
    trials = _generate_block(16, condition="conjunction")
    assert all(t["condition"] == "conjunction" for t in trials)


def test_initial_not_done(tmp_path: Path) -> None:
    assert not _make_game(tmp_path).is_done()


def test_draw_no_crash(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    surf = pygame.Surface((1024, 768))
    game.draw(surf)


def test_draw_shapes_no_crash(tmp_path: Path) -> None:
    game = _make_game(tmp_path, mode="shapes")
    surf = pygame.Surface((1024, 768))
    game.draw(surf)


def test_f_key_records_absent_response(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    # Advance through fixation (500ms) into search phase
    game.update(600.0)
    event = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_f, "mod": 0, "unicode": "f"})
    game.handle_event(event)
    # Should now be in FEEDBACK — draw must not crash
    game.draw(pygame.Surface((1024, 768)))


def test_j_key_records_present_response(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    game.update(600.0)
    event = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_j, "mod": 0, "unicode": "j"})
    game.handle_event(event)
    game.draw(pygame.Surface((1024, 768)))


def test_csv_written_after_response(tmp_path: Path) -> None:
    csv_path = tmp_path / "vs.csv"
    pm = ProfileManager(tmp_path / "profile.json")
    cfg = VSConfig(mode="letters", difficulty="easy")
    game = VisualSearchGame(cfg, pm, PL, "pid", "sid", csv_path)
    game.update(600.0)
    event = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_f, "mod": 0, "unicode": "f"})
    game.handle_event(event)
    assert csv_path.exists()
    lines = csv_path.read_text().splitlines()
    assert len(lines) == 2  # header + 1 trial


def test_timeout_records_trial(tmp_path: Path) -> None:
    csv_path = tmp_path / "vs.csv"
    pm = ProfileManager(tmp_path / "profile.json")
    cfg = VSConfig(mode="letters", difficulty="easy")
    game = VisualSearchGame(cfg, pm, PL, "pid", "sid", csv_path)
    game.update(600.0)  # advance through fixation to SEARCH
    game.update(float(TIMEOUT_MS + 100))  # advance past timeout
    game.draw(pygame.Surface((1024, 768)))  # must not crash in FEEDBACK
    assert csv_path.exists(), "CSV not written after timeout"
    lines = csv_path.read_text().splitlines()
    assert len(lines) == 2  # header + 1 trial
    assert "timeout" in lines[1], "timeout not recorded in CSV"


def test_block_break_loads_new_trial(tmp_path: Path) -> None:
    game = _make_game(tmp_path)
    n = game._config.trials_per_block
    # Advance through all trials in block 1
    for _ in range(n):
        game.update(600.0)  # FIXATION -> SEARCH
        event = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_f, "mod": 0, "unicode": "f"})
        game.handle_event(event)  # respond
        game.update(500.0)  # FEEDBACK -> ITI
        game.update(400.0)  # ITI -> FIXATION (ready for next)
    # Should now be in BLOCK_BREAK
    assert game._phase.value == "block_break"
    # Press ENTER to continue to block 2
    enter = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN, "mod": 0, "unicode": ""})
    game.handle_event(enter)
    # After pressing ENTER, _current_items should be loaded for trial index n
    assert game._trial_idx == n
    assert len(game._current_items) == game._config.set_size


def _reference_items(items: list) -> pygame.Surface:
    """The search items drawn on black with the sizes and colours used before the restyle."""
    from cognitive_data_arcade.engine.fonts import get_font_px
    from tests.stimulus_pixels import black_canvas

    ref = black_canvas()
    font = get_font_px(29, "semibold")
    for item in items:
        cx, cy = int(item.x), int(item.y)
        if item.kind in ("X", "O", "T", "L"):
            text = font.render(item.kind, True, (230, 230, 230))
            ref.blit(text, (cx - text.get_width() // 2, cy - text.get_height() // 2))
        elif item.kind == "circle_orange":
            pygame.draw.circle(ref, (230, 126, 34), (cx, cy), 18)
        elif item.kind == "circle_blue":
            pygame.draw.circle(ref, (52, 152, 219), (cx, cy), 18)
        else:
            pygame.draw.rect(ref, (230, 126, 34), (cx - 18, cy - 18, 36, 36))
    return ref


@pytest.mark.parametrize("mode", ["letters", "shapes"])
def test_stimulus_pixels_are_unchanged(tmp_path: Path, mode: str) -> None:
    """The search items keep their font, size, colour and position (rule P7)."""
    import random

    from cognitive_data_arcade.games.visual_search.config import FIXATION_MS
    from cognitive_data_arcade.games.visual_search.stimuli import generate_items
    from tests.stimulus_pixels import BlackFill, region_bytes

    game = _make_game(tmp_path, mode=mode, difficulty="hard")
    game.update(float(FIXATION_MS))
    game._current_items = generate_items(mode, "conjunction", True, 24, random.Random(7))
    shown = BlackFill((1024, 768))
    game.draw(shown)

    search_area = pygame.Rect(112, 184, 800, 400)
    expected = _reference_items(game._current_items)
    assert region_bytes(shown, search_area) == region_bytes(expected, search_area)


def test_fixation_pixels_are_unchanged(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine.fonts import get_font_px
    from tests.stimulus_pixels import BlackFill, black_canvas, region_bytes

    game = _make_game(tmp_path)
    shown = BlackFill((1024, 768))
    game.draw(shown)

    expected = black_canvas()
    fix = get_font_px(45, "semibold").render("+", True, (240, 240, 240))
    expected.blit(fix, (512 - fix.get_width() // 2, 384 - fix.get_height() // 2))
    centre = pygame.Rect(412, 304, 200, 160)
    assert region_bytes(shown, centre) == region_bytes(expected, centre)


def _press(game: VisualSearchGame, key: int) -> None:
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))


def _answer(game: VisualSearchGame, key: int = pygame.K_f) -> None:
    from cognitive_data_arcade.games.visual_search.config import FIXATION_MS

    game.update(float(FIXATION_MS))
    _press(game, key)


def _traced(game: VisualSearchGame):
    from tools.gallery import CANVAS_SIZE, TracingCanvas

    canvas = TracingCanvas(CANVAS_SIZE)
    game.draw(canvas)
    return canvas


def test_feedback_draws_a_mark(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine import colors
    from tools.gallery import _patched

    with _patched():
        game = _make_game(tmp_path)
        _answer(game)
        canvas = _traced(game)
    r = game._mark_rect
    pixels = {
        tuple(canvas.get_at((x, y)))[:3]
        for x in range(r.left, r.right)
        for y in range(r.top, r.bottom)
    }
    assert (colors.DONE if game._last_correct else colors.ERROR) in pixels
    rt = [b for b in canvas.blits if b.text.endswith(" ms")]
    assert rt and all(tuple(b.color)[:3] == colors.TEXT for b in rt)


def test_search_footer_names_both_keys(tmp_path: Path) -> None:
    from cognitive_data_arcade.games.visual_search.config import FIXATION_MS
    from tools.gallery import _patched

    with _patched():
        game = _make_game(tmp_path)
        game.update(float(FIXATION_MS))
        texts = {b.text for b in _traced(game).blits}
    assert {"F", "brak celu", "J", "cel jest"} <= texts


def test_block_break_names_the_next_block(tmp_path: Path) -> None:
    from tools.gallery import _patched

    with _patched():
        game = _make_game(tmp_path)
        n = game._config.trials_per_block
        game._trial_idx = n
        game._phase = game._phase.__class__.BLOCK_BREAK
        texts = {b.text for b in _traced(game).blits}
    total = 2 * n
    assert f"Koniec bloku 1 — {n}/{total}" in texts
    assert {"Teraz szukanie złożone.", "Enter", "dalej"} <= texts


def test_summary_values_are_text_not_orange(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine import colors
    from tools.gallery import _patched

    with _patched():
        game = _make_game(tmp_path)
        for _ in range(3):
            _answer(game, pygame.K_j)
            game.update(1000.0)
            game.update(1000.0)
        game._phase = game._phase.__class__.SUMMARY
        canvas = _traced(game)
    values = [b for b in canvas.blits if b.text.endswith((" ms", "%"))]
    assert values and all(tuple(b.color)[:3] == colors.TEXT for b in values)
    orange = (243, 156, 18)
    assert not any(
        tuple(canvas.get_at((x, y)))[:3] == orange
        for x in range(0, 1024, 2)
        for y in range(0, 768, 2)
    )
    assert {"WARUNEK", "ŚREDNI CZAS", "DOKŁADNOŚĆ", "wyjdź"} <= {b.text for b in canvas.blits}
