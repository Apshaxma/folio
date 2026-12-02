# /// script
# requires-python = ">=3.12"
# dependencies = ["matplotlib==3.11.2"]
# ///
"""Regenerate the README figure with uv run --script evaluation/chart.py."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

d = json.loads(Path("evaluation/results/final-semantic.json").read_text())
m = [v["mean"] for v in d["modes"].values()]
fig, axes = plt.subplots(1, 2, figsize=(8.4, 2.35), layout="constrained")
for ax, key, title in zip(
    axes,
    ["ndcg", "retrieval_ms"],
    ["Ranking quality · nDCG@3", "Mean retrieval time · ms"],
    strict=True,
):
    v = [r[key] for r in m]
    bars = ax.barh(
        ["Dense", "Hybrid", "Reranked"], v, color=["#1c4564", "#43818e", "#b45434"], height=0.57
    )
    ax.bar_label(bars, fmt="%.3f" if key == "ndcg" else "%.1f", padding=4)
    ax.set_xlim(0, 1.16 if key == "ndcg" else max(v) * 1.22)
    ax.invert_yaxis()
    ax.set_title(title, loc="left", fontsize=11)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0)
    if key == "ndcg":
        ax.xaxis.set_major_formatter(PercentFormatter(1))
fig.savefig("docs/assets/benchmark.png", dpi=170, bbox_inches="tight")
