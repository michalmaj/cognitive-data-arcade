from __future__ import annotations

import types
from collections.abc import Mapping
from dataclasses import dataclass

_THRESHOLDS = [0, 500, 1500, 3000, 5000]

_BADGE_NAMES_EN: dict[str, str] = {
    "quick_reflex": "Quick Reflex",
    "sharpshooter": "Sharpshooter",
    "high_accuracy": "High Accuracy",
    "clean_data": "Clean Data",
    "first_game": "First Game",
}

_BADGE_NAMES_PL: dict[str, str] = {
    "quick_reflex": "Błyskawiczny",
    "sharpshooter": "Snajper",
    "high_accuracy": "Wysoka Celność",
    "clean_data": "Czyste Dane",
    "first_game": "Pierwsza Gra",
}


@dataclass(frozen=True)
class Strings:
    language: str
    # Menu
    menu_title: str
    menu_subtitle: str
    # Session summary
    session_complete: str
    session_subtitle: str
    label_arcade_points: str
    label_science_points: str
    label_accuracy: str
    label_avg_rt: str
    label_new_badges: str
    label_no_new_badges: str
    hint_space: str
    summary_key_hints: tuple[tuple[str, str], ...]
    summary_key_analysis: tuple[str, str]
    label_level_up: str
    # Profile screen
    profile_title: str
    label_lessons: str
    label_badges_earned: str
    label_back: str
    label_edit_alias: str
    label_reset: str
    label_syllabus: str
    label_export: str
    label_daily: str
    daily_title: str
    daily_subtitle: str
    daily_correct: str
    daily_wrong: str
    daily_correct_was: str
    daily_summary_score: str
    daily_streak_label: str
    # Level titles (include emoji)
    level_seedling: str
    level_explorer: str
    level_analyst: str
    level_scientist: str
    level_hacker: str
    # Badge names keyed by badge_id
    badge_names: Mapping[str, str]
    # Reaction Time Lab
    rt_instructions: str
    rt_too_early: str
    rt_between_blocks: str
    rt_get_ready: str
    rt_key_react: tuple[str, str]
    rt_trial_fmt: str
    rt_too_slow: str
    # Analysis
    analysis_title: str
    label_median_rt: str
    stat_min_rt: str
    stat_correct_trials: str
    chart_rt_axis: str
    picker_title: str
    picker_no_sessions: str
    # Stroop Challenge
    stroop_title: str
    stroop_instructions: str
    stroop_hint_ink: str
    flanker_hint_keys: tuple[tuple[str | tuple[str, ...], str], ...]
    gono_hint_keys: tuple[tuple[str | tuple[str, ...], str], ...]
    stroop_too_slow: str
    label_facilitation: str
    label_interference: str
    label_stroop_effect: str
    stroop_picker_title: str
    stroop_picker_no_sessions: str
    # Shared by the module-2 games: start / continue key hints, break screens
    start_key_hint: tuple[str, str]
    or_click: str
    block_break_title: str
    block_progress_fmt: str
    block_break_hints: tuple[tuple[str, str], ...]
    # Session lists (Reaction Time and Stroop pickers)
    session_list_key_hints: tuple[tuple[str, str], ...]
    col_date: str
    col_mean_rt: str
    col_accuracy: str
    col_distribution: str
    # Analysis screens (shared layout)
    analysis_eyebrow_fmt: str
    analysis_session_title: str
    analysis_key_hints: tuple[tuple[str | tuple[str, ...], str], ...]
    cond_congruent: str
    cond_neutral: str
    cond_incongruent: str
    stat_mean_rt_of: str
    stat_accuracy_of: str
    chart_mean_rt_axis: str
    stat_accuracy_overall: str
    stat_flanker_effect: str
    vs_feature: str
    vs_conjunction: str
    stat_search_cost: str
    gono_hits: str
    gono_misses: str
    gono_false_alarms: str
    gono_correct_rejections: str
    stat_count_axis: str
    stat_hit_rate: str
    stat_fa_rate: str
    stat_hit_rt: str
    stat_n_level: str
    stat_trials: str
    chart_block: str
    chart_n_progression: str
    # Pause menu
    pause_title: str
    pause_restart: str
    pause_how_to_play: str
    pause_keyref: str
    pause_quit: str
    pause_hint_resume: str
    pause_hint_esc_back: str
    # How to play screen
    howtoplay_controls: str
    howtoplay_start: str
    howtoplay_start_key: str
    howtoplay_back: str
    howtoplay_back_to_menu: str
    # Learning goals (menu panel, how-to-play, session summary)
    goals_heading: str
    goals_check_heading: str
    # N-Back Level Scene
    nback_level_title: str
    nback_level_1: str
    nback_level_2: str
    nback_level_3: str
    nback_level_adaptive: str
    nback_level_descs: tuple[str, str, str, str]
    nback_hint_keys: tuple[tuple[str, str], ...]
    nback_block_done_fmt: str
    nback_position: str
    nback_letter: str
    # Difficulty picker scenes
    picker_session: str
    picker_difficulty: str
    level_quick: str
    level_standard: str
    level_full: str
    level_easy: str
    level_medium: str
    level_hard: str
    level_trials_suffix: str
    stroop_easy_desc: str
    stroop_medium_desc: str
    stroop_hard_desc: str
    flanker_easy_desc: str
    flanker_medium_desc: str
    flanker_hard_desc: str
    gono_easy_desc: str
    gono_medium_desc: str
    gono_hard_desc: str
    level_hint: str
    level_key_hints: tuple[tuple[str, str], ...]
    level_key_hints_single: tuple[tuple[str, str], ...]
    level_play: str
    # Options scene
    pause_options: str
    options_title: str
    options_music: str
    options_sfx: str
    options_fullscreen: str
    options_tutorial: str
    options_hint: str
    # Lesson reader
    lesson_theory: str
    lesson_notes: str
    lesson_tasks: str
    reader_menu: str
    reader_contents: str
    reader_back: str
    reader_next: str
    reader_position_fmt: str
    reader_task_fmt: str
    # Popups
    label_play_game: str
    label_theory_lesson: str
    label_esc_close: str
    # Menu redesign
    menu_topbar_subtitle: str
    menu_lang_badge: str
    menu_lesson_prefix: str
    menu_hintbar_items: tuple
    menu_module_progress_fmt: str
    menu_play_module: str
    menu_lessons_few_fmt: str
    menu_lessons_many_fmt: str
    menu_streak_one: str
    menu_streak_many: str
    menu_continue_label: str
    menu_expand_all: str
    menu_collapse_all: str
    menu_type_arcade: str
    menu_type_lab: str
    menu_type_puzzle: str
    menu_tag_done: str
    # Event Log Detective
    eld_hint_key: tuple[str, str]
    eld_report_title: str
    eld_score_fmt: str
    eld_play_again: tuple[tuple[str, str], ...]
    eld_consequence_fmt: str
    eld_correct_choice_fmt: str
    eld_confirm_hint: tuple[tuple[str, str], ...]
    # Intro screen
    intro_hint: str
    # App tutorial
    app_tutorial_title: str
    app_tutorial_nav: str
    app_tutorial_module: str
    app_tutorial_expand_all: str
    app_tutorial_enter: str
    app_tutorial_theory: str
    app_tutorial_profile: str
    app_tutorial_options: str
    app_tutorial_hint: str
    # Data Quality Lab (lessons 04+05)
    data_cleaning_title: str
    data_cleaning_intro: str
    data_cleaning_done_btn: tuple[str, str]
    data_cleaning_report_title: str
    # Data Quality Lab - difficulty & legend
    difficulty_label: str
    difficulty_easy: str
    difficulty_medium: str
    difficulty_hard: str
    difficulty_easy_desc: str
    difficulty_medium_desc: str
    difficulty_hard_desc: str
    legend_title: str
    legend_col_participant_id: str
    legend_col_session: str
    legend_col_trial: str
    legend_col_rt_ms: str
    legend_col_accuracy: str
    hint_key_legend: tuple[str, str]
    hint_key_hints: tuple[str, str]
    dq_row_fmt: str
    dq_fix_labels: tuple[str, str, str, str]
    dq_popup_hints: tuple[tuple[str, str], ...]
    dq_score_fmt: str
    dq_stat_labels: tuple[str, str, str, str]
    dq_before_after: tuple[str, str]
    dq_errors_fmt: str
    dq_found_fmt: str
    dq_report_hints: tuple[tuple[str, str], ...]


