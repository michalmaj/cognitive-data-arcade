"""Tests for the dev-only screenshot gallery and its text-issue detector."""

from __future__ import annotations

import pytest

from tools.gallery import (
    _BATCH2_EN_SLUGS,
    _BATCH3_EN_SLUGS,
    _BATCH3_PL_ONLY_SLUGS,
    _BATCH4_SLUGS,
    _BATCH5_SLUGS,
    _BATCH6_SLUGS,
    _BATCH7_SLUGS,
    TextBlit,
    contrast_ratio,
    find_issues,
    render,
)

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
    "session-summary-plain",
    "session-summary-analysis",
    "session-summary-goals-worst",
    "module-runner-last",
    "module-complete-home",
    "module-complete-last",
    "quiz-start",
    "menu-busy",
    "menu-module-3",
    "menu-all-expanded",
    "menu-module-card",
)

_DESCRIPTION_SCREENS = (
    "howto-stroop",
    "howto-stroop-lesson",
    "howto-data-cleaning-lesson",
    "howto-bias-lesson",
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


# ── Off-screen surfaces (batch-1 games draw text on buffers) ─────────────────


def _traced_text(text: str, w: int, h: int):  # type: ignore[no-untyped-def]
    import pygame

    from tools.gallery import _TRACE

    surf = pygame.Surface((w, h))
    _TRACE[id(surf)] = (text, (240, 241, 255), None, 14, surf)
    return surf


def test_child_surface_text_is_merged_at_the_blit_offset() -> None:
    import pygame

    from tools.gallery import _TRACE, TracingCanvas

    pygame.font.init()
    canvas = TracingCanvas(CANVAS)
    child = TracingCanvas((100, 50))
    try:
        child.blit(_traced_text("label", 20, 10), (10, 5))
        canvas.blit(child, (200, 300))
    finally:
        _TRACE.clear()
    assert canvas.blits[0].rect == (210, 305, 20, 10)
    assert canvas.blits[0].bounds == (200, 300, 100, 50)


def test_child_text_past_the_child_edge_is_clipped() -> None:
    import pygame

    from tools.gallery import _TRACE, TracingCanvas

    pygame.font.init()
    canvas = TracingCanvas(CANVAS)
    child = TracingCanvas((100, 50))
    try:
        child.blit(_traced_text("autombadarbetwe", 80, 10), (50, 5))
        canvas.blit(child, (0, 0))
    finally:
        _TRACE.clear()
    assert [i.kind for i in find_issues(canvas.blits, CANVAS, ok)] == ["clipped"]


def test_opaque_child_hides_canvas_text_under_it() -> None:
    import pygame

    from tools.gallery import _TRACE, TracingCanvas

    pygame.font.init()
    canvas = TracingCanvas(CANVAS)
    try:
        canvas.blit(_traced_text("under", 20, 10), (10, 10))
        canvas.blit(TracingCanvas((100, 50)), (0, 0))
    finally:
        _TRACE.clear()
    assert canvas.blits == []


def test_full_fill_forgets_the_text_on_a_surface() -> None:
    import pygame

    from tools.gallery import _TRACE, TracingCanvas

    pygame.font.init()
    child = TracingCanvas((100, 50))
    try:
        child.blit(_traced_text("old", 20, 10), (10, 10))
        child.fill((0, 0, 0))
    finally:
        _TRACE.clear()
    assert child.blits == []


def test_translucent_child_text_takes_the_canvas_background() -> None:
    import pygame

    from cognitive_data_arcade.engine import colors
    from tools.gallery import _TRACE, TracingCanvas

    pygame.font.init()
    canvas = TracingCanvas(CANVAS)
    canvas.fill(colors.SURFACE)
    child = TracingCanvas((100, 50), pygame.SRCALPHA)
    try:
        child.blit(_traced_text("tip", 20, 10), (10, 10))
        canvas.blit(child, (300, 300))
    finally:
        _TRACE.clear()
    assert canvas.blits[0].bg == colors.SURFACE


def test_patched_swaps_the_surface_class_and_restores_it() -> None:
    import pygame

    from tools.gallery import TracingCanvas, _patched

    original = pygame.Surface
    with _patched():
        assert isinstance(pygame.Surface((4, 4)), TracingCanvas)
    assert pygame.Surface is original


_BATCH1_SLUGS = (
    "fh-phase-a",
    "fh-phase-b",
    "fh-phase-b-medium-hint",
    "fh-phase-b-hint-edge",
    "fh-phase-b-hard-late",
    "fh-phase-b-revealed",
    "fh-phase-c",
    "wwf-steps",
    "wwf-bow-cell",
    "wwf-tfidf-cell",
    "wwf-tooltip-edge",
    "wwf-custom",
    "wwf-custom-bow",
    "wwf-summary",
    "tt-phases",
    "tt-token",
    "tt-bigrams",
    "tt-custom",
    "tt-summary",
    "hvm-classify",
    "hvm-classify-reveal",
    "hvm-detect",
    "hvm-detect-reveal",
    "hvm-complete",
    "hvm-complete-reveal",
    "hvm-result",
)


def test_batch1_gallery_entries_render(tmp_path) -> None:
    issues = render(tmp_path, "pl", only=list(_BATCH1_SLUGS))
    assert {k.split("/")[0] for k in issues} == set(_BATCH1_SLUGS)
    errors = [(k, i.detail) for k, found in issues.items() for i in found if i.kind == "error"]
    assert errors == []


# Games already moved onto the shared look (batch 1): every frame is clean.
_POLISHED_GAME_SCREENS = {
    "social_network": ("sn-empty", "sn-built", "sn-epidemic", "sn-summary"),
    "misinformation": (
        "mi-spreader",
        "mi-factchecker",
        "mi-result-spreader",
        "mi-result-factchecker",
        "mi-session",
    ),
    "recommendation_bubble": ("rb-user", "rb-curator", "rb-algo", "rb-act-result", "rb-session"),
    "bias_blind_spot": (
        "bbs-applicant",
        "bbs-applicant-result",
        "bbs-engineer",
        "bbs-engineer-result",
        "bbs-regulator",
        "bbs-regulator-chosen",
        "bbs-session",
    ),
    "you_were_the_dataset": (
        "ywtd-prereq-missing",
        "ywtd-prereq-ready",
        "ywtd-reveal",
        "ywtd-profile",
        "ywtd-connection",
        "ywtd-result",
    ),
    "architects_trial": (
        "at-domain",
        "at-act",
        "at-consequences",
        "at-judge",
        "at-verdict",
        "at-session",
    ),
    "feature_hunter": (
        "fh-phase-a",
        "fh-phase-b",
        "fh-phase-b-medium-hint",
        "fh-phase-b-hint-edge",
        "fh-phase-b-hard-late",
        "fh-phase-b-revealed",
        "fh-phase-c",
    ),
    "word_weight_factory": (
        "wwf-steps",
        "wwf-bow-cell",
        "wwf-tfidf-cell",
        "wwf-tooltip-edge",
        "wwf-custom",
        "wwf-custom-bow",
        "wwf-summary",
    ),
    "text_tokenizer": ("tt-phases", "tt-token", "tt-bigrams", "tt-custom", "tt-summary"),
    "human_vs_model": (
        "hvm-classify",
        "hvm-classify-reveal",
        "hvm-detect",
        "hvm-detect-reveal",
        "hvm-complete",
        "hvm-complete-reveal",
        "hvm-result",
    ),
    "big_data_map": (
        "bdm-map",
        "bdm-map-zoom",
        "bdm-map-side",
        "bdm-detail",
        "bdm-detail-long",
        "bdm-summary",
    ),
    "reaction_time": (
        "rt-instructions",
        "rt-countdown",
        "rt-iti",
        "rt-early",
        "rt-stimulus",
        "rt-feedback",
        "rt-too-slow",
        "rt-break",
    ),
    "event_log_detective": (
        "eld-level",
        "eld-intro",
        "eld-map",
        "eld-decision",
        "eld-popup",
        "eld-popup-good",
        "eld-report",
    ),
    "data_cleaning": (
        "dql-intro",
        "dql-table",
        "dql-table-medium",
        "dql-legend",
        "dql-fix",
        "dql-report",
    ),
    "eda": (
        "eda-empty",
        "eda-results",
        "eda-hypothesis",
        "eda-legend",
        "eda-help",
        "eda-summary",
    ),
    "stroop": (
        "stroop-level",
        "stroop-instructions",
        "stroop-countdown",
        "stroop-iti",
        "stroop-stimulus",
        "stroop-stimulus-hard",
        "stroop-feedback",
        "stroop-wrong",
        "stroop-too-slow",
        "stroop-break",
        "stroop-picker",
        "stroop-picker-many",
        "stroop-picker-empty",
        "stroop-analysis",
    ),
    "flanker": (
        "flanker-level",
        "flanker-fixation",
        "flanker-stimulus",
        "flanker-feedback",
        "flanker-wrong",
        "flanker-break",
        "flanker-analysis",
        "flanker-analysis-one-condition",
    ),
    "gono": (
        "gono-level",
        "gono-fixation",
        "gono-go",
        "gono-nogo",
        "gono-feedback",
        "gono-wrong",
        "gono-break",
        "gono-analysis",
        "gono-analysis-no-nogo",
    ),
    "nback": (
        "nback-level",
        "nback-stimulus",
        "nback-feedback",
        "nback-wrong",
        "nback-break",
        "nback-analysis",
        "nback-analysis-adaptive",
        "nback-analysis-no-matches",
    ),
    "visual_search": (
        "vs-level",
        "vs-fixation",
        "vs-search-letters",
        "vs-search-shapes",
        "vs-feedback",
        "vs-block-break",
        "vs-summary",
        "vs-analysis",
        "vs-analysis-one-condition",
    ),
    "reaction_time_analysis": (
        "rt-analysis",
        "rt-picker",
        "rt-picker-many",
        "rt-picker-empty",
    ),
    "cognitive_dashboard": (
        "dash-mode",
        "dash-mode-data",
        "dash-grid",
        "dash-grid-done",
        "dash-detail",
        "dash-detail-gono",
        "dash-what-if",
        "dash-mini-rt",
        "dash-mini-stroop",
        "dash-mini-flanker",
        "dash-mini-gono",
    ),
    "distribution_playground": ("dp-a", "dp-b", "dp-b-given-up", "dp-c", "dp-summary"),
    "correlation_trap": ("ct-a", "ct-a-popup", "ct-b", "ct-b-answered", "ct-c", "ct-summary"),
    "hypothesis_arena": (
        "ha-a",
        "ha-a-scrolled",
        "ha-b",
        "ha-b-run",
        "ha-c",
        "ha-c-popup",
        "ha-summary",
    ),
    "prediction_slider": ("ps-a", "ps-b", "ps-b-confirmed", "ps-c", "ps-summary"),
    "classifier_battle": (
        "cb-draw",
        "cb-draw-line",
        "cb-draw-short",
        "cb-draw-hint",
        "cb-result",
        "cb-result-last",
        "cb-session",
    ),
    "overfitting_monster": (
        "om-draw",
        "om-draw-k1",
        "om-draw-hint",
        "om-result",
        "om-session",
    ),
    "anomaly_alert": (
        "aa-round-timeseries",
        "aa-round-barchart",
        "aa-round-scatter",
        "aa-round-histogram",
        "aa-round-boxplot",
        "aa-round-heatmap",
        "aa-round-selected",
        "aa-round-late",
        "aa-round-hint",
        "aa-result",
        "aa-session",
    ),
    "emotion_classifier": (
        "ec-round",
        "ec-round-tagged",
        "ec-round-hint",
        "ec-round-long",
        "ec-result",
        "ec-result-beat",
        "ec-session",
    ),
    "semantic_space": (
        "ss-neighbors",
        "ss-neighbors-selected",
        "ss-odd",
        "ss-bridge",
        "ss-analogy",
        "ss-hint",
        "ss-feedback-partial",
        "ss-feedback-wrong",
        "ss-session",
    ),
    "topic_detective": (
        "td-name",
        "td-assign",
        "td-intruder",
        "td-hint",
        "td-feedback-wrong",
        "td-feedback-assign",
        "td-feedback-intruder",
        "td-session",
    ),
}

# Batch-2 and batch-3 games have an English UI too: their frames are checked in English.
_POLISHED_GAME_SCREENS_EN = {
    game: slugs
    for game, slugs in _POLISHED_GAME_SCREENS.items()
    if all(slug in (*_BATCH2_EN_SLUGS, *_BATCH3_EN_SLUGS) for slug in slugs)
}


@pytest.mark.parametrize("game", sorted(_POLISHED_GAME_SCREENS))
def test_polished_game_screens_have_no_text_issues(game: str, tmp_path) -> None:
    slugs = _POLISHED_GAME_SCREENS[game]
    issues = render(tmp_path, lang="pl", only=list(slugs))
    assert {key.split("/")[0] for key in issues} == set(slugs)
    problems = [
        (key, i.kind, i.text, i.detail)
        for key, found in issues.items()
        for i in found
        if _PRIMARY_BUTTON not in i.detail
    ]
    assert problems == []


_BATCH2_SLUGS = (
    *_BATCH2_EN_SLUGS,
    "eda-empty",
    "eda-results",
    "eda-hypothesis",
    "eda-legend",
    "eda-help",
    "eda-summary",
)


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_batch2_gallery_entries_render(lang: str, tmp_path) -> None:
    slugs = _BATCH2_SLUGS if lang == "pl" else _BATCH2_EN_SLUGS
    issues = render(tmp_path, lang, only=list(slugs))
    assert {k.split("/")[0] for k in issues} == set(slugs)
    errors = [(k, i.detail) for k, found in issues.items() for i in found if i.kind == "error"]
    assert errors == []


@pytest.mark.parametrize("game", sorted(_POLISHED_GAME_SCREENS_EN))
def test_polished_game_screens_have_no_text_issues_in_english(game: str, tmp_path) -> None:
    slugs = _POLISHED_GAME_SCREENS_EN[game]
    issues = render(tmp_path, lang="en", only=list(slugs))
    assert {key.split("/")[0] for key in issues} == set(slugs)
    problems = [
        (key, i.kind, i.text, i.detail)
        for key, found in issues.items()
        for i in found
        if _PRIMARY_BUTTON not in i.detail
    ]
    assert problems == []


_BATCH3_SLUGS = (*_BATCH3_EN_SLUGS, *_BATCH3_PL_ONLY_SLUGS)


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_batch3_gallery_entries_render(lang: str, tmp_path) -> None:
    slugs = _BATCH3_SLUGS if lang == "pl" else _BATCH3_EN_SLUGS
    issues = render(tmp_path, lang, only=list(slugs))
    assert {k.split("/")[0] for k in issues} == set(slugs)
    errors = [(k, i.detail) for k, found in issues.items() for i in found if i.kind == "error"]
    assert errors == []


def test_batch4_gallery_entries_render(tmp_path) -> None:
    issues = render(tmp_path, "pl", only=list(_BATCH4_SLUGS))
    assert {k.split("/")[0] for k in issues} == set(_BATCH4_SLUGS)
    errors = [(k, i.detail) for k, found in issues.items() for i in found if i.kind == "error"]
    assert errors == []


def test_batch5_gallery_entries_render(tmp_path) -> None:
    issues = render(tmp_path, "pl", only=list(_BATCH5_SLUGS))
    assert {k.split("/")[0] for k in issues} == set(_BATCH5_SLUGS)
    errors = [(k, i.detail) for k, found in issues.items() for i in found if i.kind == "error"]
    assert errors == []


def test_batch6_gallery_entries_render(tmp_path) -> None:
    issues = render(tmp_path, "pl", only=list(_BATCH6_SLUGS))
    assert {k.split("/")[0] for k in issues} == set(_BATCH6_SLUGS)
    errors = [(k, i.detail) for k, found in issues.items() for i in found if i.kind == "error"]
    assert errors == []


def test_batch7_gallery_entries_render(tmp_path) -> None:
    issues = render(tmp_path, "pl", only=list(_BATCH7_SLUGS))
    assert {k.split("/")[0] for k in issues} == set(_BATCH7_SLUGS)
    errors = [(k, i.detail) for k, found in issues.items() for i in found if i.kind == "error"]
    assert errors == []
