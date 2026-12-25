# tests/test_data_cleaning_scene.py
from __future__ import annotations

import pygame
import pytest

from cognitive_data_arcade.engine import fonts as _fonts_module
from cognitive_data_arcade.engine.i18n import EN
from cognitive_data_arcade.games.data_cleaning.difficulty import EASY, HARD, MEDIUM
from cognitive_data_arcade.games.data_cleaning.scene import DataCleaningScene, Phase


class _FakePM:
    def load(self):
        from cognitive_data_arcade.profile.manager import Profile

        return Profile()

    def add_ap(self, points: int):
        pass

    def award_badge(self, badge_id: str):
        pass

    def complete_lesson(self, lesson_num: int) -> None:
        pass


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


@pytest.fixture(autouse=True)
def pg():
    pygame.init()
    _fonts_module._cache.clear()
    _fonts_module._found_name = None
    yield
    pygame.quit()


def _make(seed: int = 42) -> DataCleaningScene:
    return DataCleaningScene(EN, _FakePM(), seed=seed)


# ── Initial state ───────────────────────────────────────────────────────────────


def test_initial_phase_is_intro():
    assert _make()._phase == Phase.INTRO


def test_not_done_initially():
    scene = _make()
    assert not scene.is_done()
    assert scene.next_scene() is None


# ── INTRO → IDENTIFY ────────────────────────────────────────────────────────────


def test_enter_on_intro_goes_to_identify():
    scene = _make()
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene._phase == Phase.IDENTIFY


def test_space_on_intro_goes_to_identify():
    scene = _make()
    scene.handle_event(_key(pygame.K_SPACE))
    assert scene._phase == Phase.IDENTIFY


def test_other_key_on_intro_does_nothing():
    scene = _make()
    scene.handle_event(_key(pygame.K_DOWN))
    assert scene._phase == Phase.INTRO


# ── IDENTIFY navigation ─────────────────────────────────────────────────────────


def test_down_moves_cursor():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_DOWN))
    assert scene._table.cursor == 1


def test_up_does_not_go_below_zero():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_UP))
    assert scene._table.cursor == 0


def test_space_flags_current_row():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_SPACE))
    assert 0 in scene._table.flagged


def test_space_unflags_already_flagged():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_SPACE))
    scene.handle_event(_key(pygame.K_SPACE))
    assert 0 not in scene._table.flagged


# ── IDENTIFY → FIX ─────────────────────────────────────────────────────────────


def test_f_key_with_flags_goes_to_fix():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_SPACE))  # flag row 0
    scene.handle_event(_key(pygame.K_f))
    assert scene._phase == Phase.FIX


def test_f_key_builds_fix_queue():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_SPACE))  # flag row 0
    scene.handle_event(_key(pygame.K_f))
    assert 0 in scene._fix_queue


def test_f_key_with_no_flags_goes_to_report():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_f))
    assert scene._phase == Phase.REPORT


# ── FIX phase ──────────────────────────────────────────────────────────────────


def test_fix_enter_records_choice():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_SPACE))  # flag row 0
    scene.handle_event(_key(pygame.K_f))  # enter FIX
    assert scene._phase == Phase.FIX
    scene.handle_event(_key(pygame.K_RETURN))  # confirm default choice (delete)
    assert 0 in scene._fixes


def test_fix_single_item_queue_goes_to_report_after_confirm():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_SPACE))
    scene.handle_event(_key(pygame.K_f))
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene._phase == Phase.REPORT


# ── REPORT → done ──────────────────────────────────────────────────────────────


def test_esc_in_intro_does_nothing():
    scene = _make()
    scene.handle_event(_key(pygame.K_ESCAPE))
    assert scene._phase == Phase.INTRO
    assert not scene.is_done()


def test_esc_in_identify_does_nothing():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_ESCAPE))
    assert scene._phase == Phase.IDENTIFY
    assert not scene.is_done()


def test_enter_in_report_sets_done():
    scene = _make()
    scene._phase = Phase.REPORT
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()


def test_space_in_report_sets_done():
    scene = _make()
    scene._phase = Phase.REPORT
    scene.handle_event(_key(pygame.K_SPACE))
    assert scene.is_done()


def test_esc_in_report_sets_done():
    scene = _make()
    scene._phase = Phase.REPORT
    scene.handle_event(_key(pygame.K_ESCAPE))
    assert scene.is_done()


def test_other_key_in_report_does_not_set_done():
    scene = _make()
    scene._phase = Phase.REPORT
    scene.handle_event(_key(pygame.K_r))
    assert not scene.is_done()


# ── update ─────────────────────────────────────────────────────────────────────


def test_update_decrements_hint_timer():
    scene = _make()
    scene._hint_timer = 1000.0
    scene.update(200.0)
    assert scene._hint_timer == pytest.approx(800.0)


def test_update_does_not_go_below_zero():
    scene = _make()
    scene._hint_timer = 50.0
    scene.update(500.0)
    assert scene._hint_timer <= 0.0


# ── Difficulty defaults ─────────────────────────────────────────────────────────


