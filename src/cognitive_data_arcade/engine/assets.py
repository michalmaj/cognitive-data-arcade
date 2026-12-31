"""Asset path resolver: returns the assets/ directory in dev mode and in Nuitka binaries."""

from __future__ import annotations

from pathlib import Path


def compiled_by_nuitka() -> bool:
    """True when this module runs inside a Nuitka-compiled binary.

    Nuitka does not set ``sys.frozen``; it puts a ``__compiled__`` global into every
    compiled module. The name is looked up in ``globals()`` so linters do not flag it.
    """
    return "__compiled__" in globals()


def assets_dir() -> Path:
    """Return the ``assets/`` root directory.

    - Development (``uv run``): this file is ``<repo>/src/cognitive_data_arcade/engine/
      assets.py``, so assets are at ``<repo>/assets``.
    - Nuitka onefile: ``__file__`` is ``<extract>/cognitive_data_arcade/engine/assets.py``
      and ``--include-data-dir=assets=assets`` places the data at ``<extract>/assets``.
    """
    here = Path(__file__)
    if compiled_by_nuitka():
        # parents: [0]=engine/, [1]=cognitive_data_arcade/, [2]=onefile extract dir
        return here.parents[2] / "assets"
    # parents: [0]=engine/, [1]=cognitive_data_arcade/, [2]=src/, [3]=project root
    return here.parents[3] / "assets"
