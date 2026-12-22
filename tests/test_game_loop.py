import pygame

from cognitive_data_arcade.engine.game_loop import GameLoop
from cognitive_data_arcade.engine.scene import Scene


class _OneFrameScene(Scene):
    """Exits immediately after the first update call."""

    def __init__(self) -> None:
        self._done = False

    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt_ms: float) -> None:
        self._done = True

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return self._done


def test_game_loop_runs_one_frame_and_exits() -> None:
    loop = GameLoop(_OneFrameScene(), width=320, height=240)
    loop.run()  # must return without hanging


class _RecordingScene(Scene):
    """Records events for one frame, then exits."""

    def __init__(self) -> None:
        self.events: list[pygame.event.Event] = []
        self._done = False

    def handle_event(self, event: pygame.event.Event) -> None:
        self.events.append(event)

    def update(self, dt_ms: float) -> None:
        self._done = True

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return self._done


def _run_with_posted_press(monkeypatch, mapper) -> _RecordingScene:
    from cognitive_data_arcade.engine import display

    monkeypatch.setattr(display, "map_mouse_event", mapper)
    real_init = display.init

    def _init_and_post(fullscreen: bool) -> None:
        real_init(fullscreen)
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1))

    monkeypatch.setattr(display, "init", _init_and_post)
    scene = _RecordingScene()
    GameLoop(scene, width=1024, height=768).run()
    return scene


def test_game_loop_drops_unmapped_mouse_events(monkeypatch) -> None:
    def _drop(event, size):
        return None if event.type == pygame.MOUSEBUTTONDOWN else event

    scene = _run_with_posted_press(monkeypatch, _drop)
    assert not [e for e in scene.events if e.type == pygame.MOUSEBUTTONDOWN]


def test_game_loop_dispatches_mapped_event(monkeypatch) -> None:
    replacement = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(77, 88), button=1)

    def _replace(event, size):
        return replacement if event.type == pygame.MOUSEBUTTONDOWN else event

    scene = _run_with_posted_press(monkeypatch, _replace)
    assert replacement in scene.events
