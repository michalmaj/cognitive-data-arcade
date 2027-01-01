"""Guard the release packaging: bundled data, self-check on every build, tag-only publish.

Text-based on purpose: the project has no YAML library, and these are the few lines
whose removal would silently ship broken binaries again.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
WORKFLOW = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
BUILD_SH = (ROOT / "scripts" / "build.sh").read_text(encoding="utf-8")


def _pr_paths() -> list[str]:
    """The quoted items under ``on.pull_request.paths``, in file order."""
    lines = WORKFLOW.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "pull_request:")
    indent = len(lines[start]) - len(lines[start].lstrip())
    items: list[str] = []
    in_paths = False
    for line in lines[start + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        if line.strip() == "paths:":
            in_paths = True
            continue
        m = re.match(r'\s*-\s*"([^"]+)"\s*$', line)
        if in_paths and m:
            items.append(m.group(1))
    return items


def _step(name: str) -> str:
    """Text of the workflow step called *name*, up to the next step."""
    start = WORKFLOW.index(f"- name: {name}")
    rest = WORKFLOW[start + 1 :]
    ends = [i for i in (rest.find("\n      - name:"), rest.find("\n      - uses:")) if i != -1]
    return WORKFLOW[start : start + 1 + min(ends)] if ends else WORKFLOW[start:]


def _matrix() -> dict[str, dict[str, str]]:
    """The build matrix ``include:`` entries keyed by ``os``, values unquoted."""
    block = WORKFLOW.split("include:")[1].split("runs-on:")[0]
    entries: dict[str, dict[str, str]] = {}
    current: dict[str, str] = {}
    for line in block.splitlines():
        m = re.match(r"\s*(-\s+)?(\w+):\s*(.*)$", line)
        if not m:
            continue
        if m.group(1):
            current = {}
        value = m.group(3).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        current[m.group(2)] = value
        if m.group(2) == "os":
            entries[value] = current
    return entries


def test_nuitka_bundles_assets_and_package_data() -> None:
    for text in (WORKFLOW, BUILD_SH):
        assert "--include-package-data=cognitive_data_arcade" in text
        assert re.search(r"--include-data-dir=\S*assets=assets", text)


def test_workflow_triggers() -> None:
    on = WORKFLOW.split("\njobs:")[0]
    assert "tags:" in on and '"v*"' in on
    assert "pull_request:" in on
    assert "workflow_dispatch:" in on


def test_paths_filter_order() -> None:
    paths = _pr_paths()
    i_all = paths.index("src/cognitive_data_arcade/**")
    i_neg = paths.index("!src/cognitive_data_arcade/**/*.py")
    i_mod = paths.index("src/cognitive_data_arcade/engine/assets.py")
    assert i_all < i_neg < i_mod
    assert ".github/workflows/release.yml" in paths
    assert "assets/**" in paths


def test_paths_filter_files_exist() -> None:
    paths = _pr_paths()
    assert paths
    for p in paths:
        if not any(ch in p for ch in "*!"):
            assert (ROOT / p).is_file(), p


def test_self_check_step_has_timeout_and_sentinel() -> None:
    step = _step("Self-check the binary")
    assert "--self-check" in step
    assert "self-check: passed" in step
    assert re.search(r"timeout-minutes:\s*\d+", step)
    assert "SDL_VIDEODRIVER: dummy" in step


def test_release_job_only_on_tags() -> None:
    release = WORKFLOW.split("\n  release:")[1]
    assert "if: startsWith(github.ref, 'refs/tags/v')" in release


def test_pr_builds_cancel_stale_runs_only_for_prs() -> None:
    assert "cancel-in-progress: ${{ github.event_name == 'pull_request' }}" in WORKFLOW


def test_matrix_does_not_fail_fast() -> None:
    """One OS failing must not cancel the others: each build reports its own result."""
    strategy = WORKFLOW.split("strategy:")[1].split("matrix:")[0]
    assert "fail-fast: false" in strategy


def test_artifact_retention_stays_one_day() -> None:
    assert "retention-days: 1" in WORKFLOW


def test_nuitka_version_is_pinned() -> None:
    """An unpinned install picked up Nuitka 4.5 the day after its release, and it
    crashed compiling numpy; a new Nuitka must arrive through a reviewed PR build."""
    assert re.search(r'uv pip install "nuitka==\d+\.\d+(\.\d+)?"', WORKFLOW)


def test_matrix_modes_and_artifacts_per_os() -> None:
    m = _matrix()
    assert m["macos-latest"]["mode"] == "app"
    assert m["windows-latest"]["mode"] == "onefile"
    assert m["ubuntu-latest"]["mode"] == "onefile"
    assert m["macos-latest"]["artifact"] == "CognitiveDataArcade-macos.zip"
    assert m["windows-latest"]["artifact"] == "CognitiveDataArcade-windows.exe"
    assert m["ubuntu-latest"]["artifact"] == "CognitiveDataArcade-linux"
    build = _step("Build standalone executable")
    assert "--mode=${{ matrix.mode }}" in build and "${{ matrix.flags }}" in build
    # --mode= cannot be combined with the deprecated mode flags.
    assert "--onefile" not in WORKFLOW


def test_per_os_flags_only_on_their_os() -> None:
    m = _matrix()
    assert "--windows-console-mode=attach" in m["windows-latest"]["flags"]
    mac = m["macos-latest"]["flags"]
    assert "--output-folder-name=CognitiveDataArcade" in mac
    assert '--macos-app-name="Cognitive Data Arcade"' in mac
    for os_name in ("macos-latest", "ubuntu-latest"):
        assert "windows-console" not in m[os_name]["flags"]
    for os_name in ("windows-latest", "ubuntu-latest"):
        assert "macos" not in m[os_name]["flags"]


def test_macos_bundle_is_zipped_with_ditto() -> None:
    """ditto keeps the execute bit, symlinks and the signatures' extended attributes."""
    step = _step("Zip the app bundle (macOS)")
    assert "if: matrix.os == 'macos-latest'" in step
    assert (
        'ditto -c -k --keepParent dist/CognitiveDataArcade.app "dist/${{ matrix.artifact }}"'
        in step
    )
    assert "if: matrix.os != 'macos-latest'" in _step("Rename artifact")
    assert "if: matrix.os == 'ubuntu-latest'" in _step("Set executable bit (Linux)")


