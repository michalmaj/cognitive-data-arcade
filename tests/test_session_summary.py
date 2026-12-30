from pathlib import Path

import pygame

from cognitive_data_arcade.engine.badges import SessionResult
from cognitive_data_arcade.engine.i18n import PL
from cognitive_data_arcade.profile.manager import Profile, ProfileManager
from cognitive_data_arcade.ui.session_summary import SessionSummaryScene


def _make_session(task_name: str = "reaction_time") -> SessionResult:
    return SessionResult(
        task_name=task_name,
        participant_id="p1",
        session_id="s1",
        total_trials=20,
        correct_trials=18,
        avg_reaction_time_ms=280.0,
        min_reaction_time_ms=200.0,
        max_reaction_time_ms=400.0,
        arcade_points_earned=70,
        science_points_earned=0,
    )


def _make_profile(ap: int = 0) -> Profile:
    return Profile(
        alias="tester",
        device_uuid="x",
        arcade_points=ap,
        science_points=0,
        badges=[],
        completed_lessons=[],
        language="pl",
    )


def _make_scene(
    tmp_path: Path,
    new_badge_ids: list[str] | None = None,
    task_name: str = "reaction_time",
) -> SessionSummaryScene:
    pygame.init()
    pm = ProfileManager(tmp_path / "profile.json")
    profile_before = _make_profile(ap=200)
    profile_after = _make_profile(ap=270)
    return SessionSummaryScene(
        session=_make_session(task_name=task_name),
        new_badge_ids=new_badge_ids or [],
        profile_before=profile_before,
        profile_after=profile_after,
        strings=PL,
        profile_manager=pm,
    )


def test_session_summary_is_not_done_initially(tmp_path: Path) -> None:
    scene = _make_scene(tmp_path)
    assert not scene.is_done()


def test_session_summary_space_key_is_done(tmp_path: Path) -> None:
    scene = _make_scene(tmp_path)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" "))
    assert scene.is_done()


def test_session_summary_esc_key_is_done(tmp_path: Path) -> None:
    scene = _make_scene(tmp_path)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    assert scene.is_done()


def test_session_summary_draw_does_not_crash(tmp_path: Path) -> None:
    pygame.init()
    surface = pygame.Surface((1024, 768))
    scene = _make_scene(tmp_path, new_badge_ids=["quick_reflex"])
    scene.draw(surface)


def test_session_summary_level_up_does_not_crash(tmp_path: Path) -> None:
    pygame.init()
    pm = ProfileManager(tmp_path / "profile.json")
    # before: 400 AP (Data Seedling), after: 600 AP (Data Explorer) — level changes
    profile_before = _make_profile(ap=400)
    profile_after = _make_profile(ap=600)
    scene = SessionSummaryScene(
        session=_make_session(),
        new_badge_ids=[],
        profile_before=profile_before,
        profile_after=profile_after,
        strings=PL,
        profile_manager=pm,
    )
    surface = pygame.Surface((1024, 768))
    scene.draw(surface)


def test_session_summary_next_scene_initially_none(tmp_path: Path) -> None:
    scene = _make_scene(tmp_path)
    assert scene.next_scene() is None


def test_session_summary_next_scene_after_space_is_menu(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.menu import LessonMenuScene

    scene = _make_scene(tmp_path)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" "))
    assert isinstance(scene.next_scene(), LessonMenuScene)


def test_session_summary_p_key_transitions_to_profile(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.profile_screen import ProfileScene

    scene = _make_scene(tmp_path)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_p, mod=0, unicode="p"))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), ProfileScene)


