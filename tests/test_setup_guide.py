"""The student setup guides: they match the app, the README and each other.

SETUP.md / SETUP.pl.md are what a student reads when the README's quick steps are
not enough. They name files, folders, on-screen labels and keys; these tests read
those facts from the code and the release workflow, so a rename in the app fails
here instead of leaving the guide stale.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from cognitive_data_arcade.engine.app_paths import default_app_paths
from cognitive_data_arcade.engine.crash_report import LAST_ERROR_FILE
from cognitive_data_arcade.ui import reset_confirm_scene

ROOT = Path(__file__).resolve().parent.parent
GUIDES: dict[str, str] = {"SETUP.md": "en", "SETUP.pl.md": "pl"}
WORKFLOW = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
PROFILE_SCREEN = (ROOT / "src" / "cognitive_data_arcade" / "ui" / "profile_screen.py").read_text(
    encoding="utf-8"
)

_FENCE = re.compile(r"^[ \t]*```.*?^[ \t]*```", re.MULTILINE | re.DOTALL)
_LINK = re.compile(r"\]\(([^)\s]+)\)")
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)


def _text(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _prose(text: str) -> str:
    return _FENCE.sub("", text)


def _headings(text: str) -> list[tuple[int, str]]:
    return [(len(m.group(1)), m.group(2).strip()) for m in _HEADING.finditer(_prose(text))]


def _slug(heading: str) -> str:
    """GitHub's anchor for a heading: lower case, punctuation dropped, spaces to '-'."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def _section(text: str, heading: str) -> str:
    """The text under a heading, up to the next heading of the same or higher level."""
    lines = _prose(text).splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == heading)
    level = len(heading) - len(heading.lstrip("#"))
    end = next(
        (
            j
            for j in range(start + 1, len(lines))
            if _HEADING.match(lines[j]) and len(lines[j]) - len(lines[j].lstrip("#")) <= level
        ),
        len(lines),
    )
    return "\n".join(lines[start:end])


@pytest.fixture(params=sorted(GUIDES))
def name(request: pytest.FixtureRequest) -> str:
    return request.param


def test_guides_have_the_same_sections() -> None:
    english = [level for level, _ in _headings(_text("SETUP.md"))]
    polish = [level for level, _ in _headings(_text("SETUP.pl.md"))]
    assert english == polish
    assert english.count(2) >= 6


def test_language_switch_links_both_ways() -> None:
    for name, other in (("SETUP.md", "SETUP.pl.md"), ("SETUP.pl.md", "SETUP.md")):
        top = "\n".join(_text(name).splitlines()[:5])
        assert f"]({other})" in top, f"{name}: no link to {other} at the top"


def test_relative_links_resolve(name: str) -> None:
    own = {_slug(h) for _, h in _headings(_text(name))}
    for target in _LINK.findall(_prose(_text(name))):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        path, _, anchor = target.partition("#")
        if path:
            assert (ROOT / path).exists(), f"{name}: broken link {target!r}"
        if anchor:
            anchors = own if not path else {_slug(h) for _, h in _headings(_text(path))}
            assert anchor in anchors, f"{name}: no heading for {target!r}"


def test_release_artifacts_named(name: str) -> None:
    artifacts = re.findall(r"artifact:\s*(\S+)", WORKFLOW)
    assert len(artifacts) == 3
    for artifact in artifacts:
        assert f"`{artifact}`" in _text(name), artifact


@pytest.mark.parametrize(
    "stale",
    [
        "assets/",
        "uv sync",
        "uv run",
        "git clone",
        "Option B",
        "Opcja B",
        "Option C",
        "Opcja C",
        "chmod +x CognitiveDataArcade-macos",
        "scripts/build.sh",
    ],
)
def test_no_stale_content(name: str, stale: str) -> None:
    assert stale not in _text(name)


MACOS_LABELS = {
    "en": [
        "**Done**",
        "**Cancel**",
        "**OK**",
        "not **Move to Trash**",
        "**System Settings → Privacy & Security**",
        "**Open Anyway**",
        "password",
    ],
    "pl": [
        "**Gotowe**",
        "**Anuluj**",
        "**OK**",
        "nie **Przenieś do Kosza**",
        "**Ustawienia systemowe → Prywatność i ochrona**",
        "**Otwórz mimo to**",
        "hasło",
    ],
}


def _flat(text: str) -> str:
    """Text with every line break and run of spaces as one space (wrapping varies)."""
    return " ".join(text.split())


def test_macos_labels_match_readme(name: str) -> None:
    readme = _flat(_text("README.md" if GUIDES[name] == "en" else "README.pl.md"))
    guide = _flat(_text(name))
    for label in MACOS_LABELS[GUIDES[name]]:
        assert label in guide, label
        assert label in readme, f"README lost {label!r}; update both"


def test_no_unverified_browser_labels(name: str) -> None:
    """Edge/Chrome button names were not found on a vendor page: describe, do not quote."""
    for label in ("Keep anyway", "Zachowaj mimo to", "**Keep**", "**Zachowaj**"):
        assert label not in _text(name)


