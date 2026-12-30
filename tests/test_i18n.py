from cognitive_data_arcade.engine.badges import BADGE_REGISTRY
from cognitive_data_arcade.engine.i18n import (
    EN,
    PL,
    get_strings,
    level_progress,
    level_title,
)


def test_get_strings_pl_returns_pl() -> None:
    assert get_strings("pl") is PL


def test_get_strings_en_returns_en() -> None:
    assert get_strings("en") is EN


def test_get_strings_unknown_returns_en() -> None:
    assert get_strings("fr") is EN


def test_en_and_pl_have_different_menu_subtitle() -> None:
    assert EN.menu_subtitle != PL.menu_subtitle


def test_en_language_field() -> None:
    assert EN.language == "en"


def test_pl_language_field() -> None:
    assert PL.language == "pl"


def test_all_badge_ids_in_en_badge_names() -> None:
    for badge in BADGE_REGISTRY:
        assert badge.badge_id in EN.badge_names, f"Missing EN name for {badge.badge_id}"


def test_all_badge_ids_in_pl_badge_names() -> None:
    for badge in BADGE_REGISTRY:
        assert badge.badge_id in PL.badge_names, f"Missing PL name for {badge.badge_id}"


def test_level_title_boundaries_en() -> None:
    assert level_title(0, EN) == EN.level_seedling
    assert level_title(499, EN) == EN.level_seedling
    assert level_title(500, EN) == EN.level_explorer
    assert level_title(1500, EN) == EN.level_analyst
    assert level_title(3000, EN) == EN.level_scientist
    assert level_title(5000, EN) == EN.level_hacker
    assert level_title(9999, EN) == EN.level_hacker


def test_level_title_boundaries_pl() -> None:
    assert level_title(0, PL) == PL.level_seedling
    assert level_title(499, PL) == PL.level_seedling
    assert level_title(500, PL) == PL.level_explorer
    assert level_title(1500, PL) == PL.level_analyst
    assert level_title(3000, PL) == PL.level_scientist
    assert level_title(5000, PL) == PL.level_hacker


def test_level_progress_in_first_level() -> None:
    current, total = level_progress(0)
    assert current == 0
    assert total == 500


def test_level_progress_mid_level() -> None:
    current, total = level_progress(750)
    assert current == 250  # 750 - 500
    assert total == 1000  # 1500 - 500


def test_level_progress_at_max_level() -> None:
    current, total = level_progress(5000)
    assert current == 1
    assert total == 1


def test_level_progress_above_max_level() -> None:
    current, total = level_progress(9999)
    assert current == 1
    assert total == 1


def test_en_rt_strings_are_non_trivial() -> None:
    assert len(EN.rt_instructions) > 20
    assert len(EN.rt_too_early) > 2
    assert len(EN.rt_between_blocks) > 10
    assert len(EN.rt_get_ready) > 2
    assert len(EN.rt_key_react) == 2
    assert len(EN.rt_too_slow) > 2
    assert "\n" in EN.rt_instructions


def test_pl_rt_strings_are_non_trivial() -> None:
    assert len(PL.rt_instructions) > 20
    assert len(PL.rt_too_early) > 2
    assert len(PL.rt_between_blocks) > 10
    assert len(PL.rt_get_ready) > 2
    assert len(PL.rt_key_react) == 2
    assert len(PL.rt_too_slow) > 2
    assert "\n" in PL.rt_instructions


def test_en_and_pl_rt_strings_differ() -> None:
    assert EN.rt_instructions != PL.rt_instructions
    assert EN.rt_too_early != PL.rt_too_early
    assert EN.rt_between_blocks != PL.rt_between_blocks
    assert EN.rt_get_ready != PL.rt_get_ready
    assert EN.rt_key_react != PL.rt_key_react
    assert EN.rt_too_slow != PL.rt_too_slow


def test_en_has_analysis_strings() -> None:
    assert len(EN.analysis_title) > 5
    assert EN.summary_key_analysis[0] == PL.summary_key_analysis[0] == "S"
    assert len(EN.label_median_rt) > 2
    assert len(EN.picker_title) > 2
    assert len(EN.picker_no_sessions) > 10


def test_pl_has_analysis_strings() -> None:
    assert len(PL.analysis_title) > 5
    assert len(PL.picker_no_sessions) > 10


def test_en_and_pl_analysis_strings_differ() -> None:
    assert EN.analysis_title != PL.analysis_title
    assert EN.picker_no_sessions != PL.picker_no_sessions
    assert EN.chart_rt_axis != PL.chart_rt_axis
    assert EN.stat_min_rt != PL.stat_min_rt


def test_en_has_stroop_strings() -> None:
    assert len(EN.stroop_title) > 3
    assert len(EN.stroop_instructions) > 20
    assert "\n" in EN.stroop_instructions
    assert len(EN.stroop_hint_ink) > 5
    assert len(EN.stroop_too_slow) > 2
    assert len(EN.label_facilitation) > 3
    assert len(EN.label_interference) > 3
    assert len(EN.label_stroop_effect) > 3
    assert len(EN.stroop_picker_title) > 5
    assert len(EN.stroop_picker_no_sessions) > 10


def test_pl_has_stroop_strings() -> None:
    assert len(PL.stroop_title) > 3
    assert len(PL.stroop_instructions) > 20
    assert len(PL.stroop_picker_no_sessions) > 10


def test_en_and_pl_stroop_strings_differ() -> None:
    assert EN.stroop_title != PL.stroop_title
    assert EN.stroop_instructions != PL.stroop_instructions
    assert EN.stroop_picker_no_sessions != PL.stroop_picker_no_sessions


def test_en_and_pl_have_options_fullscreen_string() -> None:
    assert len(EN.options_fullscreen) > 3
    assert len(PL.options_fullscreen) > 3
    assert EN.options_fullscreen != PL.options_fullscreen


def test_strings_has_menu_topbar_fields():
    from cognitive_data_arcade.engine.i18n import EN

    assert hasattr(EN, "menu_topbar_subtitle")
    assert hasattr(EN, "menu_lang_badge")
    assert hasattr(EN, "menu_lesson_prefix")
    assert hasattr(EN, "menu_hintbar_items")


def test_menu_hintbar_items_are_9_key_label_pairs():
    from cognitive_data_arcade.engine.i18n import EN, PL

    for strings in (EN, PL):
        assert len(strings.menu_hintbar_items) == 9
        assert all(len(pair) == 2 for pair in strings.menu_hintbar_items)
    assert [k for k, _ in EN.menu_hintbar_items] == [k for k, _ in PL.menu_hintbar_items]
    assert PL.menu_hintbar_items[1:3] == (("←→", "zwiń/rozwiń"), ("+−", "wszystko"))
    assert EN.menu_hintbar_items[1:3] == (("←→", "collapse/expand"), ("+−", "all"))


def test_goal_headings() -> None:
    assert (PL.goals_heading, PL.goals_check_heading) == (
        "Czego się nauczysz",
        "Sprawdź, czy umiesz",
    )
    assert (EN.goals_heading, EN.goals_check_heading) == (
        "What you'll learn",
        "Check that you can",
    )
