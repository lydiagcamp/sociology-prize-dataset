"""Step 8p: draw the accuracy of the three models on the 30 held-out articles, next to the first hand codes.

Top      exact match: the model gave exactly the same set of methods as the first hand codes
Bottom   acceptable: the whole answer was judged acceptable in the final review, after the second look
         (step 8l also counts the first review)
The lines are 95% Wilson intervals.

Reads   data/08_methods/held_out_30_codes.csv and held_out_30_review_revised.csv,
        data/08_methods/llm/v6/<model>/run_majority.csv
Writes  docs/figures/accuracy.png and .pdf

Usage: python3 code/build/08p_plot_accuracy.py
"""

import importlib

import matplotlib.pyplot as plt

plot = importlib.import_module("08n_plot_prompt_stability")
sheet = importlib.import_module("08k_make_review_sheet")
score = importlib.import_module("08l_score_review")

NAMES = {"gemma": "Gemma 4 31B", "luna": "GPT-5.6 Luna", "terra": "GPT-5.6 Terra", "hand": "First hand codes"}
HAND = "#7d848d"
NOTE = ("Note: Dots show the percent of articles. Lines show 95% confidence intervals (Wilson), which reflect the\n"
        "uncertainty from checking a random sample of 30 articles rather than all 1,208.")


def main():
    plot.style()
    given = sheet.answers("v6")
    exact = {m: sum(x[m] == x["hand"] for x in given.values()) for m in sheet.MODELS}
    final, n = score.tally("v6", sheet.compare.DATA / "held_out_30_review_revised.csv")
    print("exact", exact, "final review", final)
    fig, ax = plt.subplots(figsize=(6.4, 3.7))
    right = ax.get_yaxis_transform()
    y, ticks, names = 0, [], []
    for title, result in (("Exact match with hand codes", exact), ("Judged acceptable in review", final)):
        ax.text(-0.02, y, title, transform=right, ha="right", va="center", fontproperties=plot.BOLD, fontsize=11)
        for who in [w for w in NAMES if w in result]:
            y += 1
            k, color = result[who], HAND if who == "hand" else plot.BLUE
            low, high = score.interval(k, n)
            ax.hlines(y, 100 * low, 100 * high, color=color, lw=2, zorder=3)
            ax.scatter(100 * k / n, y, s=42, color=color, linewidth=0, zorder=5)
            ax.text(1.09, y, f"{k}/{n}", transform=right, ha="center", va="center", fontsize=10)
            ticks.append(y)
            names.append(NAMES[who])
        y += 1.6
    bottom = ticks[-1] + 0.7
    ax.text(1.09, 0, "Articles", transform=right, ha="center", va="center", fontproperties=plot.BOLD, fontsize=11)
    ax.set_yticks(ticks, names)
    ax.set_ylim(bottom, -0.6)
    ax.set_xlim(0, 101)
    ax.set_xticks(range(0, 101, 20))
    ax.vlines(range(0, 101, 20), 0.4, bottom, color=plot.GRID, lw=0.8, zorder=1)
    ax.set_xlabel("Percent of the 30 held-out articles", labelpad=8)
    ax.spines[["left", "right", "top"]].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(length=0, colors=plot.GRAY)
    ax.tick_params(axis="y", labelcolor=plot.INK)
    fig.canvas.draw()
    box = ax.get_tightbbox().transformed(fig.transFigure.inverted())
    fig.text(box.x0, box.y0 - 0.05, NOTE, ha="left", va="top", fontsize=9.5, linespacing=1.35)
    plot.save(fig, "accuracy")


if __name__ == "__main__":
    main()
