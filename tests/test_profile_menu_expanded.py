"""The profile remembers which main-menu modules are expanded."""

from __future__ import annotations

from cognitive_data_arcade.profile.manager import ProfileManager


def test_menu_expanded_defaults_to_none_and_round_trips(tmp_path) -> None:
    pm = ProfileManager(tmp_path / "p.json")
    assert pm.load().menu_expanded_modules is None
    pm.set_menu_expanded([3, 1, 3])
    assert ProfileManager(tmp_path / "p.json").load().menu_expanded_modules == [1, 3]
