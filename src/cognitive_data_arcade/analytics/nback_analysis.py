from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

import matplotlib.ticker as mticker
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure


def _probit(p: float) -> float:
    c = (2.515517, 0.802853, 0.010328)
    d = (1.432788, 0.189269, 0.001308)
    t = math.sqrt(-2.0 * math.log(p if p <= 0.5 else 1.0 - p))
    num = c[0] + c[1] * t + c[2] * t * t
    den = 1.0 + d[0] * t + d[1] * t * t + d[2] * t * t * t
    z = t - num / den
    return -z if p <= 0.5 else z


def load_session(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    for col in (
        "pos_match",
        "let_match",
        "key_a_pressed",
        "key_l_pressed",
        "pos_correct",
        "let_correct",
    ):
        df[col] = df[col].astype(str).str.lower().isin(["true", "1"])
    for col in ("rt_a_ms", "rt_l_ms"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df["n_level"] = pd.to_numeric(df["n_level"], errors="coerce").fillna(1).astype(int)
    return df


def session_stats(df: pd.DataFrame) -> dict[str, float]:
    n = len(df)
    nan = float("nan")
    pos_acc = float(df["pos_correct"].sum() / n) if n > 0 else nan
    let_acc = float(df["let_correct"].sum() / n) if n > 0 else nan

    pos_t = df[df["pos_match"]]
    pos_nt = df[~df["pos_match"]]
    let_t = df[df["let_match"]]
    let_nt = df[~df["let_match"]]

    def _dprime(targets: pd.DataFrame, others: pd.DataFrame, key: str) -> float:
        """d' of one stream; NaN unless the session has both targets and non-targets."""
        if targets.empty or others.empty:
            return nan
        hit_rate = max(0.01, min(0.99, float(targets[key].sum() / len(targets))))
        fa_rate = max(0.01, min(0.99, float(others[key].sum() / len(others))))
        return _probit(hit_rate) - _probit(fa_rate)

    return {
        "pos_accuracy": pos_acc,
        "let_accuracy": let_acc,
        "pos_dprime": _dprime(pos_t, pos_nt, "key_a_pressed"),
        "let_dprime": _dprime(let_t, let_nt, "key_l_pressed"),
        "mean_n_level": float(df["n_level"].mean()) if n > 0 else 1.0,
        "final_n_level": float(df["n_level"].iloc[-1]) if n > 0 else 1.0,
        "total_trials": float(n),
    }


def build_chart(
    df: pd.DataFrame,
    figsize: tuple[float, float] = (7.0, 4.5),
    *,
    labels: Sequence[str] = ("Pos Acc", "Let Acc", "Pos d'", "Let d'"),
    title: str = "N-Back Performance",
    colors: Sequence[str] = ("#27ae60", "#2980b9", "#e67e22", "#9b59b6"),
    progression_labels: tuple[str, str, str] = ("Block", "N Level", "N Progression"),
    line_color: str = "#f39c12",
    stacked: bool = False,
) -> Figure:
    """Accuracy and d' bars per stream, plus the N level per block when N changed.

    *labels*, *title*, *colors*, *progression_labels* (x label, y label, title of the
    N-per-block panel) and *line_color* let a caller translate and recolour the chart;
    the defaults are the original English labels and colours. A d' that is NaN (no
    targets) gets no bar and no value label. *stacked* puts the N-per-block panel
    under the bars instead of beside them, for a chart area that is about square.
    """
    stats = session_stats(df)
    n_by_block = df.groupby("block_id")["n_level"].first()
    n_varies = n_by_block.nunique() > 1

    fig = Figure(figsize=figsize)
    FigureCanvasAgg(fig)

    first, second = (211, 212) if stacked else (121, 122)
    ax1 = fig.add_subplot(first if n_varies else 111)
    fig.patch.set_facecolor("#0d0d1e")
    ax1.set_facecolor("#0d0d1e")

    values = [
        stats["pos_accuracy"],
        stats["let_accuracy"],
        stats["pos_dprime"],
        stats["let_dprime"],
    ]
    bars = ax1.bar(list(labels), values, color=list(colors), width=0.5)
    ax1.set_title(title, color="#f0f0f0")
    ax1.tick_params(colors="#a0a0c0")
    for spine in ax1.spines.values():
        spine.set_edgecolor("#2a2a50")
    for bar, val in zip(bars, values):
        if math.isnan(val):
            continue
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            val + 0.02,
            f"{val:.2f}",
            ha="center",
            color="#f0f0f0",
            fontsize=8,
        )

    if n_varies:
        ax2 = fig.add_subplot(second)
        ax2.set_facecolor("#0d0d1e")
        ax2.plot(
            n_by_block.index.tolist(), n_by_block.values.tolist(), color=line_color, marker="o"
        )
        x_label, y_label, panel_title = progression_labels
        ax2.set_xlabel(x_label, color="#a0a0c0")
        ax2.set_ylabel(y_label, color="#a0a0c0")
        ax2.set_title(panel_title, color="#f0f0f0")
        ax2.tick_params(colors="#a0a0c0")
        ax2.xaxis.set_major_locator(mticker.MaxNLocator(integer=True))
        ax2.yaxis.set_major_locator(mticker.MaxNLocator(integer=True))
        for spine in ax2.spines.values():
            spine.set_edgecolor("#2a2a50")

    fig.tight_layout()
    return fig
