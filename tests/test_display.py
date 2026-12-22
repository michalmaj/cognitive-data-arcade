from unittest.mock import MagicMock, call

import pygame
import pytest
from pygame.event import Event

from cognitive_data_arcade.engine import display


@pytest.fixture(autouse=True)
def no_display():
    pygame.display.quit()
    yield
    pygame.display.quit()


def test_init_false_sets_not_fullscreen() -> None:
    display.init(False)
    assert display.is_fullscreen() is False


def test_init_true_sets_fullscreen() -> None:
    display.init(True)
    assert display.is_fullscreen() is True


def test_toggle_flips_state() -> None:
    display.init(False)
    display.toggle()
    assert display.is_fullscreen() is True
    display.toggle()
    assert display.is_fullscreen() is False


# ── Letterboxed fullscreen and canvas mapping ─────────────────────────────────


@pytest.mark.parametrize(
    "screen,rect",
    [
        ((1024, 768), (0, 0, 1024, 768)),
        ((1920, 1080), (240, 0, 1440, 1080)),
        ((1440, 900), (120, 0, 1200, 900)),
        ((2560, 1600), (213, 0, 2133, 1600)),
        ((1024, 1366), (0, 299, 1024, 768)),
    ],
)
def test_viewport(screen: tuple[int, int], rect: tuple[int, int, int, int]) -> None:
    assert tuple(display.viewport(screen)) == rect


@pytest.mark.parametrize(
    "pos,expected",
    [
        ((240, 0), (0, 0)),
        ((1679, 1079), (1023, 767)),
        ((960, 540), (512, 384)),
        ((239, 500), None),
        ((1680, 500), None),
    ],
)
def test_to_canvas_1080p(pos: tuple[int, int], expected: tuple[int, int] | None) -> None:
    assert display.to_canvas(pos, (1920, 1080)) == expected


def test_press_in_bars_is_dropped() -> None:
    event = Event(pygame.MOUSEBUTTONDOWN, pos=(100, 500), button=1)
    assert display.map_mouse_event(event, (1920, 1080)) is None


def test_press_mapped() -> None:
    event = Event(pygame.MOUSEBUTTONDOWN, pos=(960, 540), button=1)
    mapped = display.map_mouse_event(event, (1920, 1080))
    assert mapped is not None
    assert mapped.pos == (512, 384)
    assert mapped.button == 1


def test_release_and_motion_in_bars_are_clamped() -> None:
    up = display.map_mouse_event(
        Event(pygame.MOUSEBUTTONUP, pos=(100, 540), button=1), (1920, 1080)
    )
    assert up is not None and up.pos == (0, 384)
    mv = display.map_mouse_event(
        Event(pygame.MOUSEMOTION, pos=(1800, 540), rel=(14, 14), buttons=(1, 0, 0)), (1920, 1080)
    )
    assert mv is not None
    assert mv.pos == (1023, 384)
    assert mv.rel == (10, 10)
    assert mv.buttons == (1, 0, 0)


def test_non_mouse_and_native_size_events_untouched() -> None:
    key = Event(pygame.KEYDOWN, key=pygame.K_SPACE)
    assert display.map_mouse_event(key, (1920, 1080)) is key
    wheel = Event(pygame.MOUSEWHEEL, x=0, y=1)
    assert display.map_mouse_event(wheel, (1920, 1080)) is wheel
    press = Event(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1)
    assert display.map_mouse_event(press, (1024, 768)) is press


def test_present_letterboxes() -> None:
    canvas = pygame.Surface((1024, 768))
    canvas.fill((255, 0, 0))
    screen = pygame.Surface((1920, 1080))
    screen.fill((255, 255, 255))
    display.present(canvas, screen)
    assert screen.get_at((100, 540))[:3] == (0, 0, 0)
    assert screen.get_at((1800, 540))[:3] == (0, 0, 0)
    assert screen.get_at((960, 540))[:3] == (255, 0, 0)


def test_present_native_size_blits_directly() -> None:
    canvas = pygame.Surface((1024, 768))
    canvas.fill((0, 255, 0))
    screen = pygame.Surface((1024, 768))
    display.present(canvas, screen)
    assert screen.get_at((0, 0))[:3] == (0, 255, 0)


def _surface_with_flags(flags: int) -> MagicMock:
    surf = MagicMock()
    surf.get_flags.return_value = flags
    return surf


def test_toggle_uses_desktop_fullscreen(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pygame.display, "get_surface", lambda: _surface_with_flags(0))
    set_mode = MagicMock()
    monkeypatch.setattr(pygame.display, "set_mode", set_mode)
    display.init(False)
    set_mode.assert_not_called()
    display.toggle()
    assert set_mode.call_args == call((0, 0), pygame.FULLSCREEN)


def test_toggle_back_restores_window(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        pygame.display, "get_surface", lambda: _surface_with_flags(pygame.FULLSCREEN)
    )
    set_mode = MagicMock()
    monkeypatch.setattr(pygame.display, "set_mode", set_mode)
    display.init(False)
    assert set_mode.call_args == call((1024, 768))


def test_mouse_pos_maps_and_hides_in_bars(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pygame.display, "get_surface", lambda: pygame.Surface((1920, 1080)))
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (960, 540))
    assert display.mouse_pos() == (512, 384)
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (10, 540))
    assert display.mouse_pos() == (-1, -1)


def test_mouse_pos_without_display(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pygame.display, "get_surface", lambda: None)
    assert display.mouse_pos() == (-1, -1)