def test_default_difficulty_is_easy():
    scene = _make()
    assert scene._difficulty == EASY


def test_hints_visible_true_when_always_mode():
    scene = _make()
    # EASY has hints_mode="always" — _hints_visible starts True
    assert scene._hints_visible is True


def test_legend_visible_starts_false():
    scene = _make()
    assert scene._legend_visible is False


# ── 1/2/3 keys set difficulty in INTRO ─────────────────────────────────────────


def test_key_1_sets_easy_in_intro():
    scene = _make()
    scene.handle_event(_key(pygame.K_1))
    assert scene._difficulty == EASY


def test_key_2_sets_medium_in_intro():
    scene = _make()
    scene.handle_event(_key(pygame.K_2))
    assert scene._difficulty == MEDIUM


def test_key_3_sets_hard_in_intro():
    scene = _make()
    scene.handle_event(_key(pygame.K_3))
    assert scene._difficulty == HARD


# ── Left/Right/Up/Down cycle difficulty in INTRO ───────────────────────────────


def test_right_arrow_cycles_to_medium():
    scene = _make()  # starts on EASY (index 0)
    scene.handle_event(_key(pygame.K_RIGHT))
    assert scene._difficulty == MEDIUM


def test_left_arrow_wraps_from_easy_to_hard():
    scene = _make()  # starts on EASY (index 0)
    scene.handle_event(_key(pygame.K_LEFT))
    assert scene._difficulty == HARD


def test_down_arrow_cycles_to_medium():
    scene = _make()  # starts on EASY (index 0)
    scene.handle_event(_key(pygame.K_DOWN))
    assert scene._difficulty == MEDIUM


def test_up_arrow_wraps_from_easy_to_hard():
    scene = _make()  # starts on EASY (index 0)
    scene.handle_event(_key(pygame.K_UP))
    assert scene._difficulty == HARD


# ── L key toggles legend ────────────────────────────────────────────────────────


def test_l_key_shows_legend_in_intro():
    scene = _make()
    scene.handle_event(_key(pygame.K_l))
    assert scene._legend_visible is True


def test_l_key_hides_legend_on_second_press():
    scene = _make()
    scene.handle_event(_key(pygame.K_l))
    scene.handle_event(_key(pygame.K_l))
    assert scene._legend_visible is False


def test_l_key_toggles_legend_in_identify():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_l))
    assert scene._legend_visible is True


# ── H key behaviour ─────────────────────────────────────────────────────────────


def test_h_key_ignored_in_always_mode():
    scene = _make()  # EASY = always
    scene._phase = Phase.IDENTIFY
    assert scene._h_hint_active is False
    scene.handle_event(_key(pygame.K_h))
    assert scene._h_hint_active is False  # Easy never shows H hint


def test_h_key_shows_generic_hint_on_unflagged_in_medium():
    scene = DataCleaningScene(EN, _FakePM(), seed=42, difficulty=MEDIUM)
    scene._phase = Phase.IDENTIFY
    assert scene._h_hint_active is False
    scene.handle_event(_key(pygame.K_h))
    assert scene._h_hint_active is True
    assert scene._hint_text != ""


def test_h_key_clears_hint_on_second_press_in_medium():
    scene = DataCleaningScene(EN, _FakePM(), seed=42, difficulty=MEDIUM)
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_h))
    assert scene._h_hint_active is True
    scene.handle_event(_key(pygame.K_h))
    assert scene._h_hint_active is False
    assert scene._hint_text == ""


def test_h_key_shows_specific_hint_on_flagged_row_in_medium():
    scene = DataCleaningScene(EN, _FakePM(), seed=42, difficulty=MEDIUM)
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_SPACE))  # flag row 0
    scene.handle_event(_key(pygame.K_h))
    assert scene._h_hint_active is True
    assert scene._hint_text != ""


def test_h_hint_clears_on_cursor_move():
    scene = DataCleaningScene(EN, _FakePM(), seed=42, difficulty=MEDIUM)
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_key(pygame.K_h))
    assert scene._h_hint_active is True
    scene.handle_event(_key(pygame.K_DOWN))
    assert scene._h_hint_active is False
    assert scene._hint_text == ""


def test_h_key_ignored_in_none_mode():
    scene = DataCleaningScene(EN, _FakePM(), seed=42, difficulty=HARD)
    scene._phase = Phase.IDENTIFY
    assert scene._h_hint_active is False
    scene.handle_event(_key(pygame.K_h))
    assert scene._h_hint_active is False


# ── ENTER in INTRO regenerates dataset with selected difficulty ─────────────────


def test_enter_generates_medium_rows():
    scene = _make()
    scene.handle_event(_key(pygame.K_2))  # select MEDIUM
    scene.handle_event(_key(pygame.K_RETURN))
    assert len(scene._session.rows) == 50
    assert scene._phase == Phase.IDENTIFY


def _mouse(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)


def test_mouse_click_on_medium_button_sets_medium():
    scene = _make()
    surface = pygame.Surface((800, 600))
    scene.draw(surface)  # populates _diff_rects
    assert len(scene._diff_rects) == 3
    scene.handle_event(_mouse(scene._diff_rects[1].center))
    assert scene._diff_idx == 1


