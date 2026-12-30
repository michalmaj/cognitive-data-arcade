"""Shared drawing widgets: keycaps, buttons, chips, eyebrows, bars, chevrons, wrapping."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    KEYCAP_H,
    SLIDER_TRACK_OFFSET,
    button_size,
    draw_button,
    draw_callout,
    draw_checkbox,
    draw_chevron,
    draw_eyebrow,
    draw_key_hint,
    draw_key_hints,
    draw_mark,
    draw_mini_bar,
    draw_segmented,
    draw_slider,
    draw_stars,
    draw_summary_panel,
    draw_tooltip,
    key_hint_size,
    key_hints_size,
    keycap_size,
    segmented_layout,
    wrap_text,
)


def test_keycap_size_grows_with_label() -> None:
    assert keycap_size("L")[0] >= 20 and keycap_size("Enter")[0] > keycap_size("L")[0]
    assert keycap_size("Esc")[1] == KEYCAP_H


def test_button_rect_matches_size_and_keycap_widens_it() -> None:
    surf = pygame.Surface((400, 100))
    r = draw_button(surf, (10, 10), "Graj", "primary", keycap="Enter")
    assert r.size == button_size("Graj", "Enter") and r.h == BUTTON_H
    assert button_size("Graj", "Enter")[0] > button_size("Graj")[0]


def test_button_kinds_fill_differently() -> None:
    s = pygame.Surface((200, 60))
    draw_button(s, (0, 0), "X", "primary")
    t = pygame.Surface((200, 60))
    draw_button(t, (0, 0), "X", "disabled")
    assert s.get_at((4, 22))[:3] == colors.ACCENT and t.get_at((4, 22))[:3] == colors.SURFACE


def test_mini_bar_clamps_fraction() -> None:
    s = pygame.Surface((100, 10))
    draw_mini_bar(s, pygame.Rect(0, 0, 100, 6), 1.7)
    assert s.get_at((98, 3))[:3] == colors.DONE
    t = pygame.Surface((100, 10))
    draw_mini_bar(t, pygame.Rect(0, 0, 100, 6), -1)
    assert t.get_at((50, 3))[:3] == colors.SURFACE_2


def test_chevron_directions_differ() -> None:
    a = pygame.Surface((20, 20))
    draw_chevron(a, (10, 10), "right", (255, 255, 255))
    b = pygame.Surface((20, 20))
    draw_chevron(b, (10, 10), "down", (255, 255, 255))
    assert pygame.image.tobytes(a, "RGB") != pygame.image.tobytes(b, "RGB")


def test_eyebrow_is_uppercase_and_small() -> None:
    s = pygame.Surface((400, 40))
    r = draw_eyebrow(s, (0, 0), "Moduł 2 · Eksperymenty")
    assert r.h <= 18


def test_wrap_text_keeps_paragraphs_and_width() -> None:
    f = get_font_px(17)
    lines = wrap_text("jeden dwa trzy\n\ncztery", f, 60)
    assert "" in lines
    assert all(f.size(line)[0] <= 60 or " " not in line for line in lines)


def test_primary_keycap_text_meets_aa() -> None:
    from cognitive_data_arcade.ui import widgets

    ratio = colors.contrast_ratio(widgets._PRIMARY_KEYCAP_TEXT, widgets._PRIMARY_KEYCAP_BG)
    assert ratio >= 4.5


def test_keycap_min_width() -> None:
    from cognitive_data_arcade.ui.widgets import draw_keycap

    surf = pygame.Surface((200, 40))
    assert keycap_size("R", min_w=44)[0] == 44
    assert keycap_size("Backspace", min_w=44)[0] > 44
    assert draw_keycap(surf, (0, 0), "R", min_w=44).w == 44


def test_keycap_first_puts_the_keycap_before_the_label() -> None:
    assert button_size("Wstecz", "←", keycap_first=True) == button_size("Wstecz", "←")
    for first in (True, False):
        surf = pygame.Surface((300, 80))
        surf.fill(colors.CANVAS)
        rect = draw_button(surf, (10, 10), "Wstecz", "secondary", keycap="←", keycap_first=first)
        at = surf.get_at((rect.left + 22, rect.centery))[:3]
        assert (at == colors.KEYCAP_BORDER) is first


# ── Game widgets (batch-1 polish) ─────────────────────────────────────────────


def test_segmented_layout_places_segments_left_to_right_inside_the_track() -> None:
    track, segs = segmented_layout(["1 · A", "2 · Longer", "3 · C"], (10, 5))
    assert track.topleft == (10, 5)
    assert all(track.contains(seg) for seg in segs)
    assert all(segs[i].right < segs[i + 1].left for i in range(len(segs) - 1))
    assert segs[1].w > segs[0].w


def test_draw_segmented_fills_only_the_active_segment() -> None:
    labels = ["1 · A", "2 · Longer", "3 · C"]
    track, segs = segmented_layout(labels, (10, 5))
    surface = pygame.Surface((400, 80))
    surface.fill(colors.CANVAS)
    draw_segmented(surface, track, segs, labels, 1)
    probe = lambda seg: surface.get_at((seg.left + 4, seg.centery))[:3]  # noqa: E731
    assert probe(segs[1]) == colors.ACCENT
    assert probe(segs[0]) == colors.SURFACE
    assert probe(segs[2]) == colors.SURFACE


def test_key_hint_rect_matches_its_size() -> None:
    s = pygame.Surface((300, 40))
    drawn = draw_key_hint(s, (0, 0), ["←", "→"], "zmień krok")
    assert drawn.size == key_hint_size(["←", "→"], "zmień krok")


def test_callout_wraps_text_inside_its_rect() -> None:
    s = pygame.Surface((600, 60))
    rect = pygame.Rect(0, 0, 600, 46)
    text = ("Ciekawostka o tokenach i słowach. " * 10)[:300]
    lines = draw_callout(s, rect, text)
    assert len(lines) == 2
    assert all(rect.contains(line) for line in lines)


def test_tooltip_fits_its_longest_line_and_stays_on_the_surface() -> None:
    surface = pygame.Surface((400, 300))
    box = draw_tooltip(surface, (390, 290), ["Tytuł", "", "dłuższa linia treści"])
    assert surface.get_rect().inflate(-8, -8).contains(box)
    assert box.w >= get_font_px(13).size("dłuższa linia treści")[0] + 20


def test_checkbox_draws_a_check_only_when_checked() -> None:
    def accent_pixels(checked: bool) -> int:
        s = pygame.Surface((16, 16))
        s.fill(colors.CANVAS)
        draw_checkbox(s, pygame.Rect(0, 0, 16, 16), checked)
        return sum(1 for x in range(16) for y in range(16) if s.get_at((x, y))[:3] == colors.ACCENT)

    assert accent_pixels(False) == 0
    assert accent_pixels(True) > 0


def test_unchecked_checkbox_border_is_visible_on_a_panel():
    # An unchecked box on a SURFACE panel must read as a control (≥ 3:1, WCAG non-text).
    import pygame

    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.ui.widgets import draw_checkbox

    pygame.init()
    surf = pygame.Surface((40, 40))
    surf.fill(colors.SURFACE)
    rect = pygame.Rect(10, 10, 16, 16)
    draw_checkbox(surf, rect, False)
    border = tuple(surf.get_at((rect.centerx, rect.y)))[:3]
    assert colors.contrast_ratio(border, colors.SURFACE) >= 3.0, border


def test_key_hints_row_is_centred_and_ordered() -> None:
    surface = pygame.Surface((1024, 768))
    items = [("Enter", "graj"), (("←", "→"), "zmień"), ((), "kółko myszy: zoom")]
    rects = draw_key_hints(surface, (512, 700), items)
    assert len(rects) == 3
    assert all(rects[i].right < rects[i + 1].left for i in range(2))
    width = key_hints_size(items)[0]
    assert rects[-1].right - rects[0].left == width
    assert abs(rects[0].left - (1024 - rects[-1].right)) <= 1
    assert all(abs(r.centery - 700) <= 1 for r in rects)


def test_caption_only_item_draws_no_keycap() -> None:
    surface = pygame.Surface((300, 40))
    surface.fill(colors.CANVAS)
    draw_key_hints(surface, (150, 20), [((), "tekst")])
    pixels = {surface.get_at((x, y))[:3] for x in range(300) for y in range(40)}
    assert colors.KEYCAP_BORDER not in pixels


def test_mark_draws_done_for_ok_and_error_otherwise() -> None:
    def count(ok: bool) -> tuple[int, int]:
        s = pygame.Surface((16, 16))
        s.fill(colors.CANVAS)
        draw_mark(s, pygame.Rect(0, 0, 16, 16), ok)
        px = [s.get_at((x, y))[:3] for x in range(16) for y in range(16)]
        return px.count(colors.DONE), px.count(colors.ERROR)

    done, error = count(True)
    assert done > 0 and error == 0
    done, error = count(False)
    assert done == 0 and error > 0


def test_summary_panel_is_centred_and_holds_its_lines() -> None:
    surface = pygame.Surface((1024, 768))
    rect = draw_summary_panel(surface, "Tytuł", ["a", "b"], "hint")
    assert abs(rect.centerx - 512) <= 1 and abs(rect.centery - 384) <= 1
    assert rect.w == 560
    min_h = 24 * 2 + get_font_px(20, "semibold").get_height() + 2 * get_font_px(15).get_height()
    assert rect.h >= min_h


def test_eyebrow_size_matches_the_drawn_eyebrow() -> None:
    from cognitive_data_arcade.ui.widgets import eyebrow_size

    surface = pygame.Surface((400, 40))
    drawn = draw_eyebrow(surface, (0, 0), "Lekcja 02 · Reaction Time Lab")
    assert eyebrow_size("Lekcja 02 · Reaction Time Lab") == drawn.size


def test_trial_progress_fills_the_done_fraction() -> None:
    from cognitive_data_arcade.ui.widgets import draw_trial_progress

    pygame.init()
    surf = pygame.Surface((1024, 768))
    draw_trial_progress(surf, 6, 24, "Próba 7 / 24")
    assert tuple(surf.get_at((250, 1)))[:3] == colors.ACCENT
    assert tuple(surf.get_at((260, 1)))[:3] == colors.SURFACE_2


def test_trial_progress_without_trials_draws_only_the_track() -> None:
    from cognitive_data_arcade.ui.widgets import draw_trial_progress

    pygame.init()
    surf = pygame.Surface((1024, 768))
    draw_trial_progress(surf, 0, 0, "")
    assert tuple(surf.get_at((0, 1)))[:3] == colors.SURFACE_2


def test_draw_slider_puts_the_thumb_at_the_fraction() -> None:
    surf = pygame.Surface((400, 100))
    surf.fill(colors.CANVAS)
    draw_slider(surf, (20, 10), 200, 0.5, "N", "50")
    assert tuple(surf.get_at((120, 10 + SLIDER_TRACK_OFFSET)))[:3] == colors.ACCENT
    assert tuple(surf.get_at((200, 10 + SLIDER_TRACK_OFFSET)))[:3] == colors.SURFACE_2


def test_draw_slider_inactive_uses_text_3() -> None:
    surf = pygame.Surface((400, 100))
    surf.fill(colors.CANVAS)
    draw_slider(surf, (20, 10), 200, 0.5, "N", "50", active=False)
    assert tuple(surf.get_at((120, 10 + SLIDER_TRACK_OFFSET)))[:3] == colors.TEXT_3


def _star_center(i: int, size: int = 16, pos: tuple[int, int] = (10, 10)) -> tuple[int, int]:
    return (pos[0] + i * (size + 4) + size // 2, pos[1] + size // 2)


def test_draw_stars_fills_only_the_earned() -> None:
    surf = pygame.Surface((120, 40))
    surf.fill(colors.CANVAS)
    draw_stars(surf, (10, 10), 2)
    assert tuple(surf.get_at(_star_center(0)))[:3] == colors.PUZZLE
    assert tuple(surf.get_at(_star_center(1)))[:3] == colors.PUZZLE
    assert tuple(surf.get_at(_star_center(2)))[:3] == colors.CANVAS


def test_draw_stars_outlines_the_rest() -> None:
    surf = pygame.Surface((120, 40))
    surf.fill(colors.CANVAS)
    rect = draw_stars(surf, (10, 10), 0)
    third = pygame.Rect(10 + 2 * 20, 10, 16, 16)
    pixels = {
        tuple(surf.get_at((x, y)))[:3]
        for x in range(third.left, third.right)
        for y in range(third.top, third.bottom)
    }
    assert colors.TEXT_3 in pixels and colors.PUZZLE not in pixels
    assert rect == pygame.Rect(10, 10, 3 * 16 + 2 * 4, 16)


def test_draw_segmented_disabled_fills_no_segment_with_accent() -> None:
    labels = ["Węzeł", "Krawędź"]
    track, segs = segmented_layout(labels, (10, 5))
    surface = pygame.Surface((400, 80))
    surface.fill(colors.CANVAS)
    draw_segmented(surface, track, segs, labels, 0, enabled=False)
    probe = lambda seg: surface.get_at((seg.left + 4, seg.centery))[:3]  # noqa: E731
    assert probe(segs[0]) != colors.ACCENT
    assert probe(segs[0]) == colors.SURFACE_2