def test_reflection_scene_shown_for_big_data_map(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.reflection_scene import ReflectionScene

    scene = _make_scene(tmp_path, task_name="big_data_map")
    space = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ")
    scene.handle_event(space)
    assert scene.is_done()
    next_s = scene.next_scene()
    assert isinstance(next_s, ReflectionScene), f"Expected ReflectionScene, got {type(next_s)}"


def test_no_reflection_for_reaction_time(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.menu import LessonMenuScene

    scene = _make_scene(tmp_path, task_name="reaction_time")
    space = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ")
    scene.handle_event(space)
    next_s = scene.next_scene()
    assert isinstance(next_s, LessonMenuScene), f"Expected LessonMenuScene, got {type(next_s)}"


def test_reflection_scene_shown_for_correlation_trap(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.reflection_scene import ReflectionScene

    scene = _make_scene(tmp_path, task_name="correlation_trap")
    space = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ")
    scene.handle_event(space)
    assert scene.is_done()
    next_s = scene.next_scene()
    assert isinstance(next_s, ReflectionScene), f"Expected ReflectionScene, got {type(next_s)}"


def test_reflection_scene_shown_for_text_tokenizer_lab(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.reflection_scene import ReflectionScene

    scene = _make_scene(tmp_path, task_name="text_tokenizer_lab")
    space = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ")
    scene.handle_event(space)
    assert scene.is_done()
    next_s = scene.next_scene()
    assert isinstance(next_s, ReflectionScene), f"Expected ReflectionScene, got {type(next_s)}"


def test_lesson_marked_complete_on_session_summary_init(tmp_path: Path) -> None:
    """complete_lesson must be called when session summary is created, not on launch."""
    pm = ProfileManager(tmp_path / "profile.json")
    profile_before = _make_profile()
    profile_after = _make_profile(ap=70)
    pygame.init()
    SessionSummaryScene(
        session=_make_session(task_name="reaction_time"),
        new_badge_ids=[],
        profile_before=profile_before,
        profile_after=profile_after,
        strings=PL,
        profile_manager=pm,
    )
    profile = pm.load()
    assert 2 in profile.completed_lessons


def test_lesson_not_marked_for_unknown_task_name(tmp_path: Path) -> None:
    """Unknown task names must not crash and must not mark any lesson."""
    pm = ProfileManager(tmp_path / "profile.json")
    profile_before = _make_profile()
    profile_after = _make_profile()
    pygame.init()
    SessionSummaryScene(
        session=_make_session(task_name="unknown_task"),
        new_badge_ids=[],
        profile_before=profile_before,
        profile_after=profile_after,
        strings=PL,
        profile_manager=pm,
    )
    profile = pm.load()
    assert profile.completed_lessons == []


def test_all_mapped_tasks_mark_correct_lesson(tmp_path: Path) -> None:
    """Spot-check a sample of _TASK_LESSON_MAP entries."""
    from cognitive_data_arcade.ui.session_summary import _TASK_LESSON_MAP

    samples = [
        ("stroop", 7),
        ("flanker", 8),
        ("distribution_playground", 13),
        ("architects_trial", 32),
    ]
    for task_name, expected_lesson in samples:
        pm = ProfileManager(tmp_path / f"profile_{task_name}.json")
        pygame.init()
        SessionSummaryScene(
            session=_make_session(task_name=task_name),
            new_badge_ids=[],
            profile_before=_make_profile(),
            profile_after=_make_profile(),
            strings=PL,
            profile_manager=pm,
        )
        profile = pm.load()
        assert expected_lesson in profile.completed_lessons, (
            f"{task_name} did not mark L{expected_lesson}"
        )
    assert len(_TASK_LESSON_MAP) == 30, "Map must cover exactly 30 lessons (L03 handled separately)"


def test_eyebrow_names_the_lesson(tmp_path: Path) -> None:
    from cognitive_data_arcade.engine.i18n import EN

    assert _make_scene(tmp_path)._eyebrow_text() == "Lekcja 02 · Reaction Time Lab"
    eld = _make_scene(tmp_path, task_name="event_log_detective")
    eld._strings = EN
    assert eld._eyebrow_text() == "Lesson 03 · Event Log Detective"
    assert _make_scene(tmp_path, task_name="unknown_task")._eyebrow_text() is None


def test_unmeasured_reaction_time_shows_a_dash(tmp_path: Path) -> None:
    scene = _make_scene(tmp_path)
    assert scene._avg_rt_text() == "280 ms"
    from dataclasses import replace

    scene._session = replace(scene._session, avg_reaction_time_ms=0.0)
    assert scene._avg_rt_text() == "—"


def test_title_is_sentence_case() -> None:
    from cognitive_data_arcade.engine.i18n import EN

    assert PL.session_complete == "Sesja zakończona"
    assert EN.session_complete == "Session complete"


def test_subtitle_and_empty_badges_are_sentences() -> None:
    from cognitive_data_arcade.engine.i18n import EN

    assert PL.session_subtitle == "Oto, co dziś zrobił Twój mózg"
    assert EN.session_subtitle == "Here's what your brain did today"
    assert PL.label_no_new_badges == "Brak nowych odznak w tej sesji"
    assert EN.label_no_new_badges == "No new badges this session"


def test_chart_uses_polish_axis_labels(tmp_path: Path, monkeypatch) -> None:
    from cognitive_data_arcade.ui import analysis_layout
    from cognitive_data_arcade.ui.analysis_scene import AnalysisScene

    figures = []
    real = analysis_layout.figure_to_surface

    def spy(fig, size):
        figures.append(fig)
        return real(fig, size)

    monkeypatch.setattr(analysis_layout, "figure_to_surface", spy)
    csv_path = tmp_path / "rt.csv"
    csv_path.write_text(
        "participant_id,session_id,trial_id,task_name,condition,stimulus,expected_response,"
        "actual_response,correct,reaction_time_ms,timestamp\n"
        "p1,s1,1,reaction_time,simple,circle,space,space,True,250.0,2026-01-01\n"
        "p1,s1,2,reaction_time,simple,circle,space,space,True,310.0,2026-01-01\n",
        encoding="utf-8",
    )
    pygame.init()
    pm = ProfileManager(tmp_path / "profile.json")
    scene = SessionSummaryScene(
        session=_make_session(),
        new_badge_ids=[],
        profile_before=_make_profile(ap=200),
        profile_after=_make_profile(ap=270),
        strings=PL,
        profile_manager=pm,
        csv_path=csv_path,
    )
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s, mod=0, unicode="s"))
    assert isinstance(scene.next_scene(), AnalysisScene)
    assert figures and figures[0].axes[0].get_xlabel() == PL.chart_rt_axis
    assert figures[0].axes[0].get_ylabel() == PL.stat_count_axis


def test_closing_the_analysis_returns_to_a_live_summary(tmp_path: Path) -> None:
    from cognitive_data_arcade.ui.menu import LessonMenuScene

    csv_path = tmp_path / "rt.csv"
    csv_path.write_text(
        "participant_id,session_id,trial_id,task_name,condition,stimulus,expected_response,"
        "actual_response,correct,reaction_time_ms,timestamp\n"
        "p1,s1,1,reaction_time,simple,circle,space,space,True,250.0,2026-01-01\n",
        encoding="utf-8",
    )
    pygame.init()
    scene = SessionSummaryScene(
        session=_make_session(),
        new_badge_ids=[],
        profile_before=_make_profile(ap=200),
        profile_after=_make_profile(ap=270),
        strings=PL,
        profile_manager=ProfileManager(tmp_path / "profile.json"),
        csv_path=csv_path,
    )
    esc = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode="\x1b")
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s, mod=0, unicode="s"))
    analysis = scene.next_scene()
    analysis.handle_event(esc)
    assert analysis.next_scene() is scene
    # The game loop would bounce straight back to the analysis if the summary stayed done.
    assert not scene.is_done()
    scene.handle_event(esc)
    assert isinstance(scene.next_scene(), LessonMenuScene)


