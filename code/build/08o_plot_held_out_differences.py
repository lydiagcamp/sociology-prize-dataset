"""Step 8o: draw, for each method, on how many of the 30 held-out articles Gemma and the first hand codes agree or differ.

"Missed by both" counts methods that neither gave, but that are in every answer judged acceptable in the final review.

Reads   data/08_methods/held_out_30_codes.csv, data/08_methods/held_out_30_review_revised.csv,
        data/08_methods/llm/v6/gemma/run_majority.csv
Writes  docs/figures/held_out_differences.png and .pdf

Usage: python3 code/build/08o_plot_held_out_differences.py
"""

import importlib
from collections import Counter, defaultdict

import matplotlib.pyplot as plt

plot = importlib.import_module("08n_plot_prompt_stability")
sheet = importlib.import_module("08k_make_review_sheet")

REVIEW = sheet.compare.DATA / "held_out_30_review_revised.csv"
KINDS = {"both": ("Given by both", plot.BLUE, plot.BLUE), "gemma": ("Given only by Gemma", "#a8262b", "#a8262b"),
         "hand": ("Given only in first hand codes", "#9aa0a8", "#9aa0a8"), "missed": ("Missed by both", "white", plot.INK)}


def split(answer):
    return set() if answer in ("only theory", "no majority") else set(answer.split("; "))


def counts():
    accepted = defaultdict(list)
    for r in sheet.compare.read(REVIEW):
        if r["Acceptable"].strip().lower() == "yes":
            accepted[r["Key"]].append(split(r["Methods"]))
    found = defaultdict(Counter)
    for key, given in sheet.answers("v6").items():
        gemma, hand = split(given["gemma"]), split(given["hand"])
        missed = set.intersection(*accepted[key]) - gemma - hand if accepted[key] else set()
        for kind, methods in (("both", gemma & hand), ("gemma", gemma - hand), ("hand", hand - gemma), ("missed", missed)):
            for m in methods:
                found[m][kind] += 1
    return found


def main():
    plot.style()
    found = counts()
    order = sorted(found, key=lambda m: (-(found[m]["gemma"] + found[m]["hand"]), -found[m]["both"], found[m]["missed"], m))
    for m in order:
        print(f"{m:32}", dict(found[m]))
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    for y, m in enumerate(order):
        left = 0
        for kind, (_, fill, edge) in KINDS.items():
            n = found[m][kind]
            if n:
                hollow = kind == "missed"
                ax.barh(y, n - 0.06, left=left + 0.03, height=0.62, color=fill, edgecolor=edge if hollow else "none",
                        linewidth=1 if hollow else 0, zorder=3)
                ax.text(left + n / 2, y, str(n), ha="center", va="center_baseline", fontsize=10, zorder=4,
                        color=plot.INK if kind in ("hand", "missed") else "white")
                left += n
    ax.set_yticks(range(len(order)), [plot.NAMES.get(m, m.replace("_", " ").capitalize()) for m in order])
    ax.set_ylim(len(order) - 0.4, -0.6)
    ax.set_xlim(0, 18)
    ax.set_xticks(range(0, 19, 3))
    ax.grid(axis="x", color=plot.GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Number of articles (of 30)", labelpad=8)
    ax.spines[["left", "right", "top"]].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(length=0, colors=plot.GRAY)
    ax.tick_params(axis="y", labelcolor=plot.INK)
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=f, edgecolor=e, linewidth=1) for _, f, e in KINDS.values()]
    ax.legend(handles, [k[0] for k in KINDS.values()], loc="lower right", frameon=True, facecolor="white", edgecolor="none",
              framealpha=1, handlelength=1, handleheight=1, borderaxespad=0.8)
    plot.save(fig, "held_out_differences")


if __name__ == "__main__":
    main()
