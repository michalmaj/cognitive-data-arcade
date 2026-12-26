from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure


def load_session(csv_path: Path) -> pd.DataFrame:
    """Load and normalise a Visual Search CSV."""
    df = pd.read_csv(csv_path)
    df["correct"] = df["correct"].astype(str).str.lower().isin(["true", "1"])
    df["rt_ms"] = pd.to_numeric(df["rt_ms"], errors="coerce")
    return df


def session_stats(df: pd.DataFrame) -> dict[str, float]:
    """Per-condition RT stats and accuracy.

    Timeouts (rt_ms is NaN or <= 0) are excluded from RT means but counted
    as incorrect for accuracy. A condition with no trials has a NaN accuracy, and an
    empty session a NaN overall accuracy.
    """
    n_trials = len(df)

    def _mean_rt(cond: str) -> float:
        subset = df.loc[
            (df["condition"] == cond) & df["correct"] & (df["rt_ms"] > 0),
            "rt_ms",
        ]
        return float(subset.mean()) if not subset.empty else float("nan")

    def _accuracy(cond: str) -> float:
        subset = df.loc[df["condition"] == cond]
        n = len(subset)
        return float(subset["correct"].sum()) / n if n > 0 else float("nan")

    feat_rt = _mean_rt("feature")
    conj_rt = _mean_rt("conjunction")

    return {
        "feature_mean_rt": feat_rt,
        "conjunction_mean_rt": conj_rt,
        "search_cost_ms": conj_rt - feat_rt,
        "feature_accuracy": _accuracy("feature"),
        "conjunction_accuracy": _accuracy("conjunction"),
        "overall_accuracy": (
            float(df["correct"].sum()) / n_trials if n_trials > 0 else float("nan")
        ),
    }


def build_comparison_chart(
    df: pd.DataFrame,
    figsize: tuple[float, float] = (7.0, 4.5),
    *,
    labels: Sequence[str] = ("Feature", "Conjunction"),
    title: str = "Visual Search Effect",
    ylabel: str = "Mean RT (ms)",
    colors: Sequence[str] = ("#27ae60", "#e74c3c"),
) -> Figure:
    """Two-bar chart: feature vs conjunction mean RT for correct trials.

    *labels*, *title*, *ylabel* and *colors* let a caller translate and recolour the
    chart; the defaults are the original English labels and colours.
    """
    stats = session_stats(df)
    values = [stats["feature_mean_rt"], stats["conjunction_mean_rt"]]

    fig = Figure(figsize=figsize)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)

    fig.patch.set_facecolor("#0d0d1e")
    ax.set_facecolor("#0d0d1e")

    bars = ax.bar(list(labels), values, color=list(colors), width=0.5)
    ax.set_xlim(-0.5, len(values) - 0.5)  # a condition with no data keeps its empty slot
    ax.set_ylabel(ylabel, color="#a0a0c0")
    ax.set_title(title, color="#f0f0f0")
    ax.tick_params(colors="#a0a0c0")
    for spine in ax.spines.values():
        spine.set_edgecolor("#2a2a50")
    for bar, val in zip(bars, values):
        if not math.isnan(val) and val > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + 5,
                f"{val:.0f} ms",
                ha="center",
                color="#f0f0f0",
                fontsize=9,
            )

    fig.tight_layout()
    return fig
