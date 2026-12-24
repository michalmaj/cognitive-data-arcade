"""Polished games draw with the shared colour tokens and type scale only.

A source scan, so a stray RGB literal or a legacy ``get_font`` call cannot slip back
into a game that has already moved onto the shared look.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

_GAMES = Path(__file__).resolve().parents[1] / "src" / "cognitive_data_arcade" / "games"
_POLISHED = ("feature_hunter", "word_weight_factory", "text_tokenizer", "human_vs_model")
_LEGACY = {"BG", "WHITE", "DIM", "ORANGE", "GREEN", "RED", "BLUE", "YELLOW", "CYAN", "PURPLE"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_MIN_PX = 13


def _trees(pkg: str) -> list[tuple[str, ast.Module]]:
    files = sorted((_GAMES / pkg).glob("*.py"))
    assert files, f"no sources for {pkg}"
    return [(p.name, ast.parse(p.read_text(encoding="utf-8"))) for p in files]


def _int_const(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, int)
        and not isinstance(node.value, bool)
    )


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


@pytest.mark.parametrize("pkg", _POLISHED)
def test_game_draws_with_colour_tokens_only(pkg: str) -> None:
    found: list[str] = []
    for name, tree in _trees(pkg):
        for node in ast.walk(tree):
            where = f"{name}:{getattr(node, 'lineno', '?')}"
            if (
                isinstance(node, ast.Tuple)
                and len(node.elts) == 3
                and all(_int_const(e) for e in node.elts)
            ):
                found.append(f"{where} RGB literal")
            elif (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and _HEX.match(node.value)
            ):
                found.append(f"{where} hex colour {node.value}")
            elif isinstance(node, ast.ImportFrom) and (node.module or "").endswith("engine.colors"):
                found += [f"{where} imports {a.name}" for a in node.names if a.name in _LEGACY]
            elif (
                isinstance(node, ast.Attribute)
                and node.attr in _LEGACY
                and isinstance(node.value, ast.Name)
                and node.value.id == "colors"
            ):
                found.append(f"{where} colors.{node.attr}")
    assert found == []


@pytest.mark.parametrize("pkg", _POLISHED)
def test_game_text_uses_the_type_scale(pkg: str) -> None:
    found: list[str] = []
    for name, tree in _trees(pkg):
        for node in ast.walk(tree):
            where = f"{name}:{getattr(node, 'lineno', '?')}"
            if isinstance(node, ast.Call):
                called = _call_name(node)
                if called in ("get_font", "get_font_medium"):
                    found.append(f"{where} {called}()")
                elif (
                    called == "get_font_px"
                    and node.args
                    and _int_const(node.args[0])
                    and node.args[0].value < _MIN_PX  # type: ignore[attr-defined]
                ):
                    found.append(f"{where} get_font_px({node.args[0].value})")  # type: ignore[attr-defined]
        for stmt in tree.body:
            if isinstance(stmt, ast.Assign) and _int_const(stmt.value):
                for target in stmt.targets:
                    if (
                        isinstance(target, ast.Name)
                        and target.id.startswith("_")
                        and "PX" in target.id
                        and stmt.value.value < _MIN_PX  # type: ignore[attr-defined]
                    ):
                        found.append(f"{name}:{stmt.lineno} {target.id} = {stmt.value.value}")  # type: ignore[attr-defined]
    assert found == []
