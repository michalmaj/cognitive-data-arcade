"""Key names in UI text are written the way the keys are labelled.

Since the visual refresh, hints say "Enter", "Esc", "Spacja" / "Space", "Tab",
"Backspace" and use arrow glyphs (← → ↑↓) instead of ALL-CAPS stand-ins such as
"ENTER", "ESC", "SPACJA", "UP/DN" or "LEWO / PRAWO".
"""

from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src" / "cognitive_data_arcade"

_LEGACY = re.compile(
    r"(?<![A-Za-z])("
    r"ENTER|ESC|SPACE|SPACJ[AĘI]|BACKSPACE|TAB|UP/DN|UP/DOWN|UP / DOWN|"
    r"LEFT / RIGHT|LEFT/RIGHT|LEWO / PRAWO|LEWO|PRAWO|LEFT|RIGHT"
    r")(?![A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż])"
)

# Strings where the capitals are not a key name.
_ALLOWED = {"SEMANTIC SPACE EXPLORER"}


def _docstring_lines(tree: ast.Module) -> set[int]:
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                lines.add(body[0].lineno)
    return lines


def _legacy_key_labels() -> list[str]:
    fstring_middle = getattr(tokenize, "FSTRING_MIDDLE", None)
    found: list[str] = []
    for path in sorted(_SRC.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        docs = _docstring_lines(ast.parse(text))
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type not in (tokenize.STRING, fstring_middle) or tok.start[0] in docs:
                continue
            body = tok.string
            if any(allowed in body for allowed in _ALLOWED):
                continue
            match = _LEGACY.search(body)
            if match:
                rel = path.relative_to(_SRC)
                found.append(f"{rel}:{tok.start[0]}: {match.group(0)!r} in {body[:70]}")
    return found


def test_no_all_caps_key_names_in_ui_strings() -> None:
    found = _legacy_key_labels()
    assert not found, "ALL-CAPS key names left:\n" + "\n".join(found)
