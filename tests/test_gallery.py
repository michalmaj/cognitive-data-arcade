"""Tests for the dev-only screenshot gallery and its text-issue detector."""

from __future__ import annotations

import pytest

from tools.gallery import TextBlit, contrast_ratio, find_issues, render

CANVAS = (1024, 768)


def ok(ch: str) -> bool:
    return True


def blit(
    text: str,
    x: int,
    y: int,
    w: int = 100,
    h: int = 20,
    color: tuple[int, int, int] = (240, 240, 240),
    bg: tuple[int, int, int] = (13, 15, 26),
    px: int = 16,
) -> TextBlit:
    return TextBlit(text, (x, y, w, h), color, bg, px)


def kinds(blits: list[TextBlit], has_glyph=ok) -> list[str]:
    return [i.kind for i in find_issues(blits, CANVAS, has_glyph)]


def test_text_inside_canvas_has_no_issue() -> None:
    assert find_issues([blit("ok", 10, 10)], CANVAS, ok) == []


def test_text_past_right_edge_is_clipped() -> None:
    assert kinds([blit("long", 1000, 10, w=60)]) == ["clipped"]


def test_text_above_top_edge_is_clipped() -> None:
    assert kinds([blit("x", 10, -3)]) == ["clipped"]


def test_overlapping_different_texts_flagged() -> None:
    assert kinds([blit("a", 100, 100), blit("b", 110, 105)]) == ["overlap"]


def test_stacked_lines_sharing_padding_not_flagged() -> None:
    assert find_issues([blit("a", 100, 100), blit("b", 100, 116)], CANVAS, ok) == []


def test_drop_shadow_of_same_text_not_flagged() -> None:
    assert find_issues([blit("a", 100, 100), blit("a", 102, 102)], CANVAS, ok) == []


def test_old_dim_flagged_at_body_size() -> None:
    assert kinds([blit("d", 10, 10, color=(100, 100, 150))]) == ["contrast"]


def test_old_dim_passes_at_large_size() -> None:
    assert find_issues([blit("d", 10, 10, color=(100, 100, 150), px=24)], CANVAS, ok) == []


def test_missing_glyph_flagged() -> None:
    assert kinds([blit("🔥 3", 10, 10)], has_glyph=lambda ch: ch != "🔥") == ["glyph"]


def test_blank_text_ignored() -> None:
    assert find_issues([blit("   ", 2000, 10)], CANVAS, ok) == []


def test_contrast_ratio_known_values() -> None:
    assert contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0, abs=0.01)
    assert contrast_ratio((100, 100, 150), (13, 15, 26)) == pytest.approx(3.46, abs=0.05)


def test_render_menu_smoke(tmp_path) -> None:
    issues = render(tmp_path, lang="pl", only=["menu"])
    assert (tmp_path / "menu" / "00.png").exists()
    assert "menu/00" in issues
    assert (tmp_path / "issues.json").exists()


# Light text on accent (3.98:1) is the spec's pair for the primary button label and
# the expanded module's number circle; both are 13-16 px Medium on the accent fill.
_PRIMARY_BUTTON = "color=(240, 241, 255) bg=(99, 102, 241)"

_SHARED_SCREENS = (
    "syllabus",
    "act-intro",
    "quiz",
    "reflection",
    "module-complete",
    "module-runner",
    "daily-challenge",
    "reset-confirm",
    "onboarding",
    "options",
    "session-summary",
    "menu-busy",
    "menu-module-3",
    "menu-all-expanded",
    "menu-module-card",
)

_DESCRIPTION_SCREENS = (
    "howto-stroop",
    "howto-stroop-lesson",
    "reader-03",
    "reader-03-tasks",
    "reader-31-long",
    "reader-04-toc",
)


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_description_screens_have_no_text_issues(lang: str, tmp_path) -> None:
    issues = render(tmp_path, lang=lang, only=list(_DESCRIPTION_SCREENS))
    assert {key.split("/")[0] for key in issues} == set(_DESCRIPTION_SCREENS)
    problems = [
        (key, i.kind, i.text, i.detail)
        for key, found in issues.items()
        for i in found
        if _PRIMARY_BUTTON not in i.detail
    ]
    assert problems == []


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_shared_screens_have_no_text_issues(lang: str, tmp_path) -> None:
    issues = render(tmp_path, lang=lang, only=list(_SHARED_SCREENS))
    assert {key.split("/")[0] for key in issues} == set(_SHARED_SCREENS)
    problems = [
        (key, i.kind, i.text, i.detail)
        for key, found in issues.items()
        for i in found
        if _PRIMARY_BUTTON not in i.detail
    ]
    assert problems == []


def test_tracing_canvas_records_only_the_visible_part_of_clipped_text() -> None:
    import pygame

    from tools.gallery import _TRACE, TracingCanvas

    pygame.font.init()
    canvas = TracingCanvas((200, 200))
    canvas.set_clip(pygame.Rect(0, 100, 200, 100))
    text = pygame.Surface((50, 20))
    _TRACE[id(text)] = ("18", (129, 136, 180), None, 13, text)
    try:
        canvas.blit(text, (10, 40))  # wholly above the clip: invisible
        canvas.blit(text, (10, 90))  # straddles the clip edge
        canvas.blit(text, (10, 150))  # wholly visible
    finally:
        del _TRACE[id(text)]
    assert [b.rect for b in canvas.blits] == [(10, 100, 50, 10), (10, 150, 50, 20)]


def test_tracing_canvas_without_clip_still_reports_text_past_the_edge() -> None:
    import pygame

    from tools.gallery import _TRACE, TracingCanvas

    pygame.font.init()
    canvas = TracingCanvas(CANVAS)  # no clip set: get_clip() is the whole canvas
    text = pygame.Surface((100, 20))
    _TRACE[id(text)] = ("long", (240, 240, 240), None, 16, text)
    try:
        canvas.blit(text, (1000, 10))  # runs past the right edge
        canvas.blit(text, (1100, 10))  # wholly off the canvas
    finally:
        del _TRACE[id(text)]
    assert [b.rect for b in canvas.blits] == [(1000, 10, 100, 20), (1100, 10, 100, 20)]
    assert [i.kind for i in find_issues(canvas.blits, CANVAS, ok)] == ["clipped", "clipped"]


def test_tracing_canvas_forgets_text_covered_by_a_later_fill() -> None:
    import pygame

    from tools.gallery import _TRACE, TracingCanvas, _patched

    pygame.font.init()
    canvas = TracingCanvas((300, 200))
    text = pygame.Surface((100, 20))
    _TRACE[id(text)] = ("slide", (217, 220, 245), None, 20, text)
    try:
        canvas.blit(text, (10, 10))  # will be covered completely
        canvas.blit(text, (10, 60))  # its right part will be covered (a dropdown panel)
        canvas.blit(text, (10, 150))  # stays visible
    finally:
        del _TRACE[id(text)]
    with _patched():
        pygame.draw.rect(canvas, (22, 24, 40), pygame.Rect(0, 0, 300, 40))
        pygame.draw.rect(canvas, (22, 24, 40), pygame.Rect(60, 45, 240, 60))
        pygame.draw.rect(canvas, (35, 38, 63), pygame.Rect(0, 140, 300, 40), 1)  # outline only
    assert [b.rect for b in canvas.blits] == [(10, 60, 50, 20), (10, 150, 100, 20)]
