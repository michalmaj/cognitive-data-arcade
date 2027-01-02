"""``last-error.txt``: a local description of the app's last crash.

Since the macOS app and the Windows exe have no console, a crash would otherwise
leave nothing behind. ``main()`` calls :func:`write_report` when the normal run
raises. The report holds the app version, the system and the traceback, and never
the student's user name or nickname: home paths become ``~``, the folder after a
users root becomes ``<user>``, the login name ``<user>`` and the nickname
``<nick>``. Nothing is sent anywhere; the student decides whether to show it.

Only the standard library is used, so a broken Pygame or Matplotlib install cannot
stop the report from being written.
"""

from __future__ import annotations

import getpass
import platform
import re
import traceback
from collections.abc import Iterable
from datetime import datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from cognitive_data_arcade.engine.assets import compiled_by_nuitka

LAST_ERROR_FILE = "last-error.txt"

_HEADER = (
    "Cognitive Data Arcade — last error / ostatni błąd\n"
    "PL: Ten plik opisuje ostatni błąd aplikacji. Nie zawiera danych osobowych.\n"
    "    Możesz (nie musisz) pokazać go prowadzącemu.\n"
    "EN: This file describes the app's last error. It contains no personal data.\n"
    "    You may (but do not have to) show it to your instructor.\n"
)

# The folder right after a users root. Windows separators may be doubled by repr();
# Windows folder names may contain spaces, macOS and Linux account names do not.
_WINDOWS_USER = re.compile(r"(?i)([A-Za-z]:[\\/]+Users[\\/]+)([^\\/\r\n\"']+)")
_POSIX_USER = re.compile(r"(?i)(/Users/|/home/)([^/\s\"']+)")
_USER = "<user>"
_NICK = "<nick>"
_MIN_NAME = 3  # shorter names would match inside ordinary words
_MIN_HOME = 4  # never treat "/" or "C:\" as a home folder


def home_forms() -> list[str]:
    """The home folder as written and as resolved, longest first; [] if unknown."""
    try:
        home = Path.home()
        forms = {str(home), str(home.resolve())}
    except Exception:
        return []
    return sorted(forms, key=len, reverse=True)


def login_name() -> str | None:
    """The OS login name, or None when it cannot be found."""
    try:
        return getpass.getuser()
    except Exception:
        return None


def _name_pattern(name: str) -> re.Pattern[str]:
    # Case-insensitive, and not part of a longer word or number.
    return re.compile(r"(?i)(?<![^\W_])" + re.escape(name) + r"(?![^\W_])")


def _usable(name: str | None) -> bool:
    return name is not None and len(name) >= _MIN_NAME


def scrub(text: str, *, homes: Iterable[str], login: str | None, nickname: str | None) -> str:
    """Remove the home path, user folder names, the login and the nickname from text."""
    for home in sorted(homes, key=len, reverse=True):
        if len(home) >= _MIN_HOME:
            text = re.sub(re.escape(home), "~", text, flags=re.IGNORECASE)
    text = _WINDOWS_USER.sub(lambda m: m.group(1) + _USER, text)
    text = _POSIX_USER.sub(lambda m: m.group(1) + _USER, text)
    if login is not None and _usable(login):
        text = _name_pattern(login).sub(_USER, text)
    if nickname is not None and _usable(nickname):
        text = _name_pattern(nickname).sub(_NICK, text)
    return text


def find_unscrubbed(text: str, *, login: str | None) -> list[str]:
    """User folder names and the login name still present in text (empty = clean)."""
    left = [
        m.group(0)
        for pattern in (_WINDOWS_USER, _POSIX_USER)
        for m in pattern.finditer(text)
        if m.group(2) != _USER
    ]
    if login is not None and _usable(login):
        left += _name_pattern(login).findall(text)
    return left


def _app_version() -> str:
    try:
        return version("cognitive-data-arcade")
    except PackageNotFoundError:
        return "unknown"


def build_report(exc: BaseException, *, nickname: str | None) -> str:
    """The full, scrubbed report text for exc."""
    mode = "nuitka" if compiled_by_nuitka() else "dev"
    fields = (
        f"version: {_app_version()}\n"
        f"mode: {mode}\n"
        f"system: {platform.system()} {platform.release()} {platform.machine()}\n"
        f"python: {platform.python_version()}\n"
        f"time: {datetime.now().astimezone().isoformat(timespec='minutes')}\n"
    )
    trace = "".join(traceback.format_exception(exc))
    raw = f"{_HEADER}\n{fields}\n{trace}"
    return scrub(raw, homes=home_forms(), login=login_name(), nickname=nickname)


def write_report(
    exc: BaseException, directory: Path | None, *, nickname: str | None
) -> Path | None:
    """Write the report to directory/last-error.txt; never raises, never prints.

    ``directory=None`` means ``~/.cognitive_data_arcade``. Returns the written file,
    or None when the report could not be built or written.
    """
    try:
        folder = directory if directory is not None else Path.home() / ".cognitive_data_arcade"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / LAST_ERROR_FILE
        path.write_text(build_report(exc, nickname=nickname), encoding="utf-8")
    except Exception:
        return None
    return path