EN = Strings(
    language="en",
    menu_title="Cognitive Data Arcade",
    menu_subtitle="↑↓  navigate   O  options   T  theory   P  profile   L  lang: EN   Esc  quit",
    session_complete="Session complete",
    session_subtitle="Here's what your brain did today",
    label_arcade_points="Arcade Points",
    label_science_points="Science Points",
    label_accuracy="Accuracy",
    label_avg_rt="Avg RT",
    label_new_badges="New badges",
    label_no_new_badges="No new badges this session",
    hint_space="Space  continue",
    summary_key_hints=(("Space", "continue"), ("P", "profile"), ("Esc", "menu")),
    summary_key_analysis=("S", "analyse"),
    label_level_up="Level up!",
    profile_title="Profile",
    label_lessons="Lessons (31)",
    label_badges_earned="Badges",
    label_back="Esc  back",
    label_edit_alias="E  edit alias",
    label_reset="R  reset progress",
    label_syllabus="S  syllabus",
    label_export="X  export progress",
    label_daily="D  challenge",
    daily_title="Daily Challenge",
    daily_subtitle="5 questions · ~5 min",
    daily_correct="Correct!",
    daily_wrong="Wrong",
    daily_correct_was="Correct answer:",
    daily_summary_score="Score:",
    daily_streak_label="day streak",
    level_seedling="Data Seedling",
    level_explorer="Data Explorer",
    level_analyst="Data Analyst",
    level_scientist="Cognitive Scientist",
    level_hacker="Mind Hacker",
    badge_names=types.MappingProxyType(_BADGE_NAMES_EN),
    rt_instructions=(
        "Watch the centre circle.\n"
        "Press Space as fast as you can when it lights up.\n"
        "Ignore the other circles.\n"
        "\n"
        "Press Space to start."
    ),
    rt_too_early="Too early!",
    rt_between_blocks="Break — press Space to continue",
    rt_get_ready="Get ready…",
    rt_key_react=("Space", "react"),
    rt_trial_fmt="Trial {n} / {total}",
    rt_too_slow="Too slow",
    analysis_title="Reaction time analysis",
    label_median_rt="Median",
    stat_min_rt="Fastest RT",
    stat_correct_trials="Correct trials",
    chart_rt_axis="Reaction time (ms)",
    picker_title="Choose a session",
    picker_no_sessions="No sessions yet — play Reaction Time Lab first",
    stroop_title="Stroop Challenge",
    stroop_instructions=(
        "A word will appear in coloured ink.\n"
        "Press the key matching the INK COLOUR — ignore what the word says.\n"
        "\n"
        "Active colour keys are shown at the bottom of the screen.\n"
        "\n"
        "Press Space to start."
    ),
    stroop_hint_ink="Name the INK colour — ignore the word",
    flanker_hint_keys=((("←", "→"), "direction of the middle arrow"),),
    gono_hint_keys=(("Space", "green circle"), ((), "do nothing on red")),
    stroop_too_slow="Too slow",
    label_facilitation="Facilitation",
    label_interference="Interference",
    label_stroop_effect="Stroop effect",
    stroop_picker_title="Choose a Stroop session",
    stroop_picker_no_sessions="No sessions yet — play Stroop first",
    start_key_hint=("Space", "start"),
    or_click="or click",
    block_break_title="Break",
    block_progress_fmt="{done} / {total} trials done",
    block_break_hints=(("Space", "continue"),),
    session_list_key_hints=(("↑↓", "select"), ("Enter", "analysis"), ("Esc", "menu")),
    col_date="Date",
    col_mean_rt="Mean RT",
    col_accuracy="Accuracy",
    col_distribution="Distribution",
    analysis_eyebrow_fmt="Lesson {num} · {game}",
    analysis_session_title="Session analysis",
    analysis_key_hints=(("Esc", "back"), ((), "or click")),
    cond_congruent="congruent",
    cond_neutral="neutral",
    cond_incongruent="incongruent",
    stat_mean_rt_of="Mean RT — {cond}",
    stat_accuracy_of="Accuracy — {cond}",
    chart_mean_rt_axis="Mean RT (ms)",
    stat_accuracy_overall="Overall accuracy",
    stat_flanker_effect="Flanker effect",
    vs_feature="feature",
    vs_conjunction="conjunction",
    stat_search_cost="Conjunction cost",
    gono_hits="Hits",
    gono_misses="Misses",
    gono_false_alarms="False alarms",
    gono_correct_rejections="Correct rejections",
    stat_count_axis="Trials",
    stat_hit_rate="Hit rate",
    stat_fa_rate="False-alarm rate",
    stat_hit_rt="Mean hit RT",
    stat_n_level="N level",
    stat_trials="Trials",
    chart_block="Block",
    chart_n_progression="N level by block",
    pause_title="PAUSED",
    pause_restart="Restart",
    pause_how_to_play="How to play",
    pause_keyref="Quick ref",
    pause_quit="Quit",
    pause_hint_resume="Esc - resume",
    pause_hint_esc_back="Esc - back",
    howtoplay_controls="Controls",
    howtoplay_start="Let's go",
    howtoplay_start_key="Space",
    howtoplay_back="Back",
    howtoplay_back_to_menu="back to menu",
    goals_heading="What you'll learn",
    goals_check_heading="Check that you can",
    nback_level_title="N-Back Memory Grid",
    nback_level_1="1-back",
    nback_level_2="2-back",
    nback_level_3="3-back",
    nback_level_adaptive="Adaptive",
    nback_level_descs=("1 step back", "2 steps back", "3 steps back", "N follows your score"),
    nback_hint_keys=(("A", "position repeats"), ("L", "letter repeats")),
    nback_block_done_fmt="Block {n} / {total} complete",
    nback_position="position",
    nback_letter="letter",
    picker_session="Session",
    picker_difficulty="Difficulty",
    level_quick="Quick",
    level_standard="Standard",
    level_full="Full",
    level_easy="Easy",
    level_medium="Medium",
    level_hard="Hard",
    level_trials_suffix="trials",
    stroop_easy_desc="2 colors",
    stroop_medium_desc="3 colors",
    stroop_hard_desc="4 colors",
    flanker_easy_desc="3s window",
    flanker_medium_desc="2s window",
    flanker_hard_desc="1s window",
    gono_easy_desc="2s / 80% Go",
    gono_medium_desc="1s / 75% Go",
    gono_hard_desc="0.7s / 60% Go",
    level_hint="Enter play   Esc menu",
    level_key_hints=(("↑↓", "row"), ("←→", "change"), ("Esc", "menu")),
    level_key_hints_single=(("←→", "change"), ("Esc", "menu")),
    level_play="Play",
    pause_options="Options",
    options_title="Options",
    options_music="Music",
    options_sfx="SFX",
    options_fullscreen="Fullscreen",
    options_tutorial="Tutorial",
    options_hint="← / →  volume    Enter  toggle    F11  fullscreen    Esc  back",
    lesson_theory="Theory",
    lesson_notes="Notes",
    lesson_tasks="Tasks",
    reader_menu="Menu",
    reader_contents="Contents",
    reader_back="Back",
    reader_next="Next",
    reader_position_fmt="{section} · {pos} of {total}",
    reader_task_fmt="Task {pos} of {total}",
    label_play_game="Play",
    label_theory_lesson="Theory",
    label_esc_close="Esc - close",
    menu_topbar_subtitle="31 games · 6 modules",
    menu_lang_badge="EN",
    menu_lesson_prefix="Lesson",
    menu_hintbar_items=(
        ("↑↓", "select"),
        ("←→", "collapse/expand"),
        ("+−", "all"),
        ("Enter", "play"),
        ("T", "theory"),
        ("P", "profile"),
        ("S", "syllabus"),
        ("D", "daily challenge"),
        ("Esc", "quit"),
    ),
    menu_module_progress_fmt="{done} / {total} completed",
    menu_play_module="Play the whole module in order",
    menu_lessons_few_fmt="{n} lessons",
    menu_lessons_many_fmt="{n} lessons",
    menu_streak_one="1-day streak",
    menu_streak_many="{n}-day streak",
    menu_continue_label="Continue course:",
    menu_expand_all="Expand all",
    menu_collapse_all="Collapse all",
    menu_type_arcade="arcade",
    menu_type_lab="lab",
    menu_type_puzzle="puzzle",
    menu_tag_done="✓ completed",
    eld_hint_key=("H", "hint"),
    eld_report_title="Experiment report",
    eld_score_fmt="Score: {correct}/{total} ({diff} ×{mult}) = {pts} pts",
    eld_play_again=(("Enter", "summary"), ("Backspace", "choose experiment")),
    eld_consequence_fmt="If you choose {label}:",
    eld_correct_choice_fmt="Good choice! {label}:",
    eld_confirm_hint=(("Enter", "confirm"), ("Backspace", "change choice")),
    intro_hint="press any key",
    app_tutorial_title="How to use the menu",
    app_tutorial_nav="select lesson",
    app_tutorial_module="collapse / expand module",
    app_tutorial_expand_all="expand / collapse all",
    app_tutorial_enter="play or read theory",
    app_tutorial_theory="theory directly",
    app_tutorial_profile="profile and progress",
    app_tutorial_options="audio settings",
    app_tutorial_hint="Enter / Space - continue   Esc - skip",
    data_cleaning_title="Data Quality Lab",
    data_cleaning_intro=(
        "You received a raw dataset from an experiment. "
        "Find and fix the data quality issues before analysis."
    ),
    data_cleaning_done_btn=("F", "done — fix the errors"),
    data_cleaning_report_title="Cleaning report",
    difficulty_label="Difficulty",
    difficulty_easy="Easy",
    difficulty_medium="Medium",
    difficulty_hard="Hard",
    difficulty_easy_desc="15 rows · 3–6 errors · full hints",
    difficulty_medium_desc="50 rows · 15–20 errors · hints on H",
    difficulty_hard_desc="100 rows · 25–40 errors · no hints",
    legend_title="Column legend",
    legend_col_participant_id="participant_id — participant number (a whole number from 1)",
    legend_col_session="session — session number (a whole number)",
    legend_col_trial="trial — trial number within the session (1–3)",
    legend_col_rt_ms="rt_ms — reaction time in ms (usually 250–750)",
    legend_col_accuracy="accuracy — correctness as a fraction (0.00–1.00)",
    hint_key_legend=("L", "legend"),
    hint_key_hints=("H", "hints"),
    dq_row_fmt=(
        "Row: participant_id {pid} · session {session} · trial {trial} · "
        "rt_ms {rt} · accuracy {acc}"
    ),
    dq_fix_labels=(
        "Delete the row",
        "Replace with the column median",
        "Fix the format (divide by 100)",
        "Keep as is (it is fine)",
    ),
    dq_popup_hints=(("↑↓", "select"), ("Enter", "confirm")),
    dq_score_fmt="Score: {total}/100 (detection {d}/60 · fix quality {f}/40)",
    dq_stat_labels=("Rows", "Mean RT", "SD RT", "Mean accuracy"),
    dq_before_after=("Before cleaning", "After cleaning"),
    dq_errors_fmt="Errors in the data: {total}",
    dq_found_fmt="Found: {found} · missed: {missed} · false flags: {false_pos}",
    dq_report_hints=(("Enter", "continue"), ("Esc", "pause")),
)

