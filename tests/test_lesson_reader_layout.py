"""Layout of the redesigned lesson reader: top bar, reading column, footer, clicks."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from cognitive_data_arcade.engine.i18n import EN, PL, get_strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.lesson_reader import LessonReaderScene

_LESSONS_DIR = Path(__file__).resolve().parents[1] / "src" / "cognitive_data_arcade" / "lessons"
_LESSON_NUMS = sorted(int(p.stem.split("_")[1]) for p in _LESSONS_DIR.glob("lesson_[0-9][0-9].py"))


class _Dummy(Scene):
    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt_ms: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def is_done(self) -> bool:
        return False

    def next_scene(self) -> Scene | None:
        return None


@pytest.fixture(autouse=True)
def _pygame() -> None:
    pygame.init()


def _draw(scene: LessonReaderScene) -> None:
    scene.draw(pygame.Surface((1024, 768)))


def _click(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_all_lessons_are_found() -> None:
    assert len(_LESSON_NUMS) >= 30


@pytest.mark.parametrize("lang", ["pl", "en"])
@pytest.mark.parametrize("num", _LESSON_NUMS)
def test_every_slide_fits(num: int, lang: str) -> None:
    scene = LessonReaderScene(num, get_strings(lang), None)
    for i in range(len(scene._slides)):
        scene._idx = i
        _draw(scene)
        text = scene._rects["text"]
        assert text.top >= 67 and text.left >= 182 and text.right <= 842, i
        assert text.bottom <= 696 - 16, i


def test_long_text_falls_back_to_less_padding_then_18px() -> None:
    scene = LessonReaderScene(3, PL, None)
    layouts = [scene._slide_layout("słowo " * n, task=False) for n in range(60, 400, 10)]
    order = [(163, 20), (99, 20), (99, 18)]
    seen = [order.index(layout) for layout in layouts]
    assert seen == sorted(seen) and seen[0] == 0 and seen[-1] == 2


@pytest.mark.parametrize("lang", ["pl", "en"])
@pytest.mark.parametrize("num", _LESSON_NUMS)
def test_topbar_parts_do_not_overlap(num: int, lang: str) -> None:
    scene = LessonReaderScene(num, get_strings(lang), None)
    _draw(scene)
    parts = [scene._rects[k] for k in ("menu", "title", "tabs", "contents")]
    assert all(p.top >= 0 and p.bottom <= 64 and p.left >= 0 and p.right <= 1024 for p in parts)
    assert not any(a.colliderect(b) for i, a in enumerate(parts) for b in parts[i + 1 :])


def test_eyebrows_count_within_the_section() -> None:
    scene = LessonReaderScene(3, PL, None)
    assert scene._eyebrow_text() == "Teoria · 1 z 9"
    scene._jump_to_section("tasks")
    assert scene._eyebrow_text() == "Zadanie 1 z 3"
    assert LessonReaderScene(3, EN, None)._eyebrow_text() == "Theory · 1 of 9"


def test_dots_for_short_sections_counter_for_long_ones() -> None:
    short = LessonReaderScene(3, PL, None)
    _draw(short)
    assert len(short._dot_rects) == 9 and short._counter_text is None
    assert short._dot_rects[0].w > short._dot_rects[1].w
    long = LessonReaderScene(4, PL, None)  # 14 theory slides
    _draw(long)
    assert long._dot_rects == [] and long._counter_text == "1 / 14"


def test_footer_buttons_move_exactly_one_slide() -> None:
    scene = LessonReaderScene(3, PL, None)
    _draw(scene)
    scene.handle_event(_click(scene._rects["next"].center))
    assert scene._idx == 1
    _draw(scene)
    scene.handle_event(_click(scene._rects["back"].center))
    assert scene._idx == 0
    scene.handle_event(_click(scene._rects["back"].center))
    assert scene._idx == len(scene._slides) - 1  # wraps


@pytest.mark.parametrize("lang", ["pl", "en"])
@pytest.mark.parametrize("num", [3, 4])
def test_footer_parts_do_not_overlap(num: int, lang: str) -> None:
    scene = LessonReaderScene(num, get_strings(lang), None, play_factory=lambda: _Dummy())
    _draw(scene)
    parts = [scene._rects[k] for k in ("back", "dots", "play", "next")]
    assert all(p.top >= 696 and p.bottom <= 768 for p in parts)
    assert all(a.right <= b.left for a, b in zip(parts, parts[1:]))


def test_menu_and_play_buttons() -> None:
    back, game = _Dummy(), _Dummy()
    scene = LessonReaderScene(3, PL, back, play_factory=lambda: game)
    _draw(scene)
    scene.handle_event(_click(scene._rects["play"].center))
    assert scene.next_scene() is game
    other = LessonReaderScene(3, PL, back)
    _draw(other)
    assert "play" not in other._rects
    other.handle_event(_click(other._rects["menu"].center))
    assert other.next_scene() is back


def test_progress_fills_by_slide() -> None:
    scene = LessonReaderScene(3, PL, None)
    scene._idx = 3
    _draw(scene)
    assert scene._rects["progress"].w == round(1024 * 4 / len(scene._slides))


def test_task_slides_draw_a_card() -> None:
    scene = LessonReaderScene(3, PL, None)
    scene._jump_to_section("tasks")
    _draw(scene)
    assert scene._text_px == 19
    assert scene._rects["text"].left == 182 and scene._rects["text"].w == 660


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def _wheel(y: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEWHEEL, y=y, x=0)


def test_toc_scrolls_and_shows_the_active_slide() -> None:
    scene = LessonReaderScene(4, PL, None)  # 26 slides
    scene._idx = 25
    scene.handle_event(_key(pygame.K_t))
    _draw(scene)
    panel = scene._toc_panel_rect
    assert panel.top >= 67 and panel.bottom <= 752
    active = dict(scene._toc_item_rects)[25]
    assert panel.contains(active)
    for _ in range(40):
        scene.handle_event(_wheel(1))
    _draw(scene)
    first = dict(scene._toc_item_rects)[0]
    scene.handle_event(_click(first.center))
    assert scene._idx == 0 and not scene._toc_open


def test_toc_items_are_only_the_visible_ones() -> None:
    scene = LessonReaderScene(4, PL, None)
    scene.handle_event(_key(pygame.K_t))
    _draw(scene)
    assert all(scene._toc_panel_rect.contains(r) for _, r in scene._toc_item_rects)
    assert len(scene._toc_item_rects) < 26


def test_short_toc_does_not_scroll() -> None:
    scene = LessonReaderScene(31, PL, None)  # 10 slides
    scene.handle_event(_key(pygame.K_t))
    _draw(scene)
    assert len(scene._toc_item_rects) == 10 and scene._toc_scrollbar.scroll == 0


def test_wheel_does_nothing_while_the_toc_is_closed() -> None:
    scene = LessonReaderScene(4, PL, None)
    scene.handle_event(_wheel(-3))
    assert scene._idx == 0 and scene._toc_scrollbar.scroll == 0


def test_toc_labels_are_fitted_once_not_every_frame(monkeypatch) -> None:
    from cognitive_data_arcade.ui import lesson_reader

    calls = []
    real = lesson_reader._fit_text

    def counting(font, text, max_px):  # type: ignore[no-untyped-def]
        calls.append(text)
        return real(font, text, max_px)

    monkeypatch.setattr(lesson_reader, "_fit_text", counting)
    scene = LessonReaderScene(4, PL, None)
    scene.handle_event(_key(pygame.K_t))
    _draw(scene)
    calls.clear()
    for _ in range(3):
        scene.handle_event(_wheel(-1))
        _draw(scene)
    assert calls == []


def test_fit_text_keeps_the_longest_prefix_that_fits() -> None:
    from cognitive_data_arcade.engine.fonts import get_font_px
    from cognitive_data_arcade.ui.lesson_reader import _fit_text

    font = get_font_px(15)
    text = "Surowe dane to hipoteza o tym, co się wydarzyło.\nSą produktem sprzętu."
    assert _fit_text(font, "krótki", 300) == "krótki"
    for max_px in (40, 120, 300):
        fitted = _fit_text(font, text, max_px)
        assert fitted.endswith("…") and "\n" not in fitted
        assert font.size(fitted)[0] <= max_px
        prefix = fitted[:-1]
        longer = text.replace("\n", " ")[: len(prefix) + 1].rstrip() + "…"
        assert font.size(longer)[0] > max_px or len(longer) <= len(fitted)


def test_clicking_a_dot_opens_that_slide_of_the_section() -> None:
    scene = LessonReaderScene(3, PL, None)
    scene._idx = 8  # Teoria 9 z 9: the active pill is the rightmost dot
    _draw(scene)
    scene.handle_event(_click(scene._dot_rects[6].center))
    assert scene._idx == 6
    _draw(scene)
    scene.handle_event(_click(scene._dot_rects[8].center))
    assert scene._idx == 8
    scene._jump_to_section("notes")  # notes start at slide 9
    _draw(scene)
    scene.handle_event(_click(scene._dot_rects[2].center))
    assert scene._idx == 11


def test_clicking_the_counter_of_a_long_section_does_nothing() -> None:
    scene = LessonReaderScene(4, PL, None)  # 14 theory slides: counter instead of dots
    scene._idx = 2
    _draw(scene)
    scene.handle_event(_click(scene._rects["dots"].center))
    assert scene._idx == 2 and not scene.is_done()