def test_macos_checks_the_extracted_zip() -> None:
    """The self-check and signature check run on what a student unzips, not on dist/."""
    extract = _step("Extract the zip like a student (macOS)")
    assert "ditto -x -k" in extract and "$RUNNER_TEMP/extracted" in extract
    sign = _step("Verify the app signature (macOS)")
    assert sign.count("codesign --verify --deep --strict --verbose=2") == 2
    assert "dist/CognitiveDataArcade.app" in sign
    assert "$RUNNER_TEMP/extracted/CognitiveDataArcade.app" in sign
    check = _step("Self-check the binary")
    assert "CognitiveDataArcade.app/Contents/MacOS/CognitiveDataArcade" in check
    assert "pwd -P" in check and "/CognitiveDataArcade.app/Contents/MacOS/assets" in check
    names = (
        "Build standalone executable",
        "Zip the app bundle (macOS)",
        "Extract the zip like a student (macOS)",
        "Verify the app signature (macOS)",
        "Self-check the binary",
        "Upload artifact",
    )
    order = [WORKFLOW.index(f"- name: {n}") for n in names]
    assert order == sorted(order)


def test_self_check_requires_nuitka_mode() -> None:
    assert "(mode: nuitka)" in _step("Self-check the binary")


def test_linux_self_check_runs_without_system_sdl() -> None:
    """The binary must not lean on the runner's SDL: students have none installed."""
    step = _step("Remove system SDL (Linux)")
    assert "if: matrix.os == 'ubuntu-latest'" in step
    assert "libsdl2-dev" in step and "libsdl2-2.0-0" in step
    assert "ldconfig -p" in step and "libSDL2-2.0.so.0" in step
    build = WORKFLOW.index("- name: Build standalone executable")
    remove = WORKFLOW.index("- name: Remove system SDL (Linux)")
    assert build < remove < WORKFLOW.index("- name: Self-check the binary")


