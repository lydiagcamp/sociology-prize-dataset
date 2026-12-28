"""Step 8n: draw the prompt stability scores (PSS) of the final prompt, for all articles (step 8m, --with-held-out).

Reads   data/08_methods/llm/v6_intra_all_articles_pss.csv
Writes  docs/figures/prompt_stability.png and .pdf

Usage: python3 code/build/08n_plot_prompt_stability.py
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[2]
SCORES, OUT = ROOT / "data/08_methods/llm", ROOT / "docs/figures"
INK, GRAY, GRID, BLUE = "#191919", "#666666", "#e7e7e7", "#1f3d73"  # the blue of coding_pipeline.tex
BOLD = FontProperties(family="cmb10")
OVERALL = {"type": "Type of paper", "all methods": "Exact set of methods", "mean of methods": "Average across methods"}
NAMES = {"document_or_content_analysis": "Document or content analysis",
         "cluster_or_dimension_analysis": "Cluster or dimension analysis", "difference_in_differences": "Difference-in-differences"}


def style():
    """Computer Modern, the font of LaTeX. It comes with matplotlib, so LaTeX is not needed."""
    plt.rcParams.update({"font.family": "cmr10", "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True,
                         "axes.unicode_minus": False, "font.size": 11, "text.color": INK, "pdf.fonttype": 42})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=300, facecolor="white", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.pdf", facecolor="white", bbox_inches="tight", metadata={"CreationDate": None})


def main():
    style()
    with open(SCORES / "v6_intra_all_articles_pss.csv", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    groups = [("Overall", [r for r in rows if r["Outcome"] in OVERALL]),
              ("By method", [r for r in rows if r["Outcome"] not in OVERALL])]
    fig, ax = plt.subplots(figsize=(6.4, 6.6))
    right = ax.get_yaxis_transform()
    y, ticks, names = 0, [], []
    for title, group in groups:
        ax.text(-0.02, y, title, transform=right, ha="right", va="center", fontproperties=BOLD, fontsize=11)
        for r in group:
            y += 1
            score, low, high = (float(r[c]) for c in ("PSS", "Low_95", "High_95"))
            ax.hlines(y, low, high, color=BLUE, lw=2, zorder=3)
            ax.scatter(score, y, s=36, color=BLUE, linewidth=0, zorder=4)
            ax.text(1.04, y, f"{score:.2f}  [{low:.2f}, {high:.2f}]", transform=right, va="center", fontsize=10)
            ticks.append(y)
            names.append(OVERALL.get(r["Outcome"]) or NAMES.get(r["Outcome"], r["Outcome"].replace("_", " ").capitalize()))
        y += 1.6
    bottom = ticks[-1] + 0.7
    ax.text(1.04, 0, r"$\alpha$  [95% CI]", transform=right, va="center", fontsize=10.5)
    ax.vlines(0.8, 0.4, bottom, color=GRAY, lw=1.2, linestyles=(0, (5, 4)), zorder=2)
    ax.set_yticks(ticks, names)
    ax.set_ylim(bottom, -0.6)
    ax.set_xlim(0.45, 1.01)
    ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax.vlines([0.5, 0.6, 0.7, 0.9, 1.0], 0.4, bottom, color=GRID, lw=0.8, zorder=1)
    ax.set_xlabel(r"Prompt stability score (Krippendorff's $\alpha$)", labelpad=8)
    ax.spines[["left", "right", "top"]].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(length=0, colors=GRAY)
    ax.tick_params(axis="y", labelcolor=INK)
    save(fig, "prompt_stability")


if __name__ == "__main__":
    main()
