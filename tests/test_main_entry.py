"""main(): a crash leaves last-error.txt, and every app file stays in one folder."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import pytest

import cognitive_data_arcade
from cognitive_data_arcade import main
from cognitive_data_arcade.engine import crash_report
from cognitive_data_arcade.engine.crash_report import LAST_ERROR_FILE
from cognitive_data_arcade.profile.manager import ProfileManager

Action = Callable[[ProfileManager | None], None]


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    # setenv first, so teardown removes whatever main() sets.
    monkeypatch.setenv("MPLCONFIGDIR", "placeholder")
    monkeypatch.delenv("MPLCONFIGDIR")
    return tmp_path


def _use_loop(monkeypatch: pytest.MonkeyPatch, action: Action) -> None:
    class StubLoop:
        def __init__(self, scene: object, pm: ProfileManager | None = None) -> None:
            self._pm = pm

        def run(self, fullscreen: bool = False) -> None:
            action(self._pm)

    monkeypatch.setattr(cognitive_data_arcade, "GameLoop", StubLoop)


def _raise(exc: BaseException) -> Action:
    def action(_pm: ProfileManager | None) -> None:
        raise exc

    return action


def _report(home: Path) -> Path:
    return home / ".cognitive_data_arcade" / LAST_ERROR_FILE


def test_main_crash_writes_report_and_reraises(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _use_loop(monkeypatch, _raise(RuntimeError("boom")))
    with pytest.raises(RuntimeError, match="boom"):
        main([])
    report = _report(home).read_text(encoding="utf-8")
    assert "RuntimeError: boom" in report
    assert str(home) not in report
    login = crash_report.login_name()
    if login and len(login) >= 3:
        assert login.lower() not in report.lower()


@pytest.mark.parametrize("exc", [SystemExit(0), KeyboardInterrupt()])
def test_main_exit_and_ctrl_c_write_nothing(
    home: Path, monkeypatch: pytest.MonkeyPatch, exc: BaseException
) -> None:
    _use_loop(monkeypatch, _raise(exc))
    with pytest.raises(type(exc)):
        main([])
    assert not _report(home).exists()


def test_main_crash_while_creating_folders_is_reported(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use_loop(monkeypatch, _raise(AssertionError("loop must not run")))
    (home / ".cognitive_data_arcade").mkdir()
    (home / ".cognitive_data_arcade" / "data").write_text("not a folder")
    with pytest.raises(OSError):
        main([])
    assert "Error" in _report(home).read_text(encoding="utf-8")


def test_main_crash_with_unwritable_profile_dir_reraises_original(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use_loop(monkeypatch, _raise(AssertionError("loop must not run")))
    (home / ".cognitive_data_arcade").write_text("not a folder")
    with pytest.raises(FileExistsError) as info:
        main([])
    # A second error escaping from the handler would carry the original as context.
    assert info.value.__context__ is None


def test_main_crash_with_unreadable_profile_reports_without_nickname(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use_loop(monkeypatch, _raise(AssertionError("loop must not run")))
    (home / ".cognitive_data_arcade").mkdir()
    (home / ".cognitive_data_arcade" / "profile.json").write_text("[]", encoding="utf-8")
    with pytest.raises(AttributeError) as info:
        main([])
    assert info.value.__context__ is None
    assert "AttributeError" in _report(home).read_text(encoding="utf-8")


def test_main_crash_scrubs_current_nickname(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def rename_then_crash(pm: ProfileManager | None) -> None:
        assert pm is not None
        profile = pm.load()
        profile.alias = "Zebra42"
        pm.save(profile)
        raise RuntimeError("Zebra42 boom")

    _use_loop(monkeypatch, rename_then_crash)
    with pytest.raises(RuntimeError):
        main([])
    report = _report(home).read_text(encoding="utf-8")
    assert "Zebra42" not in report
    assert "<nick> boom" in report


def test_main_points_matplotlib_cache_into_app_folder(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _use_loop(monkeypatch, lambda _pm: None)
    main([])
    assert os.environ["MPLCONFIGDIR"] == str(home / ".cognitive_data_arcade" / "matplotlib")


def test_main_keeps_existing_matplotlib_dir(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MPLCONFIGDIR", "/somewhere")
    _use_loop(monkeypatch, lambda _pm: None)
    main([])
    assert os.environ["MPLCONFIGDIR"] == "/somewhere"
