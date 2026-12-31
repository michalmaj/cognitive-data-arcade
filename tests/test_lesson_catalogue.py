"""The shared lesson catalogue: the single source of lesson names and numbers."""

from __future__ import annotations

import json
from pathlib import Path

from cognitive_data_arcade.data.lesson_catalogue import (
    LESSONS,
    MODULES,
    lesson_by_num,
    lesson_label,
    row_of,
)
from cognitive_data_arcade.engine.badges import _MODULE_LESSONS
from cognitive_data_arcade.profile.manager import ProfileManager


def test_31_lessons_in_6_modules() -> None:
    assert len(LESSONS) == 31
    assert [len(m.lessons) for m in MODULES] == [5, 6, 4, 4, 6, 6]
    assert tuple(lesson for m in MODULES for lesson in m.lessons) == LESSONS
    assert all(lesson.module_idx == m.idx for m in MODULES for lesson in m.lessons)


def test_display_numbers_follow_course_order() -> None:
    assert [lesson.display_num for lesson in LESSONS] == list(range(1, 32))
    assert lesson_by_num(6).display_num == 5  # EDA Sandbox
    assert lesson_by_num(32).display_num == 30  # The Architect's Trial
    assert lesson_by_num(31).display_num == 31  # You Were the Dataset
    assert lesson_by_num(5) is None
    assert row_of(5) is None and row_of(None) is None and row_of(32) == 29
    assert lesson_label(6) == "05" and lesson_label(32) == "30" and lesson_label(99) == "99"


def test_lesson_types_are_valid() -> None:
    assert all(lesson.type in ("arcade", "lab", "puzzle") for lesson in LESSONS)


def test_membership_agrees_with_badges_and_export(tmp_path: Path) -> None:
    assert [{lesson.num for lesson in m.lessons} for m in MODULES] == [
        set(group) for group in _MODULE_LESSONS
    ]
    pm = ProfileManager(tmp_path / "p.json")
    for lesson in MODULES[5].lessons:
        pm.complete_lesson(lesson.num)
    pm.export_progress(tmp_path / "out.json")
    data = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    for m in MODULES:
        done = len(m.lessons) if m.idx == 5 else 0
        assert data["module_completion"][str(m.idx + 1)] == {"done": done, "total": len(m.lessons)}


def test_module_names_and_titles() -> None:
    assert [m.name("pl") for m in MODULES] == [
        "Dane i podstawy",
        "Eksperymenty kognitywne",
        "Statystyka",
        "Machine learning",
        "Język i NLP",
        "Sieci, etyka i finał",
    ]
    assert MODULES[1].title("pl") == "Moduł 2 · Eksperymenty kognitywne"
    assert MODULES[4].title("en") == "Module 5 · Language & NLP"


def test_descriptions_use_real_dashes() -> None:
    for lesson in LESSONS:
        for text in (lesson.desc_pl, lesson.desc_en):
            assert text.strip()
            assert " - " not in text
            assert not any(line.rstrip().endswith(" -") for line in text.split("\n"))
        assert lesson.desc("pl") == lesson.desc_pl and lesson.desc("en") == lesson.desc_en


# ── Learning goals ──────────────────────────────────────────────────────────


def _goal_params():
    import pytest

    return pytest.mark.parametrize("lesson", LESSONS, ids=[lesson.name for lesson in LESSONS])


def test_goals_cover_exactly_the_course() -> None:
    from cognitive_data_arcade.data.lesson_catalogue import _GOALS

    assert set(_GOALS) == {lesson.num for lesson in LESSONS}


@_goal_params()
def test_lesson_has_three_clean_goals(lesson) -> None:
    for lang in ("pl", "en"):
        goals = lesson.goals(lang)
        assert len(goals) == 3 and len(set(goals)) == 3, (lang, goals)
        for g in goals:
            assert g == g.strip() and g and g[0].isupper() and not g.endswith("."), (lang, g)
            assert "  " not in g and "\n" not in g, (lang, g)


@_goal_params()
def test_goal_fits_two_menu_lines(lesson) -> None:
    import pygame

    from cognitive_data_arcade.ui.learning_goals import goal_lines

    pygame.init()
    for lang in ("pl", "en"):
        for g in lesson.goals(lang):
            assert len(goal_lines(g, 560)) <= 2, (lang, g)


@_goal_params()
def test_polish_goals_are_not_gendered(lesson) -> None:
    import re

    for g in lesson.goals("pl"):
        assert not re.search(r"\w(łeś|łaś)\b", g), g


@_goal_params()
def test_goals_read_under_both_headings(lesson) -> None:
    """Each goal follows "Czego się nauczysz" / "What you'll learn" and still makes sense
    under the summary's self-check: no perfective or stative verbs like "Zobaczyć",
    "Zmierzyć", "Znać" or "Know"."""
    awkward = {"pl": ("Znać", "Zobaczyć", "Zmierzyć"), "en": ("Know",)}
    for lang, verbs in awkward.items():
        for g in lesson.goals(lang):
            assert g.split()[0].rstrip(",") not in verbs, (lang, g)
