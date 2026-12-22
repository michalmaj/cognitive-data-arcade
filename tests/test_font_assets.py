"""The bundled Inter files are static instances with correct names, shipped with OFL."""

from __future__ import annotations

import pytest
from fontTools.ttLib import TTFont

from cognitive_data_arcade.engine.assets import assets_dir


@pytest.mark.parametrize(
    "name,weight,full,sub",
    [
        ("Inter-Regular.ttf", 400, "Inter Regular", "Regular"),
        ("Inter-Medium.ttf", 500, "Inter Medium", "Medium"),
        ("Inter-SemiBold.ttf", 600, "Inter SemiBold", "SemiBold"),
    ],
)
def test_static_inter_files(name: str, weight: int, full: str, sub: str) -> None:
    font = TTFont(assets_dir() / "fonts" / name)
    assert "fvar" not in font
    assert font["OS/2"].usWeightClass == weight
    assert font["name"].getDebugName(4) == full
    assert font["name"].getDebugName(16) == "Inter"
    assert font["name"].getDebugName(17) == sub


def test_ofl_license_ships_with_fonts() -> None:
    text = (assets_dir() / "fonts" / "OFL.txt").read_text(encoding="utf-8")
    assert "SIL OPEN FONT LICENSE Version 1.1" in text
    assert "The Inter Project Authors" in text
