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
