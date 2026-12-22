"""Every screen shows the same lesson number as the menu (the catalogue's display number)."""

from __future__ import annotations

from cognitive_data_arcade.data.lesson_catalogue import MODULES, lesson_by_num
from cognitive_data_arcade.engine.i18n import EN, PL
from cognitive_data_arcade.games.big_data_map.concept_data import CONCEPT_NODES, DISPLAY_NUM
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.module_runner_scene import ModuleRunnerScene
from cognitive_data_arcade.ui.quiz_scene import QuizScene


def test_concept_map_numbers_match_catalogue() -> None:
    for node in CONCEPT_NODES:
        lesson = lesson_by_num(node.lesson_num)
        assert lesson is not None
        assert DISPLAY_NUM[node.lesson_num] == lesson.display_num
    assert DISPLAY_NUM[32] == 30 and DISPLAY_NUM[31] == 31


def test_module_runner_shows_display_numbers(tmp_path) -> None:
    runner = ModuleRunnerScene(5, ProfileManager(tmp_path / "p.json"), PL)
    labels = [runner._step_label(lesson) for lesson in MODULES[5].lessons]
    assert labels == ["26", "27", "28", "29", "30", "31"]
    first = ModuleRunnerScene(0, ProfileManager(tmp_path / "q.json"), PL)
    lesson_6 = lesson_by_num(6)
    assert lesson_6 is not None
    assert first._step_label(lesson_6) == "05"


def test_quiz_header_uses_display_number(tmp_path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    assert QuizScene(6, pm, PL, back_scene=None)._header_text().startswith("Lekcja 05")
    assert QuizScene(32, pm, EN, back_scene=None)._header_text().startswith("Lesson 30")


def test_concept_map_ring_follows_course_order() -> None:
    assert [DISPLAY_NUM[node.lesson_num] for node in CONCEPT_NODES] == list(range(1, 32))


def test_you_were_the_dataset_prerequisites_use_course_numbers() -> None:
    from cognitive_data_arcade.games.you_were_the_dataset.profile_loader import REQUIRED_GAMES

    assert list(REQUIRED_GAMES.values()) == [
        "L02 Reaction Time Lab",
        "L06 Stroop Challenge",
        "L07 Flanker Arena",
        "L08 Go/No-Go Guard",
        "L09 N-Back Memory Grid",
    ]


def test_home_prompt_cites_correlation_trap_by_course_number() -> None:
    from cognitive_data_arcade.data.home_prompts import HOME_PROMPTS

    correlation_trap = lesson_by_num(14)
    assert correlation_trap is not None and correlation_trap.display_num == 13
    assert "lekcji 13" in HOME_PROMPTS[2]["pl"] and "lesson 13" in HOME_PROMPTS[2]["en"]


def test_cognitive_dashboard_subtitle_uses_course_number(tmp_path) -> None:
    from cognitive_data_arcade.games.cognitive_dashboard.mode_scene import (
        CognitiveDashboardModeScene,
    )

    scene = CognitiveDashboardModeScene(ProfileManager(tmp_path / "p.json"), PL)
    assert scene._subtitle_text().startswith("Lekcja 11")
