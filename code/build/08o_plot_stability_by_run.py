"""Step 8o: how the prompt stability score (PSS) of the final prompt changes as runs are added, for all articles.

After Figure 3 of Barrie, Palaiologou and Tornberg (arXiv:2407.02039v3): at run count n, the score is Krippendorff's
alpha across runs 1 to n (see 08m), so it starts at two runs. The held-out articles are included; only overall scores
are shown and saved.

Reads   data/08_methods/llm/v6/gemma/run_<n>.csv, and the saved answers of the held-out articles, run_<n>/*.json
Writes  data/08_methods/llm/v6_by_run_pss.csv, docs/figures/stability_by_run.png and .pdf

Usage: python3 code/build/08o_plot_stability_by_run.py --runs 1 2 3
"""

import argparse
import importlib

import matplotlib.pyplot as plt
import numpy as np

plot = importlib.import_module("08n_plot_prompt_stability")
pss = importlib.import_module("08m_prompt_stability")
OUTCOMES = {"type": ("Type of paper", plot.BLUE, "o"), "all methods": ("Exact set of methods", plot.ORANGE, "D")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    a = ap.parse_args()
    held_out = [r["Key"] for r in pss.compare.read(pss.compare.DATA / "held_out_codes.csv") if r["Role"] == "code"]
    runs = []
    for n in a.runs:
        name = f"v6/gemma/run_{n}"
        run = {r["Key"]: r for r in pss.compare.read(pss.compare.OUT / f"{name}.csv")}
        runs.append(run | {k: pss.saved_answer(name, k) for k in held_out})
    keys = sorted(runs[0])
    if any(set(r) != set(keys) for r in runs):
        raise SystemExit("The runs do not cover the same articles.")
    weights = np.random.default_rng(pss.SEED).multinomial(len(keys), np.full(len(keys), 1 / len(keys)), pss.DRAWS).astype(float)
    label = {"type": lambda r: r["Type"], "all methods": lambda r: "; ".join(sorted(set(pss.compare.methods(r))))}

    rows = []
    for outcome in OUTCOMES:
        for n in range(2, len(runs) + 1):
            table = pss.count([[label[outcome](r[k]) for r in runs[:n]] for k in keys])
            low, high = np.nanpercentile(pss.alpha(table, weights), [2.5, 97.5])
            rows.append({"Outcome": outcome, "Runs": n, "PSS": f"{pss.alpha(table)[0]:.3f}",
                         "Low_95": f"{low:.3f}", "High_95": f"{high:.3f}", "Articles": len(keys)})
    pss.draw.write(pss.compare.OUT / "v6_by_run_pss.csv", rows)
    for r in rows:
        print(*r.values())

    plot.style()
    last = len(runs)
    fig, ax = plt.subplots(figsize=(5.4, 3.5))
    for level in (0.7, 0.9, 1.0):
        ax.axhline(level, color=plot.GRID, lw=0.8, zorder=0)
    ax.axhline(0.8, color=plot.GRAY, lw=1.2, dashes=(5, 4), zorder=1)
    for outcome, (name, color, marker) in OUTCOMES.items():
        mine = [r for r in rows if r["Outcome"] == outcome]
        x, y, low, high = ([float(r[c]) for r in mine] for c in ("Runs", "PSS", "Low_95", "High_95"))
        ax.fill_between(x, low, high, color=color, alpha=0.12, lw=0)
        ax.plot(x, y, color=color, marker=marker, ms=6, lw=2)
        ax.text(1.02, y[-1], name, transform=ax.get_yaxis_transform(), va="center")
    ax.set_xlabel("Run count", labelpad=6)
    ax.set_ylabel(r"PSS (Krippendorff's $\alpha$)", labelpad=8)
    ax.set_xticks([n for n in range(2, last + 1) if last < 8 or n == 2 or n % 5 == 0])
    ax.set_xlim(2 - 0.05 * (last - 2), last + 0.05 * (last - 2))
    ax.set_ylim(0.7, 1.01)
    ax.set_yticks([0.7, 0.8, 0.9, 1.0])
    ax.spines[["left", "right", "top"]].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(length=0, colors=plot.GRAY)
    plot.save(fig, "stability_by_run")


if __name__ == "__main__":
    main()
