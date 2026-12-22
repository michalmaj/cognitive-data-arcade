"""Build the bundled static Inter fonts from the Inter variable font.

pygame cannot select a weight inside a variable font, so the app ships three static
instances. They match the approved design renders:

* ``Inter-Regular.ttf``  — wght 400, opsz 14
* ``Inter-Medium.ttf``   — wght 500, opsz 14
* ``Inter-SemiBold.ttf`` — wght 600, opsz 28

Source files (SIL Open Font License 1.1) come from the google/fonts repository:

* ``ofl/inter/Inter[opsz,wght].ttf`` — the variable font passed as VF_PATH
* ``ofl/inter/OFL.txt`` — copy it verbatim to ``assets/fonts/OFL.txt``

Usage::

    uv run --frozen python -m tools.make_inter_static VF_PATH assets/fonts
"""

from __future__ import annotations

import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

# (style, file name, axis location)
_INSTANCES = [
    ("Regular", "Inter-Regular.ttf", {"wght": 400, "opsz": 14}),
    ("Medium", "Inter-Medium.ttf", {"wght": 500, "opsz": 14}),
    ("SemiBold", "Inter-SemiBold.ttf", {"wght": 600, "opsz": 28}),
]
_WIN = (3, 1, 0x409)  # Windows platform, Unicode BMP, English (US)


def _set_names(font: TTFont, style: str) -> None:
    name = font["name"]
    name.names = [r for r in name.names if r.platformID != 1]  # drop Mac records
    legacy_family = "Inter" if style == "Regular" else f"Inter {style}"
    records = {
        1: legacy_family,
        2: "Regular",
        4: f"Inter {style}",
        6: f"Inter-{style}",
        16: "Inter",
        17: style,
    }
    for name_id, value in records.items():
        name.setName(value, name_id, *_WIN)


def build(vf_path: Path, out_dir: Path) -> list[Path]:
    """Instantiate the three static weights from *vf_path* into *out_dir*."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for style, file_name, location in _INSTANCES:
        static = instantiateVariableFont(TTFont(vf_path), location)
        _set_names(static, style)
        target = out_dir / file_name
        static.save(target)
        written.append(target)
    return written


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    for path in build(Path(argv[0]), Path(argv[1])):
        print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