def test_release_uploads_every_artifact_or_fails() -> None:
    """A wrong path only shows at tag time, so it must fail the release, not skip a file."""
    release = WORKFLOW.split("\n  release:")[1]
    files = re.findall(r"^\s+(dist/\S+)$", release, re.MULTILINE)
    artifacts = [entry["artifact"] for entry in _matrix().values()]
    assert files == [f"dist/{a}/{a}" for a in artifacts]
    assert "fail_on_unmatched_files: true" in release


def test_build_script_uses_the_workflow_nuitka_version() -> None:
    ci = re.search(r'"nuitka==([\d.]+)"', WORKFLOW)
    assert ci is not None
    assert f'"nuitka=={ci.group(1)}"' in BUILD_SH
    # uv add would rewrite pyproject.toml and uv.lock on every contributor's machine.
    assert "uv add" not in BUILD_SH


def test_build_script_matches_workflow_modes_and_flags() -> None:
    assert "--onefile" not in BUILD_SH
    assert "--mode=app" in BUILD_SH and "--mode=onefile" in BUILD_SH
    for entry in _matrix().values():
        for flag in entry["flags"].split(" --"):
            if flag.strip():
                assert flag.strip().lstrip("-") in BUILD_SH, flag
    assert "ditto -c -k --keepParent" in BUILD_SH


def _body() -> str:
    """The release notes text (the ``body:`` block of the release step)."""
    return WORKFLOW.split("body: |")[1].split("files: |")[0]


def test_release_body_matches_readme() -> None:
    body = _body()
    for artifact in (entry["artifact"] for entry in _matrix().values()):
        assert artifact in body, artifact
    assert "CognitiveDataArcade.app" in body
    assert "Open Anyway" in body and "Otwórz mimo to" in body
    assert "README.pl.md" in body and "github.com/michalmaj/cognitive-data-arcade" in body
    # Claims CI does not verify, or that the app bundle made wrong.
    for claim in (
        "macOS 12",
        "22.04",
        "right-click",
        "prawym",
        "libsdl2",
        "chmod +x CognitiveDataArcade-macos",
    ):
        assert claim not in body, claim


def test_macos_bundle_id_is_reverse_dns() -> None:
    """Without it Nuitka uses the display name, spaces included, as CFBundleIdentifier;
    the first shipped bundle fixes the app's identity."""
    mac = _matrix()["macos-latest"]["flags"]
    m = re.search(r"--macos-signed-app-name=(\S+)", mac)
    assert m is not None
    assert re.fullmatch(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+){2,}", m.group(1))


def test_release_body_macos_steps_match_readme() -> None:
    body = _body()
    assert "not **Move to Trash**" in body and "nie **Przenieś do Kosza**" in body
    assert "password" in body and "hasło" in body
    # A UI label after "w" reads as broken Polish; README uses "otwórz …".
    assert "w **Ustawienia systemowe" not in body
    assert "otwórz **Ustawienia systemowe → Prywatność i ochrona**" in body


def test_release_body_links_setup() -> None:
    body = _body()
    assert "blob/main/SETUP.pl.md" in body
    assert "blob/main/SETUP.md" in body


def test_pr_build_runs_when_a_self_checked_module_changes() -> None:
    """Every engine module --self-check goes through must retrigger the binary build."""
    import ast

    source = (ROOT / "src" / "cognitive_data_arcade" / "engine" / "self_check.py").read_text(
        encoding="utf-8"
    )
    used = {
        alias.name
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom) and node.module == "cognitive_data_arcade.engine"
        for alias in node.names
    }
    assert "crash_report" in used
    paths = _pr_paths()
    for module in sorted(used):
        assert f"src/cognitive_data_arcade/engine/{module}.py" in paths, module
