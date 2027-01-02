"""``--self-check``: prove that a build can load every bundled file the app needs.

The release workflow runs ``CognitiveDataArcade --self-check`` after building each
binary. The checks go through the same functions the app uses to find its files
(``fonts.font_file``, ``badges.badge_icon_paths``, ``challenge_loader.load_questions``),
so a pass means the running app finds them too, not just that they exist somewhere.
The last item proves that a crash report (``last-error.txt``) built inside this
binary hides the user's name, including the short Windows path form.
Nothing is written to the user's home, no audio starts and no window opens.
"""

from __future__ import annotations

import io
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import get_args

import pygame

from cognitive_data_arcade.engine import badges, challenge_loader, crash_report, fonts
from cognitive_data_arcade.engine.assets import assets_dir, compiled_by_nuitka

_FONT_TEST_PX = 16


@dataclass(frozen=True)
class CheckResult:
    """Outcome of one bundled-file check."""

    name: str
    path: Path
    ok: bool
    detail: str


def _error(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def _check_font(weight: fonts.FontWeight) -> CheckResult:
    path = fonts.font_file(weight)
    name = f"font {path.name}"
    try:
        if not path.is_file():
            return CheckResult(name, path, False, "missing")
        pygame.font.Font(str(path), _FONT_TEST_PX)
    except Exception as exc:
        return CheckResult(name, path, False, _error(exc))
    return CheckResult(name, path, True, "")


def _check_badge(path: Path) -> CheckResult:
    name = f"badge {path.name}"
    try:
        if not path.is_file():
            return CheckResult(name, path, False, "missing")
        pygame.image.load(str(path))
    except Exception as exc:
        return CheckResult(name, path, False, _error(exc))
    return CheckResult(name, path, True, "")


def _check_questions() -> CheckResult:
    path = challenge_loader._DEFAULT_PATH
    name = "questions daily_challenges.toml"
    try:
        questions = challenge_loader.load_questions()
    except Exception as exc:
        return CheckResult(name, path, False, _error(exc))
    if not questions:
        return CheckResult(name, path, False, "no questions")
    return CheckResult(name, path, True, f"{len(questions)} questions")


_SAMPLE_ERROR = "self-check sample error"


def _check_error_report() -> CheckResult:
    """Build a real report and scrub it with the real home and temp paths, in memory only."""
    name = "error report"
    path = Path("~") / ".cognitive_data_arcade" / crash_report.LAST_ERROR_FILE
    try:
        try:
            raise RuntimeError(_SAMPLE_ERROR)
        except RuntimeError as exc:
            report = crash_report.build_report(exc, nickname=None)
        homes = crash_report.home_forms()
        temp = tempfile.gettempdir()
        login = crash_report.login_name()
        raw = "\n".join([report, *homes, temp, __file__])
        cleaned = crash_report.scrub(raw, homes=homes, login=login, nickname=None)
        if f"RuntimeError: {_SAMPLE_ERROR}" not in cleaned:
            return CheckResult(name, path, False, "traceback missing")
        left = crash_report.find_unscrubbed(cleaned, login=login)
        if left:
            return CheckResult(name, path, False, f"user name left: {left[0]}")
        shown = crash_report.scrub(temp, homes=homes, login=login, nickname=None)
        version = next(
            (
                line[len("version: ") :]
                for line in cleaned.splitlines()
                if line.startswith("version: ")
            ),
            "missing",
        )
    except Exception as exc:
        return CheckResult(name, path, False, _error(exc))
    return CheckResult(name, path, True, f"temp {shown}, version {version}")


def run_checks() -> list[CheckResult]:
    """Check every bundled file; one failure never hides the others."""
    pygame.font.init()
    results = [_check_font(weight) for weight in get_args(fonts.FontWeight)]
    results += [_check_badge(path) for path in badges.badge_icon_paths()]
    results.append(_check_questions())
    results.append(_check_error_report())
    return results


def format_report(results: list[CheckResult]) -> str:
    """Human-readable report whose last line is the CI sentinel."""
    mode = "nuitka" if compiled_by_nuitka() else "dev"
    lines = [
        f"Cognitive Data Arcade self-check (mode: {mode})",
        f"assets: {assets_dir()}",
    ]
    for r in results:
        status = "OK  " if r.ok else "FAIL"
        line = f"{status} {r.name}  {r.path}"
        if r.detail:
            line += f"  ({r.detail})"
        lines.append(line)
    failed = sum(1 for r in results if not r.ok)
    if results and not failed:
        lines.append(f"self-check: passed ({len(results)}/{len(results)})")
    else:
        lines.append(f"self-check: FAILED ({failed} of {len(results)})")
    return "\n".join(lines)


def run_self_check() -> int:
    """Print the report and return the process exit code (0 = every file loads)."""
    if isinstance(sys.stdout, io.TextIOWrapper):
        # A non-ASCII temp path on a strict Windows console must not crash the report.
        sys.stdout.reconfigure(errors="replace")
    results = run_checks()
    print(format_report(results))
    return 0 if results and all(r.ok for r in results) else 1
