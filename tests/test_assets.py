from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

import cognitive_data_arcade.engine.assets as assets_mod
from cognitive_data_arcade.engine.assets import assets_dir


def test_assets_dir_returns_path():
    result = assets_dir()
    assert isinstance(result, Path)


def test_assets_dir_ends_with_assets():
    result = assets_dir()
    assert result.name == "assets"


def test_assets_dir_resolves_to_project_root_in_dev():
    result = assets_dir()
    # In dev mode the parent directory is the project root containing pyproject.toml
    assert (result.parent / "pyproject.toml").exists()


def test_assets_dir_under_nuitka_is_inside_extract_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nuitka onefile puts modules and --include-data-dir data in one extract dir.

    ``__file__`` is ``<extract>/cognitive_data_arcade/engine/assets.py`` and the
    bundled assets are at ``<extract>/assets``.
    """
    extract = tmp_path / "onefile_123"
    fake_file = extract / "cognitive_data_arcade" / "engine" / "assets.py"
    monkeypatch.setattr(assets_mod, "__compiled__", object(), raising=False)
    monkeypatch.setattr(assets_mod, "__file__", str(fake_file))

    assert assets_mod.assets_dir() == extract / "assets"


def test_compiled_by_nuitka_false_in_dev() -> None:
    assert assets_mod.compiled_by_nuitka() is False


def test_compiled_by_nuitka_true_when_compiled_global_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(assets_mod, "__compiled__", object(), raising=False)
    assert assets_mod.compiled_by_nuitka() is True


def test_assets_dir_ignores_sys_frozen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Nuitka never sets sys.frozen; another freezer's flag must not move assets."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "CognitiveDataArcade"))

    result = assets_mod.assets_dir()

    assert result != tmp_path / "assets"
    assert (result.parent / "pyproject.toml").exists()


def test_assets_dir_not_frozen_ignores_executable(tmp_path: Path) -> None:
    """The executable path must not influence the result."""
    fake_exe = tmp_path / "some_other_exe"
    fake_exe.touch()

    with patch.object(sys, "executable", str(fake_exe)):
        result = assets_dir()

    assert result != tmp_path / "assets"
    assert result.name == "assets"
