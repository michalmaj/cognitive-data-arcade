from pathlib import Path

from cognitive_data_arcade.profile.manager import ProfileManager, level_title


def test_level_title_boundaries() -> None:
    assert level_title(0) == "🌱 Data Seedling"
    assert level_title(499) == "🌱 Data Seedling"
    assert level_title(500) == "🔍 Data Explorer"
    assert level_title(1500) == "📊 Data Analyst"
    assert level_title(3000) == "🧠 Cognitive Scientist"
    assert level_title(5000) == "⚡ Mind Hacker"
    assert level_title(9999) == "⚡ Mind Hacker"


def test_load_creates_default_profile_when_missing(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    profile = manager.load()
    assert profile.alias == "anonymous"
    assert profile.arcade_points == 0
    assert profile.science_points == 0
    assert profile.badges == []
    assert profile.completed_lessons == []
    assert len(profile.device_uuid) == 36  # UUID4 format


def test_load_persists_new_profile_to_disk(tmp_path: Path) -> None:
    path = tmp_path / "profile.json"
    ProfileManager(path).load()
    assert path.exists()


def test_add_ap_accumulates_across_calls(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.add_ap(100)
    manager.add_ap(200)
    assert manager.load().arcade_points == 300


def test_add_sp_accumulates_across_calls(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.add_sp(50)
    manager.add_sp(75)
    assert manager.load().science_points == 125


def test_award_badge_stores_badge(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.award_badge("speed_runner")
    assert "speed_runner" in manager.load().badges


def test_award_badge_ignores_duplicates(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.award_badge("speed_runner")
    manager.award_badge("speed_runner")
    assert manager.load().badges.count("speed_runner") == 1


def test_complete_lesson_stores_number(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.complete_lesson(2)
    assert 2 in manager.load().completed_lessons


def test_complete_lesson_ignores_duplicates(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.complete_lesson(2)
    manager.complete_lesson(2)
    assert manager.load().completed_lessons.count(2) == 1


def test_device_uuid_stable_across_loads(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    uuid1 = manager.load().device_uuid
    uuid2 = manager.load().device_uuid
    assert uuid1 == uuid2


def test_profile_default_language_is_pl(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    profile = manager.load()
    assert profile.language == "pl"


def test_set_language_persists(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.set_language("en")
    assert manager.load().language == "en"


def test_load_old_profile_without_language_uses_default(tmp_path: Path) -> None:
    import json
    import uuid

    path = tmp_path / "profile.json"
    old_data = {
        "alias": "olduser",
        "device_uuid": str(uuid.uuid4()),
        "arcade_points": 100,
        "science_points": 50,
        "badges": [],
        "completed_lessons": [],
    }
    path.write_text(json.dumps(old_data))
    manager = ProfileManager(path)
    profile = manager.load()
    assert profile.language == "pl"


def test_profile_default_fullscreen_is_false(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    profile = manager.load()
    assert profile.fullscreen is False


def test_load_old_profile_without_fullscreen_uses_default(tmp_path: Path) -> None:
    import json
    import uuid

    path = tmp_path / "profile.json"
    old_data = {
        "alias": "olduser",
        "device_uuid": str(uuid.uuid4()),
        "arcade_points": 0,
        "science_points": 0,
        "badges": [],
        "completed_lessons": [],
    }
    path.write_text(json.dumps(old_data))
    profile = ProfileManager(path).load()
    assert profile.fullscreen is False


def test_current_module_idx_default_is_none(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    assert manager.load().current_module_idx is None


def test_set_current_module_persists(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.set_current_module(2)
    assert manager.load().current_module_idx == 2


def test_clear_current_module_sets_none(tmp_path: Path) -> None:
    manager = ProfileManager(tmp_path / "profile.json")
    manager.set_current_module(3)
    manager.clear_current_module()
    assert manager.load().current_module_idx is None


def test_reset_progress_zeroes_game_data(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    p = pm.load()
    p.arcade_points = 500
    p.science_points = 200
    p.badges = ["first_game", "module_1"]
    p.completed_lessons = [1, 2, 3]
    p.alias = "Alice"
    p.current_module_idx = 2
    pm.save(p)

    pm.reset_progress()

    after = pm.load()
    assert after.arcade_points == 0
    assert after.science_points == 0
    assert after.badges == []
    assert after.completed_lessons == []
    # non-progress fields preserved
    assert after.alias == "Alice"
    assert after.current_module_idx == 2


def test_reset_module_progress_clears_module_state(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    pm.set_seen_intro(True)
    pm.set_current_module(3)
    p = pm.load()
    p.arcade_points = 999
    pm.save(p)

    pm.reset_module_progress()

    after = pm.load()
    assert after.current_module_idx is None
    assert after.seen_intro is False
    assert after.arcade_points == 999  # preserved


def test_reset_all_keeps_identity_and_settings(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    p = pm.load()
    p.arcade_points = 999
    p.badges = ["first_game"]
    p.alias = "Bob"
    p.language = "en"
    p.music_volume = 0.3
    p.sfx_volume = 0.5
    p.fullscreen = True
    saved_uuid = p.device_uuid
    pm.save(p)

    pm.reset_all()

    after = pm.load()
    assert after.arcade_points == 0
    assert after.badges == []
    assert after.completed_lessons == []
    assert after.alias == "Bob"
    assert after.language == "en"
    assert after.music_volume == 0.3
    assert after.sfx_volume == 0.5
    assert after.fullscreen is True
    assert after.device_uuid == saved_uuid
    assert after.current_module_idx is None
    assert after.seen_intro is False
    assert after.music_enabled is True
    assert after.sfx_enabled is True


def test_seen_act_intros_defaults_empty(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    assert pm.load().seen_act_intros == []


def test_quiz_results_defaults_empty(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    assert pm.load().quiz_results == {}


def test_set_seen_act_intro_adds_once(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    pm.set_seen_act_intro(0)
    pm.set_seen_act_intro(0)  # idempotent
    pm.set_seen_act_intro(2)
    after = pm.load()
    assert after.seen_act_intros == [0, 2]


def test_record_quiz_result_stores(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    pm.record_quiz_result(7, correct=True)
    pm.record_quiz_result(8, correct=False)
    after = pm.load()
    assert after.quiz_results["L7"] is True
    assert after.quiz_results["L8"] is False


def test_record_quiz_result_idempotent(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    pm.record_quiz_result(7, correct=True)
    pm.record_quiz_result(7, correct=False)  # second call ignored
    assert pm.load().quiz_results["L7"] is True


def test_last_lesson_defaults_to_none(tmp_path: Path) -> None:
    assert ProfileManager(tmp_path / "profile.json").load().last_lesson_num is None


def test_set_last_lesson_persists(tmp_path: Path) -> None:
    pm = ProfileManager(tmp_path / "profile.json")
    pm.set_last_lesson(17)
    assert ProfileManager(tmp_path / "profile.json").load().last_lesson_num == 17


def test_legacy_profile_without_last_lesson_loads(tmp_path: Path) -> None:
    path = tmp_path / "profile.json"
    path.write_text('{"alias": "old", "completed_lessons": [1]}', encoding="utf-8")
    profile = ProfileManager(path).load()
    assert profile.alias == "old"
    assert profile.last_lesson_num is None