def test_mouse_click_on_hard_button_sets_hard():
    scene = _make()
    surface = pygame.Surface((800, 600))
    scene.draw(surface)
    scene.handle_event(_mouse(scene._diff_rects[2].center))
    assert scene._diff_idx == 2


def test_mouse_click_outside_buttons_ignored():
    scene = _make()
    surface = pygame.Surface((800, 600))
    scene.draw(surface)
    scene.handle_event(_mouse((0, 0)))
    assert scene._diff_idx == 0  # EASY unchanged


def test_mouse_click_on_row_flags_it():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    # Row 0: TABLE_Y0=100, ROW_H=28 → row 0 spans y=[100,128), center y=114
    scene.handle_event(_mouse((100, 114)))
    assert 0 in scene._table.flagged


def test_mouse_click_on_flagged_row_unflags():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_mouse((100, 114)))
    scene.handle_event(_mouse((100, 114)))
    assert 0 not in scene._table.flagged


def test_mouse_click_moves_cursor_to_clicked_row():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    # Row 2: y = 100 + 2*28 = 156, center = 170
    scene.handle_event(_mouse((100, 170)))
    assert scene._table.cursor == 2


def test_mouse_click_above_table_ignored():
    scene = _make()
    scene._phase = Phase.IDENTIFY
    scene.handle_event(_mouse((100, 50)))  # above TABLE_Y0=100
    assert len(scene._table.flagged) == 0


def test_next_scene_after_report_is_session_summary(tmp_path):
    from cognitive_data_arcade.profile.manager import ProfileManager
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    pm = ProfileManager(tmp_path / "profile.json")
    scene = DataCleaningScene(EN, pm, seed=42)
    scene._phase = Phase.REPORT
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), SessionSummaryScene)


def test_session_result_ap_matches_compute_score(tmp_path):
    from cognitive_data_arcade.games.data_cleaning.generator import compute_score
    from cognitive_data_arcade.profile.manager import ProfileManager

    pm = ProfileManager(tmp_path / "profile.json")
    scene = DataCleaningScene(EN, pm, seed=42)
    scene._phase = Phase.REPORT
    scene.handle_event(_key(pygame.K_RETURN))
    next_s = scene.next_scene()
    _d, _f, expected_total = compute_score(scene._session, scene._table.flagged, scene._fixes)
    assert next_s._session.arcade_points_earned == expected_total


def test_double_key_in_report_does_not_double_award_ap(tmp_path):
    from cognitive_data_arcade.games.data_cleaning.generator import compute_score
    from cognitive_data_arcade.profile.manager import ProfileManager

    pm = ProfileManager(tmp_path / "profile.json")
    scene = DataCleaningScene(EN, pm, seed=42)
    # Pre-flag all known errors directly in the internal set so compute_score
    # returns non-zero AP (scene._table.flagged is a read-only property copy)
    for row_idx in scene._session.ground_truth:
        scene._table._flagged.add(row_idx)
    scene._phase = Phase.REPORT
    scene.handle_event(_key(pygame.K_RETURN))
    scene.handle_event(_key(pygame.K_RETURN))  # second press — must not double-award
    _d, _f, expected_ap = compute_score(scene._session, scene._table.flagged, scene._fixes)
    assert expected_ap > 0, "test precondition: expected_ap must be nonzero"
    profile = pm.load()
    assert profile.arcade_points == expected_ap


def test_difficulty_click_selects_the_drawn_row():
    scene = _make()
    scene.draw(pygame.Surface((1024, 768)))
    target = scene._diff_rects[2].center
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=target))
    assert scene._diff_idx == 2


def test_dataset_copy_has_no_spaced_hyphens():
    from cognitive_data_arcade.engine.i18n import PL

    for strings in (PL, EN):
        fields = [f for f in vars(strings) if f.startswith(("data_cleaning_", "legend_col_"))]
        fields += [f"difficulty_{lvl}_desc" for lvl in ("easy", "medium", "hard")]
        texts = [getattr(strings, f) for f in fields if isinstance(getattr(strings, f), str)]
        assert [t for t in texts if " - " in t] == []


def _medium_identify():  # type: ignore[no-untyped-def]
    scene = _make()
    scene.handle_event(_key(pygame.K_2))  # MEDIUM: 50 rows, more than fit on screen
    scene.handle_event(_key(pygame.K_RETURN))
    return scene


def test_mouse_click_below_the_drawn_rows_flags_nothing():
    # A click on the footer used to map to row 22, flagged while off screen.
    scene = _medium_identify()
    scene.handle_event(_mouse((512, 740)))
    assert scene._table.flagged == set()


def test_mouse_click_beside_the_table_flags_nothing():
    scene = _medium_identify()
    scene.handle_event(_mouse((900, 114)))
    assert scene._table.flagged == set()


def test_mouse_click_through_the_open_legend_flags_nothing():
    scene = _medium_identify()
    scene.handle_event(_key(pygame.K_l))
    scene.handle_event(_mouse((100, 114)))
    assert scene._table.flagged == set()