def test_go_no_go_and_n_back_mark_their_lessons(tmp_path: Path) -> None:
    """The games send "gono" and "nback"; the summary must map those names to L09/L10."""
    for task_name, expected_lesson in (("gono", 9), ("nback", 10)):
        pm = ProfileManager(tmp_path / f"profile_{task_name}.json")
        pygame.init()
        SessionSummaryScene(
            session=_make_session(task_name=task_name),
            new_badge_ids=[],
            profile_before=_make_profile(),
            profile_after=_make_profile(),
            strings=PL,
            profile_manager=pm,
        )
        assert expected_lesson in pm.load().completed_lessons, (
            f"{task_name} did not mark L{expected_lesson}"
        )


def test_every_task_name_a_game_sends_names_a_lesson() -> None:
    """Each task_name literal in the game code must be known to the summary's maps."""
    import re

    from cognitive_data_arcade.ui.session_summary import _TASK_LESSON_MAP, _TITLE_ONLY_TASKS

    src = Path(__file__).resolve().parents[1] / "src" / "cognitive_data_arcade"
    pattern = re.compile(r'task_name\s*=\s*"([a-z_]+)"')
    sent = {name for path in src.rglob("*.py") for name in pattern.findall(path.read_text())}
    assert len(sent) == 31
    unknown = sent - set(_TASK_LESSON_MAP) - set(_TITLE_ONLY_TASKS)
    assert not unknown, f"task names with no lesson: {sorted(unknown)}"