def test_reset_options_named_as_in_app(name: str) -> None:
    index = 1 if GUIDES[name] == "en" else 0
    for option in reset_confirm_scene._OPTIONS:
        assert f"**{option[index]}**" in _text(name), option[index]


def test_logout_named_as_in_app(name: str) -> None:
    label = "Log out & reset data" if GUIDES[name] == "en" else "Wyloguj i zresetuj dane"
    assert f'"{label}"' in PROFILE_SCREEN
    assert f"**{label}**" in _text(name)


def test_data_folder_error_file_and_keys_named(name: str) -> None:
    folder = default_app_paths().profile_dir.name
    assert "cda_progress_" in PROFILE_SCREEN
    for needle in (
        f"~/{folder}",
        LAST_ERROR_FILE,
        f"%USERPROFILE%\\{folder}",
        "Ctrl+H",
        "Shift-Command-G",
        "cda_progress_",
        "**F11**",
        "SDL_VIDEODRIVER=x11",
        "matplotlib/",
    ):
        assert needle in _text(name), needle


def test_linux_terminal_steps_come_first(name: str) -> None:
    linux = _section(_text(name), "### Linux")
    terminal = linux.index("chmod +x CognitiveDataArcade-linux")
    file_manager = linux.index("file manager" if GUIDES[name] == "en" else "menedżerze plików")
    assert terminal < file_manager


def test_never_advises_turning_off_the_antivirus(name: str) -> None:
    text = _text(name)
    if GUIDES[name] == "en":
        assert "Do not turn off your antivirus." in text
        assert "disable" not in text.lower()
    else:
        assert "Nie wyłączaj programu antywirusowego." in text
        assert not re.search(r"\bwyłącz\b", text)


def test_polish_guide_is_gender_neutral() -> None:
    gendered = re.findall(r"\b\w+(?:łeś|łaś)\b", _prose(_text("SETUP.pl.md")))
    assert gendered == []


CONTRIBUTING = {"CONTRIBUTING.md": "README.md", "CONTRIBUTING.pl.md": "README.pl.md"}


@pytest.mark.parametrize("guide", sorted(CONTRIBUTING))
def test_contributing_explains_the_build(guide: str) -> None:
    text = _text(guide)
    match = re.search(r"nuitka==([\d.]+)", WORKFLOW)
    assert match is not None
    for needle in (
        "bash scripts/build.sh",
        "--self-check",
        f"nuitka=={match.group(1)}",
        "dist/CognitiveDataArcade.app",
        "dist/CognitiveDataArcade-macos.zip",
        ".github/workflows/release.yml",
    ):
        assert needle in text, needle


def test_contributing_guides_have_the_same_sections() -> None:
    english = [level for level, _ in _headings(_text("CONTRIBUTING.md"))]
    polish = [level for level, _ in _headings(_text("CONTRIBUTING.pl.md"))]
    assert english == polish


@pytest.mark.parametrize("guide", sorted(CONTRIBUTING))
def test_readme_developers_link_the_build_section(guide: str) -> None:
    readme = CONTRIBUTING[guide]
    anchors = {_slug(h) for _, h in _headings(_text(guide))}
    targets = [t for t in _LINK.findall(_prose(_text(readme))) if t.startswith(f"{guide}#")]
    assert targets, f"{readme}: no link into {guide}"
    for target in targets:
        anchor = target.partition("#")[2]
        assert anchor in anchors, target
        assert "build" in anchor or "budowanie" in anchor, target


UPDATE_STEPS = {"en": ("steps 2 and 3", "step 3 once more"), "pl": ("kroki 2 i 3", "krok 3")}


def test_macos_update_repeats_the_blocked_open(name: str) -> None:
    """Open Anyway only appears after a blocked attempt, so step 2 comes back too."""
    wanted, stale = UPDATE_STEPS[GUIDES[name]]
    text = _flat(_text(name))
    assert text.count(wanted) == 2  # in the macOS section and in Updating
    assert stale not in text


def _paragraph(text: str, start: str) -> str:
    begin = text.index(start)
    end = text.find("\n\n", begin)
    return _flat(text[begin : end if end != -1 else len(text)])


def test_logout_is_confirmed_and_asks_at_once(name: str) -> None:
    label = "Log out & reset data" if GUIDES[name] == "en" else "Wyloguj i zresetuj dane"
    paragraph = _paragraph(_text(name), f"**{label}**")
    assert "Enter" in paragraph
    assert "next start" not in paragraph
    assert "następnym uruchomieniu" not in paragraph


@pytest.mark.parametrize("guide", ["SETUP.pl.md", "CONTRIBUTING.pl.md"])
def test_polish_wording(guide: str) -> None:
    text = _flat(_text(guide))
    for wrong in (
        "do **Ustawienia systemowe",
        "w **Ustawienia systemowe",
        "wybierz zachowanie pliku",
        "chyba że uruchomiony",
        "dla studentów, którzy",
        "nie pokazuje Otwórz mimo to",
    ):
        assert wrong not in text, wrong
