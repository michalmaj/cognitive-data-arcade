"""The landing-page READMEs: links resolve and the facts match the app.

The READMEs promise students exact file names, a data folder, module names and
on-screen labels. These tests read those facts from the code, so a rename in the
app fails here instead of leaving the front page of the repository stale.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from cognitive_data_arcade.data.lesson_catalogue import MODULES
from cognitive_data_arcade.engine.app_paths import default_app_paths
from cognitive_data_arcade.engine.i18n import get_strings

ROOT = Path(__file__).resolve().parent.parent

# README file name -> language of its text.
READMES: dict[str, str] = {"README.md": "en", "README.pl.md": "pl"}

_FENCE = re.compile(r"^[ \t]*```.*?^[ \t]*```", re.MULTILINE | re.DOTALL)
_LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_HEADING = re.compile(r"^(#{1,6})\s", re.MULTILINE)


def _text(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _strip_code(text: str) -> str:
    """The text without fenced code blocks."""
    return _FENCE.sub("", text)


def _links(text: str) -> list[str]:
    """Markdown link targets outside fenced code blocks, in order."""
    return _LINK.findall(_strip_code(text))


def _headings(text: str) -> list[int]:
    """Heading levels outside fenced code blocks, in order."""
    return [len(m.group(1)) for m in _HEADING.finditer(_strip_code(text))]


def _release_artifacts() -> list[str]:
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    return re.findall(r"artifact:\s*(\S+)", workflow)


@pytest.fixture(params=sorted(READMES))
def name(request: pytest.FixtureRequest) -> str:
    return request.param


def test_relative_links_resolve(name: str) -> None:
    for target in _links(_text(name)):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        path = target.split("#", 1)[0]
        assert (ROOT / path).exists(), f"{name}: broken link {target!r}"


def test_release_artifacts_named(name: str) -> None:
    artifacts = _release_artifacts()
    assert len(artifacts) == 3
    text = _text(name)
    for artifact in artifacts:
        assert artifact in text, f"{name}: missing download {artifact!r}"


def test_data_dir_named(name: str) -> None:
    generated = default_app_paths().generated_data_dir.relative_to(Path.home())
    assert f"~/{generated.as_posix()}/" in _text(name)


def _row_matches(row: str, number: int, module_name: str, lessons: int) -> bool:
    """Whether a course-table row lists this module with this many lessons."""
    cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
    return len(cells) >= 3 and cells[:3] == [str(number), module_name, str(lessons)]


def test_row_check_reads_the_lessons_cell_not_the_module_number() -> None:
    row = "| 3 | Statistics | 4 | Distributions |"
    assert _row_matches(row, 3, "Statistics", 4)
    assert not _row_matches(row, 3, "Statistics", 3)
    assert not _row_matches(row, 2, "Statistics", 4)


def test_course_table_matches_catalogue(name: str) -> None:
    lang = READMES[name]
    rows = [line for line in _text(name).splitlines() if line.startswith("|")]
    for module in MODULES:
        number, module_name, lessons = module.idx + 1, module.name(lang), len(module.lessons)
        assert any(_row_matches(row, number, module_name, lessons) for row in rows), (
            f"{name}: no course row {number} for {module_name!r} with {lessons} lessons"
        )


def test_ui_labels_match_app(name: str) -> None:
    s = get_strings(READMES[name])
    text = _text(name)
    for label in (s.label_play_game, s.label_theory_lesson, s.goals_heading, s.goals_check_heading):
        assert label in text, f"{name}: missing on-screen label {label!r}"


def test_no_separate_assets_folder(name: str) -> None:
    assert "assets" not in _strip_code(_text(name)).lower()


def test_mac_build_is_apple_silicon(name: str) -> None:
    assert "Apple Silicon" in _text(name)


def test_readmes_have_the_same_sections() -> None:
    english, polish = _headings(_text("README.md")), _headings(_text("README.pl.md"))
    assert english == polish
    assert len(english) >= 8


def test_language_switch_links_both_ways() -> None:
    for name, other in (("README.md", "README.pl.md"), ("README.pl.md", "README.md")):
        top = "\n".join(_text(name).splitlines()[:5])
        assert f"]({other})" in top, f"{name}: no link to {other} at the top"


def test_polish_readme_is_gender_neutral() -> None:
    gendered = re.findall(r"\b\w+(?:łeś|łaś)\b", _strip_code(_text("README.pl.md")))
    assert gendered == []


def _bullet(text: str, label: str) -> str:
    """The download list item that starts with ``- **<label>**``, with its sub-lines."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"- **{label}**"))
    item = [lines[start]]
    for line in lines[start + 1 :]:
        if line.startswith("- **") or (line.strip() and not line[0].isspace()):
            break
        item.append(line)
    return "\n".join(item)


OPEN_ANYWAY = {"README.md": "Open Anyway", "README.pl.md": "Otwórz mimo to"}
ONE_FILE = {"README.md": "The app is one file", "README.pl.md": "Aplikacja to jeden plik"}


def test_macos_steps_need_no_terminal(name: str) -> None:
    """The students struggled with the terminal: on a Mac the app opens by double-click."""
    mac = _bullet(_text(name), "macOS")
    assert "CognitiveDataArcade-macos.zip" in mac and "CognitiveDataArcade.app" in mac
    assert OPEN_ANYWAY[name] in mac
    for forbidden in ("chmod", "./", "```", "Terminal"):
        assert forbidden not in mac, forbidden


TRASH = {"README.md": "Move to Trash", "README.pl.md": "Przenieś do Kosza"}
PASSWORD = {"README.md": "password", "README.pl.md": "hasło"}


def test_macos_steps_cover_older_dialogs_and_the_password(name: str) -> None:
    """macOS 13/14 show no Done button; a student must not pick Move to Trash instead."""
    mac = _bullet(_text(name), "macOS")
    assert f"not **{TRASH[name]}**" in mac or f"nie **{TRASH[name]}**" in mac
    assert PASSWORD[name] in mac


def test_linux_steps_say_where_to_run(name: str) -> None:
    linux = _bullet(_text(name), "Linux")
    assert "cd ~/Downloads" in linux
    assert "chmod +x CognitiveDataArcade-linux" in linux
    assert "./CognitiveDataArcade-linux" in linux


def test_download_is_not_called_one_file(name: str) -> None:
    """On macOS the download is a zip holding an app bundle, not one file."""
    assert ONE_FILE[name] not in _text(name)
