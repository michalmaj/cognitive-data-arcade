"""Analytics chart builders take their labels and colours as keyword parameters.

The English defaults are unchanged (lessons and Anomaly Alert rely on them); the game
screens pass Polish labels from i18n and the app's token colours.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from matplotlib.colors import to_rgba
from matplotlib.figure import Figure

from cognitive_data_arcade.analytics import (
    flanker_analysis,
    gono_analysis,
    nback_analysis,
    rt_analysis,
    stroop_analysis,
    visual_search_analysis,
)

_FLANKER = """participant_id,session_id,trial_id,task_name,condition,target_direction,correct,reaction_time_ms,timestamp
p,s,0,flanker,congruent,left,True,400,t
p,s,1,flanker,incongruent,left,True,480,t
"""
_GONO = """participant_id,session_id,trial_id,task_name,trial_type,response,correct,reaction_time_ms,timestamp
p,s,0,gono,go,hit,True,300,t
p,s,1,gono,go,miss,False,0,t
p,s,2,gono,nogo,false_alarm,False,250,t
p,s,3,gono,nogo,correct_rejection,True,0,t
"""
_NBACK_HEAD = (
    "task_name,participant_id,session_id,trial_id,block_id,n_level,position,letter,pos_match,"
    "let_match,key_a_pressed,key_l_pressed,pos_correct,let_correct,rt_a_ms,rt_l_ms"
)
_NBACK = "\n".join(
    [_NBACK_HEAD]
    + [
        f"nback,p,s,{i},{1 + i // 4},{1 + i // 4},0,B,{i % 2 == 0},{i % 3 == 0},"
        f"{i % 2 == 0},{i % 3 == 0},True,True,300,300"
        for i in range(8)
    ]
)
_STROOP = """participant_id,session_id,trial_id,task_name,condition,stimulus,ink_color,word_color,expected_response,actual_response,correct,reaction_time_ms,timestamp
p,s,0,stroop,congruent,RED,red,red,r,r,True,500,t
p,s,1,stroop,neutral,XXX,red,none,r,r,True,540,t
p,s,2,stroop,incongruent,RED,blue,red,b,b,True,600,t
"""
_VS = """participant_id,session_id,trial_id,mode,condition,set_size,target_present,response,correct,rt_ms,timestamp
p,s,1,letters,feature,8,True,present,True,320.0,t
p,s,2,letters,conjunction,8,True,present,True,520.0,t
"""
_RT = """participant_id,session_id,trial_id,task_name,condition,stimulus,expected_response,actual_response,correct,reaction_time_ms,timestamp
p,s,0,reaction_time,simple,target,space,space,True,300,t
p,s,1,reaction_time,simple,target,space,space,True,340,t
"""


@dataclass(frozen=True)
class Case:
    name: str
    module: Any
    builder: str
    csv: str
    default_ticks: tuple[str, ...]
    kwargs: dict[str, Any] = field(default_factory=dict)
    ticks_on_y: bool = False

    def build(self, tmp_path: Path, **kw: Any) -> Figure:
        path = tmp_path / f"{self.name}.csv"
        path.write_text(self.csv, encoding="utf-8")
        df: pd.DataFrame = self.module.load_session(path)
        fn: Callable[..., Figure] = getattr(self.module, self.builder)
        return fn(df, **kw)


_CASES = [
    Case(
        "flanker",
        flanker_analysis,
        "build_comparison_chart",
        _FLANKER,
        ("Congruent", "Incongruent"),
        {"labels": ("zgodne", "niezgodne"), "title": "T", "ylabel": "Y"},
    ),
    Case(
        "gono",
        gono_analysis,
        "build_stats_chart",
        _GONO,
        ("Hit", "Miss", "False Alarm", "Correct Rejection"),
        {"labels": ("a", "b", "c", "d"), "title": "T", "ylabel": "Y"},
    ),
    Case(
        "nback",
        nback_analysis,
        "build_chart",
        _NBACK,
        ("Pos Acc", "Let Acc", "Pos d'", "Let d'"),
        {"labels": ("a", "b", "c", "d"), "title": "T"},
    ),
    Case(
        "stroop",
        stroop_analysis,
        "build_stroop_chart",
        _STROOP,
        ("Incongruent", "Neutral", "Congruent"),
        {"labels": ("x", "y", "z"), "xlabel": "X"},
        ticks_on_y=True,
    ),
    Case(
        "vs",
        visual_search_analysis,
        "build_comparison_chart",
        _VS,
        ("Feature", "Conjunction"),
        {"labels": ("cecha", "koniunkcja"), "title": "T", "ylabel": "Y"},
    ),
]


def _ticks(fig: Figure, on_y: bool) -> tuple[str, ...]:
    ax = fig.axes[0]
    labels = ax.get_yticklabels() if on_y else ax.get_xticklabels()
    return tuple(t.get_text() for t in labels)


@pytest.mark.parametrize("case", _CASES, ids=lambda c: c.name)
def test_builder_defaults_are_unchanged(case: Case, tmp_path: Path) -> None:
    fig = case.build(tmp_path)
    fig.canvas.draw()
    assert _ticks(fig, case.ticks_on_y) == case.default_ticks


@pytest.mark.parametrize("case", _CASES, ids=lambda c: c.name)
def test_builder_uses_given_labels_and_colors(case: Case, tmp_path: Path) -> None:
    n = len(case.default_ticks)
    palette = tuple(f"#0000{i + 1:02x}" for i in range(n))
    fig = case.build(tmp_path, colors=palette, **case.kwargs)
    fig.canvas.draw()
    ax = fig.axes[0]
    assert _ticks(fig, case.ticks_on_y) == tuple(case.kwargs["labels"])
    assert [tuple(p.get_facecolor()) for p in ax.patches[:n]] == [to_rgba(c) for c in palette]
    if "title" in case.kwargs:
        assert ax.get_title() == case.kwargs["title"]
    if "ylabel" in case.kwargs:
        assert ax.get_ylabel() == case.kwargs["ylabel"]
    if "xlabel" in case.kwargs:
        assert ax.get_xlabel() == case.kwargs["xlabel"]


def test_nback_progression_labels_are_used(tmp_path: Path) -> None:
    case = _CASES[2]
    fig = case.build(tmp_path, progression_labels=("Blok", "Poziom N", "Zmiana N"))
    ax2 = fig.axes[1]
    assert (ax2.get_xlabel(), ax2.get_ylabel(), ax2.get_title()) == (
        "Blok",
        "Poziom N",
        "Zmiana N",
    )


def test_nback_progression_line_colour(tmp_path: Path) -> None:
    fig = _CASES[2].build(tmp_path, line_color="#000002")
    line = fig.axes[1].get_lines()[0]
    assert to_rgba(line.get_color())[:3] == to_rgba("#000002")[:3]


def test_rt_histogram_labels_and_colour(tmp_path: Path) -> None:
    path = tmp_path / "rt.csv"
    path.write_text(_RT, encoding="utf-8")
    df = rt_analysis.load_session(path)
    default = rt_analysis.build_histogram(df)
    assert default.axes[0].get_xlabel() == "Reaction time (ms)"
    fig = rt_analysis.build_histogram(df, xlabel="Czas (ms)", ylabel="Liczba", color="#000001")
    ax = fig.axes[0]
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("Czas (ms)", "Liczba")
    assert tuple(ax.patches[0].get_facecolor())[:3] == to_rgba("#000001")[:3]
