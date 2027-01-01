"""last-error.txt: a crash leaves a local report that names no user."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

from cognitive_data_arcade.engine import crash_report
from cognitive_data_arcade.engine.crash_report import (
    LAST_ERROR_FILE,
    build_report,
    find_unscrubbed,
    scrub,
    write_report,
)


def test_last_error_file_name() -> None:
    assert LAST_ERROR_FILE == "last-error.txt"


def test_scrub_home_is_tilde() -> None:
    out = scrub("/Users/ala/x.py and /USERS/ALA/y", homes=["/Users/ala"], login=None, nickname=None)
    assert out == "~/x.py and ~/y"


def test_scrub_longest_home_form_first() -> None:
    out = scrub(
        "/private/var/home/ala/x",
        homes=["/var/home/ala", "/private/var/home/ala"],
        login=None,
        nickname=None,
    )
    assert out == "~/x"


def test_scrub_ignores_a_root_home() -> None:
    text = "/tmp/x.py C:\\Temp\\y"
    assert scrub(text, homes=["/", "C:\\"], login=None, nickname=None) == text


def test_scrub_user_segments_on_every_os() -> None:
    text = r"C:\Users\RUNNER~1\AppData c:/users/Bob/x /Users/carol/a /home/dave/b"
    out = scrub(text, homes=[], login=None, nickname=None)
    assert out == r"C:\Users\<user>\AppData c:/users/<user>/x /Users/<user>/a /home/<user>/b"


def test_scrub_spaces_polish_and_repr_paths() -> None:
    text = (
        "File \"C:\\Users\\Jan Kowalski\\a.py\" 'C:\\\\Users\\\\Jan Kowalski\\\\b' /Users/michał/c"
    )
    out = scrub(text, homes=[], login=None, nickname=None)
    assert "Jan" not in out
    assert "Kowalski" not in out
    assert "michał" not in out
    assert out.count("<user>") == 3


def test_scrub_keeps_already_scrubbed_segment() -> None:
    text = r"C:\Users\<user>\AppData /home/<user>/x"
    assert scrub(text, homes=[], login=None, nickname=None) == text


def test_scrub_login_and_nickname_whole_words_only() -> None:
    out = scrub(
        "runneradmin Runneradmin MiChAł runneradmins",
        homes=[],
        login="runneradmin",
        nickname="Michał",
    )
    assert out == "<user> <user> <nick> runneradmins"


def test_scrub_skips_short_login_and_nickname() -> None:
    assert scrub("ab x", homes=[], login="ab", nickname="x") == "ab x"


def test_find_unscrubbed() -> None:
    assert find_unscrubbed(r"C:\Users\ABCDEF~1\AppData", login=None) != []
    assert find_unscrubbed(r"C:\Users\<user>\AppData ~/x /home/<user>", login=None) == []
    assert find_unscrubbed("hello runner", login="runner") != []
    assert find_unscrubbed("hello runners", login="runner") == []


def test_build_report_header_fields_and_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    try:
        raise RuntimeError(f"boom in {tmp_path}")
    except RuntimeError as exc:
        report = build_report(exc, nickname=None)
    lines = report.splitlines()
    assert lines[0] == "Cognitive Data Arcade — last error / ostatni błąd"
    assert lines[1] == "PL: Ten plik opisuje ostatni błąd aplikacji. Nie zawiera danych osobowych."
    assert lines[2] == "    Możesz (nie musisz) pokazać go prowadzącemu."
    assert lines[3] == "EN: This file describes the app's last error. It contains no personal data."
    assert lines[4] == "    You may (but do not have to) show it to your instructor."
    assert lines[5] == ""
    for key in ("version: ", "mode: dev", "system: ", "python: ", "time: "):
        assert any(line.startswith(key) for line in lines), key
    assert "Traceback (most recent call last):" in report
    assert "RuntimeError: boom in ~" in report
    assert str(tmp_path) not in report


def test_build_report_scrubs_nickname() -> None:
    try:
        raise ValueError("cda_progress_Zebra42.json")
    except ValueError as exc:
        report = build_report(exc, nickname="Zebra42")
    assert "Zebra42" not in report
    assert "cda_progress_<nick>.json" in report


def test_write_report_creates_folder_and_overwrites(tmp_path: Path) -> None:
    target = tmp_path / "new"
    first = write_report(RuntimeError("first"), target, nickname=None)
    second = write_report(RuntimeError("second"), target, nickname=None)
    assert first == second == target / LAST_ERROR_FILE
    text = (target / LAST_ERROR_FILE).read_text(encoding="utf-8")
    assert "second" in text
    assert "first" not in text


def test_write_report_default_folder_is_app_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    path = write_report(RuntimeError("x"), None, nickname=None)
    assert path == tmp_path / ".cognitive_data_arcade" / LAST_ERROR_FILE
    assert path.is_file()


def test_write_report_returns_none_on_unwritable_folder(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x")
    assert write_report(RuntimeError("x"), blocker, nickname=None) is None


def test_write_report_without_console(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    assert write_report(RuntimeError("x"), tmp_path, nickname=None) == tmp_path / LAST_ERROR_FILE
    monkeypatch.undo()
    out, err = capfd.readouterr()
    assert out == ""
    assert err == ""


def test_write_report_survives_broken_exception(tmp_path: Path) -> None:
    class Broken(Exception):
        def __str__(self) -> str:
            raise ValueError("no str")

    result = write_report(Broken(), tmp_path, nickname=None)
    assert result is None or result.is_file()


def test_write_report_survives_failing_scrub(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*_a: object, **_kw: object) -> str:
        raise RuntimeError("scrub broke")

    monkeypatch.setattr(crash_report, "scrub", explode)
    assert write_report(RuntimeError("x"), tmp_path, nickname=None) is None


def test_crash_report_imports_only_stdlib() -> None:
    source = Path(crash_report.__file__).read_text(encoding="utf-8")
    allowed = set(sys.stdlib_module_names) | {"__future__"}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        else:
            continue
        for name in names:
            if name == "cognitive_data_arcade.engine.assets":
                continue
            assert name.split(".")[0] in allowed, name
