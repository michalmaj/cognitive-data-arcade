import pygame

from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.analysis_scene import AnalysisScene

_STATS = {
    "avg_rt": 250.0,
    "median_rt": 240.0,
    "min_rt": 180.0,
    "max_rt": 340.0,
    "accuracy": 0.92,
    "n_trials": 24,
    "n_correct": 22,
}


class _BackScene(Scene):
    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt_ms: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return False


def _make_scene() -> AnalysisScene:
    pygame.init()
    chart = pygame.Surface((680, 550))
    chart.fill((10, 10, 20))
    return AnalysisScene(
        chart_surface=chart,
        stats=_STATS,
        strings=EN,
        back_scene=_BackScene(),
    )


def test_analysis_scene_draws_without_crash() -> None:
    scene = _make_scene()
    surface = pygame.Surface((1024, 768))
    scene.draw(surface)


def test_esc_sets_done() -> None:
    scene = _make_scene()
    assert not scene.is_done()
    esc = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode="")
    scene.handle_event(esc)
    assert scene.is_done()
    assert isinstance(scene.next_scene(), _BackScene)


def test_mouse_click_sets_done() -> None:
    scene = _make_scene()
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(400, 300))
    scene.handle_event(click)
    assert scene.is_done()
    assert isinstance(scene.next_scene(), _BackScene)


def _polish_scene(stats: dict) -> AnalysisScene:
    from cognitive_data_arcade.engine.i18n import PL

    pygame.init()
    return AnalysisScene(
        chart_surface=pygame.Surface((10, 10)), stats=stats, strings=PL, back_scene=_BackScene()
    )


def test_analysis_tiles_are_polish() -> None:
    tiles = _polish_scene(_STATS)._tiles()
    assert [t.label for t in tiles] == [
        "Śr. czas reakcji",
        "Mediana",
        "Najkrótszy czas",
        "Dokładność",
        "Poprawne próby",
    ]
    assert [t.key for t in tiles] == [True, False, False, False, False]
    assert [t.value for t in tiles] == ["250 ms", "240 ms", "180 ms", "92%", "22 / 24"]


def test_session_of_timeouts_shows_dashes() -> None:
    stats = {**_STATS, "avg_rt": 0.0, "median_rt": 0.0, "min_rt": 0.0, "max_rt": 0.0}
    stats.update(accuracy=0.0, n_trials=3, n_correct=0)
    scene = _polish_scene(stats)
    assert [t.value for t in scene._tiles()] == ["—", "—", "—", "0%", "0 / 3"]
    scene.draw(pygame.Surface((1024, 768)))
