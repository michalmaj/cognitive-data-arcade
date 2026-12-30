"""Polished games and screens draw with the shared colour tokens and type scale only.

A source scan, so a stray RGB literal or a legacy ``get_font`` call cannot slip back
into a game or a shared screen that has already moved onto the shared look.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[1] / "src" / "cognitive_data_arcade"
_POLISHED = (
    "feature_hunter",
    "word_weight_factory",
    "text_tokenizer",
    "human_vs_model",
    "big_data_map",
    "reaction_time",
    "event_log_detective",
    "data_cleaning",
    "eda",
    "stroop",
    "flanker",
    "gono",
    "nback",
    "visual_search",
    "cognitive_dashboard",
    "distribution_playground",
    "correlation_trap",
    "hypothesis_arena",
    "prediction_slider",
    "classifier_battle",
    "overfitting_monster",
    "anomaly_alert",
    "emotion_classifier",
    "semantic_space",
    "topic_detective",
    "social_network",
    "misinformation",
    "recommendation_bubble",
    "bias_blind_spot",
    "you_were_the_dataset",
    "architects_trial",
)
# Shared screens under ui/ that have moved onto the shared look, by file name.
_POLISHED_UI: tuple[str, ...] = (
    "analysis_layout.py",
    "analysis_scene.py",
    "event_log_level_scene.py",
    "flanker_analysis_scene.py",
    "flanker_level_scene.py",
    "gono_analysis_scene.py",
    "gono_level_scene.py",
    "lab_panel.py",
    "level_picker.py",
    "session_summary.py",
    "act_intro_scene.py",
    "module_runner_scene.py",
    "nback_analysis_scene.py",
    "nback_level_scene.py",
    "phase_bar.py",
    "module_complete_scene.py",
    "quiz_scene.py",
    "reflection_scene.py",
    "round_bar.py",
    "session_list.py",
    "session_picker.py",
    "stroop_analysis_scene.py",
    "stroop_level_scene.py",
    "stroop_session_picker.py",
    "visual_search_analysis_scene.py",
    "visual_search_level_scene.py",
)
# Shared engine modules that draw on the shared look, by file name.
_POLISHED_ENGINE: tuple[str, ...] = ("context_popup.py",)
_TARGETS = (
    tuple(f"games/{pkg}" for pkg in _POLISHED)
    + tuple(f"ui/{f}" for f in _POLISHED_UI)
    + tuple(f"engine/{f}" for f in _POLISHED_ENGINE)
)
_LEGACY = {"BG", "WHITE", "DIM", "ORANGE", "GREEN", "RED", "BLUE", "YELLOW", "CYAN", "PURPLE"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_MIN_PX = 13


def _trees(target: str) -> list[tuple[str, ast.Module]]:
    path = _SRC / target
    files = sorted(path.glob("*.py")) if path.is_dir() else [path]
    assert files and all(f.exists() for f in files), f"no sources for {target}"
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


def _stimulus_tuples(tree: ast.Module) -> set[int]:
    """ids of RGB tuples that are the whole value of a module-level ``_STIM_*`` constant."""
    exempt: set[int] = set()
    for stmt in tree.body:
        if (
            isinstance(stmt, ast.Assign)
            and isinstance(stmt.value, ast.Tuple)
            and all(isinstance(t, ast.Name) and t.id.startswith("_STIM_") for t in stmt.targets)
        ):
            exempt.add(id(stmt.value))
    return exempt


def _colour_findings(tree: ast.Module, name: str) -> list[str]:
    """RGB literals, hex colours and legacy colour names in *tree*.

    Experiment stimulus colours are exempt when they are module constants named
    ``_STIM_*``: the stimulus must keep its exact look.
    """
    exempt = _stimulus_tuples(tree)
    found: list[str] = []
    for node in ast.walk(tree):
        where = f"{name}:{getattr(node, 'lineno', '?')}"
        if (
            isinstance(node, ast.Tuple)
            and len(node.elts) == 3
            and all(_int_const(e) for e in node.elts)
        ):
            if id(node) not in exempt:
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
    return found


@pytest.mark.parametrize("target", _TARGETS)
def test_game_draws_with_colour_tokens_only(target: str) -> None:
    found: list[str] = []
    for name, tree in _trees(target):
        found += _colour_findings(tree, name)
    assert found == []


@pytest.mark.parametrize("target", _TARGETS)
def test_game_text_uses_the_type_scale(target: str) -> None:
    found: list[str] = []
    for name, tree in _trees(target):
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


def test_stimulus_constants_are_exempt_from_the_colour_rule() -> None:
    tree = ast.parse("_STIM_ON = (243, 156, 18)\n_X = (1, 2, 3)\n")
    found = _colour_findings(tree, "s")
    assert len(found) == 1 and "s:2" in found[0]
