"""--self-check: the binary proves it can load every bundled file it needs."""

from __future__ import annotations

import io
import sys
import tempfile
from pathlib import Path

import pytest

from cognitive_data_arcade import main
from cognitive_data_arcade.engine import (
    assets,
    badges,
    challenge_loader,
    crash_report,
    fonts,
    self_check,
)


def test_badge_icon_paths_cover_both_registries() -> None:
    names = {p.name for p in badges.badge_icon_paths()}
    expected = set(badges.BADGE_ICONS.values()) | {
        b.icon_file for b in badges.ALL_MODULE_BADGES if b.icon_file
    }
    assert names == expected
    assert len(badges.badge_icon_paths()) == len(expected)


def test_run_checks_pass_in_dev_tree() -> None:
    results = self_check.run_checks()
    assert results
    assert all(r.ok for r in results), [r for r in results if not r.ok]
    names = " ".join(r.name for r in results)
    assert "Inter-Regular.ttf" in names
    assert "daily_challenges.toml" in names


def test_missing_font_fails_without_raising(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(fonts, "_FONT_DIR", tmp_path)
    results = self_check.run_checks()
    assert [r.ok for r in results if r.name.startswith("font")] == [False] * 3
    assert any(r.ok for r in results)  # the other checks still ran


def test_missing_badge_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(badges, "_ASSET_DIR", tmp_path)
    failed = [r for r in self_check.run_checks() if not r.ok]
    assert len(failed) == len(badges.badge_icon_paths())
    assert all(r.name.startswith("badge") for r in failed)


def test_missing_questions_file_fails_with_detail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(challenge_loader, "_DEFAULT_PATH", tmp_path / "nope.toml")
    [r] = [r for r in self_check.run_checks() if "daily_challenges.toml" in r.name]
    assert r.ok is False
    assert "nope.toml" in r.detail


def test_empty_questions_file_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty = tmp_path / "daily_challenges.toml"
    empty.write_text("questions = []\n")
    monkeypatch.setattr(challenge_loader, "_DEFAULT_PATH", empty)
    [r] = [r for r in self_check.run_checks() if "daily_challenges.toml" in r.name]
    assert r.ok is False


def test_format_report_final_line_passed() -> None:
    results = [
        self_check.CheckResult("a", Path("/x"), True, ""),
        self_check.CheckResult("b", Path("/y"), True, ""),
    ]
    assert self_check.format_report(results).splitlines()[-1] == "self-check: passed (2/2)"


def test_format_report_final_line_failed() -> None:
    results = [
        self_check.CheckResult("a", Path("/x"), True, ""),
        self_check.CheckResult("b", Path("/y"), False, "missing"),
    ]
    report = self_check.format_report(results)
    assert report.splitlines()[-1] == "self-check: FAILED (1 of 2)"
    assert "FAIL" in report
    assert "missing" in report


def test_format_report_header_names_mode_and_assets_dir() -> None:
    report = self_check.format_report([self_check.CheckResult("a", Path("/x"), True, "")])
    assert "(mode: dev)" in report.splitlines()[0]
    assert str(assets.assets_dir()) in report.splitlines()[1]


def test_format_report_empty_is_failed() -> None:
    assert self_check.format_report([]).splitlines()[-1] == "self-check: FAILED (0 of 0)"


def test_run_self_check_survives_non_ascii_path_on_ascii_stdout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A Polish user name in the temp path must not crash the report on a strict console."""
    weird = tmp_path / "Michał"
    weird.mkdir()
    monkeypatch.setattr(fonts, "_FONT_DIR", weird)
    buf = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(buf, encoding="ascii"))

    code = self_check.run_self_check()
    sys.stdout.flush()

    assert code == 1
    assert "Micha?" in buf.getvalue().decode("ascii")


def test_main_self_check_exits_zero_and_leaves_home_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    with pytest.raises(SystemExit) as exc:
        main(["--self-check"])
    assert exc.value.code == 0
    assert not (tmp_path / ".cognitive_data_arcade").exists()
    assert capsys.readouterr().out.splitlines()[-1].startswith("self-check: passed")


def test_main_self_check_exits_one_on_missing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(challenge_loader, "_DEFAULT_PATH", tmp_path / "nope.toml")
    with pytest.raises(SystemExit) as exc:
        main(["--self-check"])
    assert exc.value.code == 1


def _error_report_result() -> self_check.CheckResult:
    [r] = [r for r in self_check.run_checks() if r.name == "error report"]
    return r


def test_error_report_check_passes_in_dev_tree() -> None:
    r = _error_report_result()
    assert r.ok, r.detail
    assert r.detail.startswith("temp ")
    assert ", version " in r.detail
    assert r.path == Path("~") / ".cognitive_data_arcade" / crash_report.LAST_ERROR_FILE
    assert len(self_check.run_checks()) == 21


def test_error_report_check_fails_without_scrubbing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(crash_report, "scrub", lambda text, **_: text)
    monkeypatch.setattr(tempfile, "gettempdir", lambda: r"C:\Users\ABCDEF~1\AppData\Local\Temp")
    r = _error_report_result()
    assert r.ok is False
    assert "ABCDEF~1" in r.detail


def test_error_report_check_fails_without_traceback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(crash_report, "scrub", lambda text, **_: "")
    assert _error_report_result().ok is False


def test_error_report_check_writes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    self_check.run_checks()
    assert list(tmp_path.iterdir()) == []


def test_error_report_check_builds_a_real_report(monkeypatch: pytest.MonkeyPatch) -> None:
    """The header, version and system lines must build inside the binary too."""

    def broken(*_a: object, **_kw: object) -> str:
        raise RuntimeError("report broke")

    monkeypatch.setattr(crash_report, "build_report", broken)
    r = _error_report_result()
    assert r.ok is False
    assert "report broke" in r.detail
