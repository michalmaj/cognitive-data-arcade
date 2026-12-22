import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pygame

from cognitive_data_arcade.engine.chart import figure_to_surface


def _make_fig() -> "matplotlib.figure.Figure":
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.plot([1, 2, 3], [1, 4, 9])
    return fig


def test_figure_to_surface_returns_surface() -> None:
    pygame.init()
    fig = _make_fig()
    surface = figure_to_surface(fig, (400, 300))
    assert isinstance(surface, pygame.Surface)


def test_figure_to_surface_correct_size() -> None:
    pygame.init()
    fig = _make_fig()
    surface = figure_to_surface(fig, (640, 480))
    assert surface.get_size() == (640, 480)


# ── Typography rule (Inter, 13 px floor, single draw) ──────────────────────────

import pytest  # noqa: E402
from matplotlib.font_manager import FontProperties, findfont  # noqa: E402
from matplotlib.text import Text  # noqa: E402

from cognitive_data_arcade.engine import chart, fonts  # noqa: E402
from cognitive_data_arcade.engine.chart import apply_chart_style  # noqa: E402


def _small_text_fig(dpi: int = 100):
    fig, ax = plt.subplots(figsize=(4, 3), dpi=dpi)
    ax.plot([1, 2, 3], [1, 4, 9])
    ax.set_title("T", fontsize=6)
    ax.set_xlabel("x", fontsize=5)
    ax.tick_params(labelsize=6)
    ax.text(1, 1, "note", fontsize=4)
    ax.legend(["a"], fontsize=5)
    ax.bar_label(ax.bar([1], [1]), fontsize=8)
    return fig, ax


def _texts(fig) -> list[Text]:
    return [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]


@pytest.mark.parametrize("dpi", [100, 50])
def test_small_text_raised_to_floor_in_inter(dpi: int) -> None:
    pygame.init()
    fig, ax = _small_text_fig(dpi)
    figure_to_surface(fig, (400, 300))
    floor = 13 * 72 / dpi
    texts = _texts(fig)
    assert texts
    for t in texts:
        assert t.get_fontsize() >= floor - 1e-6, t.get_text()
        assert "Inter" in t.get_fontfamily(), t.get_text()
    assert ax.title.get_fontweight() in (600, "semibold")


def test_large_text_untouched() -> None:
    pygame.init()
    fig, ax = plt.subplots(dpi=100)
    ax.set_title("T", fontsize=20)
    figure_to_surface(fig, (400, 300))
    assert ax.title.get_fontsize() == 20


def test_figure_drawn_once() -> None:
    pygame.init()
    fig, _ = _small_text_fig()
    calls: list[int] = []
    real = fig.canvas.draw

    def _counting_draw(*a, **k):
        calls.append(1)
        return real(*a, **k)

    fig.canvas.draw = _counting_draw
    figure_to_surface(fig, (400, 300))
    assert len(calls) == 1


def test_inter_weights_resolve() -> None:
    apply_chart_style()
    assert findfont(FontProperties(family="Inter", weight=600)).endswith("Inter-SemiBold.ttf")
    assert findfont(FontProperties(family="Inter", weight=400)).endswith("Inter-Regular.ttf")


def test_style_without_font_files(monkeypatch, tmp_path) -> None:
    pygame.init()
    monkeypatch.setattr(fonts, "_FONT_DIR", tmp_path)
    monkeypatch.setattr(chart, "_registered", False)
    apply_chart_style()
    fig, _ = _small_text_fig()
    assert figure_to_surface(fig, (200, 150)).get_size() == (200, 150)


def test_analytics_figure_gets_floor(tmp_path) -> None:
    from cognitive_data_arcade.analytics.stroop_analysis import build_stroop_chart, load_session
    from tests.test_stroop_analysis import _ROWS, _write_csv

    pygame.init()
    csv_path = tmp_path / "s1.csv"
    _write_csv(csv_path, _ROWS)
    fig = build_stroop_chart(load_session(csv_path))
    figure_to_surface(fig, (640, 400))
    floor = 13 * 72 / fig.dpi
    assert all(t.get_fontsize() >= floor - 1e-6 for t in _texts(fig))