# ── Learning goals (self-check) ─────────────────────────────────────────────

import pytest  # noqa: E402

from cognitive_data_arcade.ui.session_summary import (  # noqa: E402
    _TASK_LESSON_MAP,
    _TITLE_ONLY_TASKS,
)


@pytest.mark.parametrize("task", sorted({**_TASK_LESSON_MAP, **_TITLE_ONLY_TASKS}))
def test_goals_shown_for_every_lesson_task(task: str, tmp_path: Path) -> None:
    scene = _make_scene(tmp_path, task_name=task)
    scene.draw(pygame.Surface((1024, 768)))
    assert scene._goals_rect is not None and scene._goals_rect.height > 0


def test_no_goals_for_an_unknown_task(tmp_path: Path) -> None:
    scene = _make_scene(tmp_path, task_name="unknown_task")
    scene.draw(pygame.Surface((1024, 768)))
    assert scene._goals_rect is None


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_goals_fit_with_two_badge_rows_and_level_up(lang: str, tmp_path: Path) -> None:
    from cognitive_data_arcade.engine.i18n import get_strings

    pygame.init()
    s = get_strings(lang)

    def goals_with(badges: list[str]) -> pygame.Rect:
        scene = SessionSummaryScene(
            session=_make_session(task_name="you_were_the_dataset"),
            new_badge_ids=badges,
            profile_before=_make_profile(ap=400),
            profile_after=_make_profile(ap=600),
            strings=s,
            profile_manager=ProfileManager(tmp_path / f"profile_{len(badges)}.json"),
        )
        scene.draw(pygame.Surface((1024, 768)))
        assert scene._goals_rect is not None
        return scene._goals_rect

    one_row = goals_with(list(s.badge_names)[:1])
    g = goals_with(list(s.badge_names) * 2)  # enough chips to wrap to a second row
    assert g.top > one_row.top
    assert g.bottom <= 740 - 24 and g.left == (1024 - 760) // 2 and g.width == 760


def test_summary_uses_the_check_heading(monkeypatch, tmp_path: Path) -> None:
    from cognitive_data_arcade.data.lesson_catalogue import lesson_by_num
    from cognitive_data_arcade.ui import session_summary

    seen: list[tuple[str, tuple[str, ...]]] = []
    real = session_summary.draw_goals

    def record(surface, pos, width, heading, goals):
        seen.append((heading, tuple(goals)))
        return real(surface, pos, width, heading, goals)

    monkeypatch.setattr(session_summary, "draw_goals", record)
    _make_scene(tmp_path).draw(pygame.Surface((1024, 768)))
    lesson = lesson_by_num(2)
    assert lesson is not None
    assert seen == [(PL.goals_check_heading, lesson.goals("pl"))]
