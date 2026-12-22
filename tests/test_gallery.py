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
