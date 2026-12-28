"""Step 8n: draw the prompt stability scores (PSS) calculated in step 8m.

A   the overall scores: same prompt (v6, three runs) and reworded prompt (v5 and its two rewordings)
B   each method, same prompt only. The reworded scores by method are left out, because most rest on under 12 articles

Reads   data/08_methods/llm/v6_intra_pss.csv, data/08_methods/llm/v5_inter_pss.csv
Writes  docs/figures/prompt_stability.png and .pdf

Usage: python3 code/build/08n_plot_prompt_stability.py
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
SCORES, OUT = ROOT / "data/08_methods/llm", ROOT / "docs/figures"
INK, GRAY, GRID, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#257de0", "#f47230"
OVERALL = {"type": "Type of paper", "all methods": "Exact set of methods", "mean of methods": "Average across methods"}
NAMES = {"document_or_content_analysis": "Document or content analysis", "descriptive_quantitative": "Descriptive quantitative",
         "cluster_or_dimension_analysis": "Cluster or dimension analysis", "difference_in_differences": "Difference-in-differences"}


def read(name):
    with open(SCORES / f"{name}_pss.csv", newline="", encoding="utf-8-sig") as f:
        return {r["Outcome"]: r for r in csv.DictReader(f)}


def dots(ax, rows, y, color, marker, label=None):
    x = [float(r["PSS"]) for r in rows]
    ax.hlines(y, [float(r["Low_95"]) for r in rows], [float(r["High_95"]) for r in rows], color=color, lw=2, zorder=3)
    ax.scatter(x, y, s=36, color=color, marker=marker, linewidth=0, zorder=4, label=label)


def main():
    same, reworded = read("v6_intra"), read("v5_inter")
    methods = [m for m in same if m not in OVERALL]
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 10,
                         "text.color": INK, "pdf.fonttype": 42})
    fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 7.6), sharex=True, height_ratios=[3.6, 15], layout="constrained")

    y = range(len(OVERALL))
    dots(a, [same[c] for c in OVERALL], [i - 0.17 for i in y], BLUE, "o",
         f"Same prompt, 3 runs (v6; {int(same['type']['Articles']):,} articles)")
    dots(a, [reworded[c] for c in OVERALL], [i + 0.17 for i in y], ORANGE, "D",
         f"Reworded prompt, 3 versions (v5; {reworded['type']['Articles']} articles)")
    a.set_yticks(list(y), list(OVERALL.values()))
    a.set_title("A. Overall", loc="left", fontweight="bold", fontsize=11)
    dots(b, [same[m] for m in methods], list(range(len(methods))), BLUE, "o")
    b.set_yticks(range(len(methods)), [f"{NAMES.get(m, m.replace('_', ' ').capitalize())} ({same[m]['Articles_With_Method']})"
                                       for m in methods])
    b.set_title("B. By method, same prompt (number of articles in brackets)", loc="left", fontweight="bold", fontsize=11)
    b.set_xlabel("Prompt stability score (Krippendorff's alpha), with 95% interval", color=GRAY)
    for ax, n in ((a, len(OVERALL)), (b, len(methods))):
        ax.set_ylim(n - 0.45, -0.55)
        ax.set_xlim(0.45, 1.02)
        ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.axvline(0.8, color=GRAY, lw=1.5, dashes=(6, 4), zorder=2)
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors=GRAY)
        ax.tick_params(axis="y", labelcolor=INK)
    b.text(0.793, len(methods) - 2.0, "0.8 reference point", ha="right", va="center", color=GRAY, fontsize=9)
    fig.legend(*a.get_legend_handles_labels(), loc="outside upper left", ncols=2, frameon=False, fontsize=9, labelcolor=INK)
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "prompt_stability.png", dpi=300, facecolor="white")
    fig.savefig(OUT / "prompt_stability.pdf", facecolor="white", metadata={"CreationDate": None})


if __name__ == "__main__":
    main()