PL = Strings(
    language="pl",
    menu_title="Cognitive Data Arcade",
    menu_subtitle="↑↓  nawigacja   O  opcje   T  teoria   P  profil   L  język: PL   Esc  wyjście",
    session_complete="Sesja zakończona",
    session_subtitle="Oto, co dziś zrobił Twój mózg",
    label_arcade_points="Punkty Arcade",
    label_science_points="Punkty Nauki",
    label_accuracy="Dokładność",
    label_avg_rt="Śr. czas reakcji",
    label_new_badges="Nowe odznaki",
    label_no_new_badges="Brak nowych odznak w tej sesji",
    hint_space="Spacja  kontynuuj",
    summary_key_hints=(("Spacja", "dalej"), ("P", "profil"), ("Esc", "menu")),
    summary_key_analysis=("S", "analiza"),
    label_level_up="Awans!",
    profile_title="Profil",
    label_lessons="Lekcje (31)",
    label_badges_earned="Odznaki",
    label_back="Esc  wróć",
    label_edit_alias="E  edytuj alias",
    label_reset="R  resetuj postęp",
    label_syllabus="S  sylabus",
    label_export="X  eksport danych",
    label_daily="D  wyzwanie",
    daily_title="Wyzwanie dnia",
    daily_subtitle="5 pytań · ~5 min",
    daily_correct="Dobrze!",
    daily_wrong="Źle",
    daily_correct_was="Poprawna odpowiedź:",
    daily_summary_score="Wynik:",
    daily_streak_label="dni z rzędu",
    level_seedling="Siewca Danych",
    level_explorer="Odkrywca Danych",
    level_analyst="Analityk Danych",
    level_scientist="Naukowiec Kognitywny",
    level_hacker="Haker Umysłu",
    badge_names=types.MappingProxyType(_BADGE_NAMES_PL),
    rt_instructions=(
        "Obserwuj środkowe kółko.\n"
        "Naciśnij Spację jak najszybciej, gdy zaświeci.\n"
        "Ignoruj pozostałe kółka.\n"
        "\n"
        "Naciśnij Spację, aby zacząć."
    ),
    rt_too_early="Zbyt wcześnie!",
    rt_between_blocks="Przerwa — naciśnij Spację, aby kontynuować",
    rt_get_ready="Przygotuj się…",
    rt_key_react=("Spacja", "reaguj"),
    rt_trial_fmt="Próba {n} / {total}",
    rt_too_slow="Za wolno",
    analysis_title="Analiza czasu reakcji",
    label_median_rt="Mediana",
    stat_min_rt="Najkrótszy czas",
    stat_correct_trials="Poprawne próby",
    chart_rt_axis="Czas reakcji (ms)",
    picker_title="Wybierz sesję",
    picker_no_sessions="Brak sesji — najpierw zagraj w Reaction Time Lab",
    stroop_title="Wyzwanie Stroopa",
    stroop_instructions=(
        "Słowo pojawi się w kolorowym tuszu.\n"
        "Naciśnij klawisz koloru TUSZU — ignoruj znaczenie słowa.\n"
        "\n"
        "Aktywne klawisze kolorów widoczne są na dole ekranu.\n"
        "\n"
        "Naciśnij Spację, aby zacząć."
    ),
    stroop_hint_ink="Nazwij kolor TUSZU — ignoruj słowo",
    flanker_hint_keys=((("←", "→"), "kierunek środkowej strzałki"),),
    gono_hint_keys=(("Spacja", "zielone koło"), ((), "przy czerwonym nic nie naciskaj")),
    stroop_too_slow="Za wolno",
    label_facilitation="Facylitacja",
    label_interference="Interferencja",
    label_stroop_effect="Efekt Stroopa",
    stroop_picker_title="Wybierz sesję Stroopa",
    stroop_picker_no_sessions="Brak sesji — najpierw zagraj w Stroopa",
    start_key_hint=("Spacja", "zacznij"),
    or_click="lub kliknij",
    block_break_title="Przerwa",
    block_progress_fmt="{done} / {total} prób za Tobą",
    block_break_hints=(("Spacja", "dalej"),),
    session_list_key_hints=(("↑↓", "wybierz"), ("Enter", "analiza"), ("Esc", "menu")),
    col_date="Data",
    col_mean_rt="Śr. czas",
    col_accuracy="Dokładność",
    col_distribution="Rozkład",
    analysis_eyebrow_fmt="Lekcja {num} · {game}",
    analysis_session_title="Analiza sesji",
    analysis_key_hints=(("Esc", "wróć"), ((), "lub kliknij")),
    cond_congruent="zgodne",
    cond_neutral="neutralne",
    cond_incongruent="niezgodne",
    stat_mean_rt_of="Śr. czas — {cond}",
    stat_accuracy_of="Dokładność — {cond}",
    chart_mean_rt_axis="Średni czas reakcji (ms)",
    stat_accuracy_overall="Dokładność ogółem",
    stat_flanker_effect="Efekt flankera",
    vs_feature="cecha",
    vs_conjunction="koniunkcja",
    stat_search_cost="Koszt koniunkcji",
    gono_hits="Trafienia",
    gono_misses="Pominięcia",
    gono_false_alarms="Fałszywe alarmy",
    gono_correct_rejections="Poprawne odrzucenia",
    stat_count_axis="Liczba prób",
    stat_hit_rate="Odsetek trafień",
    stat_fa_rate="Odsetek fałszywych alarmów",
    stat_hit_rt="Śr. czas trafień",
    stat_n_level="Poziom N",
    stat_trials="Liczba prób",
    chart_block="Blok",
    chart_n_progression="Poziom N w blokach",
    pause_title="PAUZA",
    pause_restart="Restart",
    pause_how_to_play="Jak grać",
    pause_keyref="Ściągawka",
    pause_quit="Wyjdź",
    pause_hint_resume="Esc - wznów",
    pause_hint_esc_back="Esc - wróć",
    howtoplay_controls="Sterowanie",
    howtoplay_start="Zaczynamy",
    howtoplay_start_key="Spacja",
    howtoplay_back="Wstecz",
    howtoplay_back_to_menu="wróć do menu",
    goals_heading="Czego się nauczysz",
    goals_check_heading="Sprawdź, czy umiesz",
    nback_level_title="N-Back Memory Grid",
    nback_level_1="1-back",
    nback_level_2="2-back",
    nback_level_3="3-back",
    nback_level_adaptive="Adaptacyjny",
    nback_level_descs=(
        "o 1 krok wstecz",
        "o 2 kroki wstecz",
        "o 3 kroki wstecz",
        "N zmienia się z wynikiem",
    ),
    nback_hint_keys=(("A", "pozycja się powtarza"), ("L", "litera się powtarza")),
    nback_block_done_fmt="Blok {n} / {total} zakończony",
    nback_position="pozycja",
    nback_letter="litera",
    picker_session="Sesja",
    picker_difficulty="Trudność",
    level_quick="Krótka",
    level_standard="Standard",
    level_full="Pełna",
    level_easy="Łatwy",
    level_medium="Średni",
    level_hard="Trudny",
    level_trials_suffix="prób",
    stroop_easy_desc="2 kolory",
    stroop_medium_desc="3 kolory",
    stroop_hard_desc="4 kolory",
    flanker_easy_desc="okno 3s",
    flanker_medium_desc="okno 2s",
    flanker_hard_desc="okno 1s",
    gono_easy_desc="2s / 80% Go",
    gono_medium_desc="1s / 75% Go",
    gono_hard_desc="0.7s / 60% Go",
    level_hint="Enter graj   Esc menu",
    level_key_hints=(("↑↓", "wiersz"), ("←→", "zmień"), ("Esc", "menu")),
    level_key_hints_single=(("←→", "zmień"), ("Esc", "menu")),
    level_play="Graj",
    pause_options="Opcje",
    options_title="Opcje",
    options_music="Muzyka",
    options_sfx="Dźwięki",
    options_fullscreen="Pełny ekran",
    options_tutorial="Samouczek",
    options_hint="← / →  głośność    Enter  przełącz    F11  pełny ekran    Esc  wróć",
    lesson_theory="Teoria",
    lesson_notes="Notatki",
    lesson_tasks="Zadania",
    reader_menu="Menu",
    reader_contents="Spis",
    reader_back="Wstecz",
    reader_next="Dalej",
    reader_position_fmt="{section} · {pos} z {total}",
    reader_task_fmt="Zadanie {pos} z {total}",
    label_play_game="Graj",
    label_theory_lesson="Teoria",
    label_esc_close="Esc - zamknij",
    menu_topbar_subtitle="31 gier · 6 modułów",
    menu_lang_badge="PL",
    menu_lesson_prefix="Lekcja",
    menu_hintbar_items=(
        ("↑↓", "wybór"),
        ("←→", "zwiń/rozwiń"),
        ("+−", "wszystko"),
        ("Enter", "graj"),
        ("T", "teoria"),
        ("P", "profil"),
        ("S", "sylabus"),
        ("D", "wyzwanie dnia"),
        ("Esc", "wyjście"),
    ),
    menu_module_progress_fmt="{done} / {total} ukończone",
    menu_play_module="Przejdź cały moduł po kolei",
    menu_lessons_few_fmt="{n} lekcje",
    menu_lessons_many_fmt="{n} lekcji",
    menu_streak_one="1 dzień z rzędu",
    menu_streak_many="{n} dni z rzędu",
    menu_continue_label="Kontynuuj kurs:",
    menu_expand_all="Rozwiń wszystko",
    menu_collapse_all="Zwiń wszystko",
    menu_type_arcade="zręcznościowa",
    menu_type_lab="laboratorium",
    menu_type_puzzle="łamigłówka",
    menu_tag_done="✓ ukończona",
    eld_hint_key=("H", "wskazówka"),
    eld_report_title="Raport eksperymentu",
    eld_score_fmt="Wynik: {correct}/{total} ({diff} ×{mult}) = {pts} pkt",
    eld_play_again=(("Enter", "podsumowanie"), ("Backspace", "wybór eksperymentu")),
    eld_consequence_fmt="Jeżeli wybierzesz {label}:",
    eld_correct_choice_fmt="Dobry wybór! {label}:",
    eld_confirm_hint=(("Enter", "potwierdź"), ("Backspace", "zmień wybór")),
    intro_hint="naciśnij dowolny klawisz",
    app_tutorial_title="Jak używać menu",
    app_tutorial_nav="wybierz lekcję",
    app_tutorial_module="zwiń / rozwiń moduł",
    app_tutorial_expand_all="rozwiń / zwiń wszystko",
    app_tutorial_enter="graj lub czytaj teorię",
    app_tutorial_theory="teoria od razu",
    app_tutorial_profile="profil i postęp",
    app_tutorial_options="ustawienia audio",
    app_tutorial_hint="Enter / Spacja - kontynuuj   Esc - pomiń",
    data_cleaning_title="Laboratorium jakości danych",
    data_cleaning_intro=(
        "Otrzymałeś surowy zbiór danych z eksperymentu. "
        "Znajdź i popraw problemy z jakością danych przed analizą."
    ),
    data_cleaning_done_btn=("F", "gotowe — popraw błędy"),
    data_cleaning_report_title="Raport czyszczenia",
    difficulty_label="Poziom trudności",
    difficulty_easy="Łatwy",
    difficulty_medium="Średni",
    difficulty_hard="Trudny",
    difficulty_easy_desc="15 wierszy · 3–6 błędów · pełne wskazówki",
    difficulty_medium_desc="50 wierszy · 15–20 błędów · wskazówki pod H",
    difficulty_hard_desc="100 wierszy · 25–40 błędów · bez wskazówek",
    legend_title="Legenda kolumn",
    legend_col_participant_id="participant_id — numer uczestnika (liczba całkowita od 1)",
    legend_col_session="session — numer sesji (liczba całkowita)",
    legend_col_trial="trial — numer próby w sesji (1–3)",
    legend_col_rt_ms="rt_ms — czas reakcji w ms (zwykle 250–750)",
    legend_col_accuracy="accuracy — celność jako ułamek (0.00–1.00)",
    hint_key_legend=("L", "legenda"),
    hint_key_hints=("H", "wskazówki"),
    dq_row_fmt=(
        "Wiersz: participant_id {pid} · session {session} · trial {trial} · "
        "rt_ms {rt} · accuracy {acc}"
    ),
    dq_fix_labels=(
        "Usuń wiersz",
        "Zastąp medianą kolumny",
        "Popraw format (podziel przez 100)",
        "Zostaw bez zmian (jest dobrze)",
    ),
    dq_popup_hints=(("↑↓", "wybór"), ("Enter", "zatwierdź")),
    dq_score_fmt="Wynik: {total}/100 (wykrywanie {d}/60 · jakość poprawek {f}/40)",
    dq_stat_labels=("Wiersze", "Średni RT", "SD RT", "Średnia accuracy"),
    dq_before_after=("Przed czyszczeniem", "Po czyszczeniu"),
    dq_errors_fmt="Błędy w danych: {total}",
    dq_found_fmt="Znalezione: {found} · pominięte: {missed} · fałszywe flagi: {false_pos}",
    dq_report_hints=(("Enter", "dalej"), ("Esc", "pauza")),
)


def get_strings(lang: str) -> Strings:
    """Return the Strings instance for *lang*; falls back to EN for unknown locales."""
    return PL if lang == "pl" else EN


_LEVEL_ATTRS = [
    "level_seedling",
    "level_explorer",
    "level_analyst",
    "level_scientist",
    "level_hacker",
]


def level_title(total_points: int, strings: Strings) -> str:
    for i in range(len(_THRESHOLDS) - 1, -1, -1):
        if total_points >= _THRESHOLDS[i]:
            return getattr(strings, _LEVEL_ATTRS[i])
    return strings.level_seedling


def level_progress(total_points: int) -> tuple[int, int]:
    """Return (points_into_current_level, level_range) for a progress bar.

    At max level (>= 5000) returns (1, 1) so callers render a full bar.
    """
    for i in range(len(_THRESHOLDS) - 1):
        if total_points < _THRESHOLDS[i + 1]:
            low = _THRESHOLDS[i]
            high = _THRESHOLDS[i + 1]
            return (total_points - low, high - low)
    return (1, 1)
