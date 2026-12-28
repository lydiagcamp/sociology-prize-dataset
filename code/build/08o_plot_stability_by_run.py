"""Step 8o: how the prompt stability score (PSS) settles as runs are added, for two models.

After Figure 3 of Barrie, Palaiologou and Tornberg (arXiv:2407.02039v3): at run count n, the score is Krippendorff's
alpha across runs 1 to n (see 08m). Both models use promptbook v6 on the same 30 development articles. Every
run_<n>.csv that both models have is used, so the lines grow when runs are added.

Reads   data/08_methods/llm/v6/<model>/run_<n>.csv
Writes  data/08_methods/llm/v6_by_run_pss.csv (with 95% intervals, which are wide and not drawn), docs/figures/stability_by_run.png and .pdf

Usage: python3 code/build/08o_plot_stability_by_run.py
"""

import importlib

import matplotlib.pyplot as plt
import numpy as np

plot = importlib.import_module("08n_plot_prompt_stability")
pss = importlib.import_module("08m_prompt_stability")
MODELS = {"gemma": ("Gemma 4 31B", plot.BLUE, "o"), "luna": ("GPT-5.6 Luna", plot.ORANGE, "D")}
OUTCOMES = {"type": "Type of paper", "all methods": "Exact set of methods"}


def main():
    runs = {}
    for model in MODELS:
        runs[model] = []
        while (path := pss.compare.OUT / f"v6/{model}/run_{len(runs[model]) + 1}.csv").exists():
            runs[model].append({r["Key"]: r for r in pss.compare.read(path)})
    last = min(len(r) for r in runs.values())
    keys = sorted(set.intersection(*(set(s) for r in runs.values() for s in r)))
    weights = np.random.default_rng(pss.SEED).multinomial(len(keys), np.full(len(keys), 1 / len(keys)), pss.DRAWS).astype(float)
    label = {"type": lambda r: r["Type"], "all methods": lambda r: "; ".join(sorted(set(pss.compare.methods(r))))}

    rows = []
    for outcome in OUTCOMES:
        for model in MODELS:
            for n in range(2, last + 1):
                table = pss.count([[label[outcome](s[k]) for s in runs[model][:n]] for k in keys])
                low, high = np.nanpercentile(pss.alpha(table, weights), [2.5, 97.5])
                rows.append({"Outcome": outcome, "Model": model, "Runs": n, "PSS": f"{pss.alpha(table)[0]:.3f}",
                             "Low_95": f"{low:.3f}", "High_95": f"{high:.3f}", "Articles": len(keys)})
    pss.draw.write(pss.compare.OUT / "v6_by_run_pss.csv", rows)
    for r in rows:
        print(*r.values())

    plot.style()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3), sharey=True, layout="constrained")
    for ax, (outcome, title) in zip(axes, OUTCOMES.items()):
        for model, (name, color, marker) in MODELS.items():
            mine = [r for r in rows if r["Outcome"] == outcome and r["Model"] == model]
            x = [r["Runs"] for r in mine]
            ax.plot(x, [float(r["PSS"]) for r in mine], color=color, marker=marker, ms=6, lw=2, label=name)
        ax.axhline(0.8, color=plot.GRAY, lw=1.2, dashes=(5, 4), zorder=1)
        ax.set_title(title, fontproperties=plot.BOLD, fontsize=11, loc="left")
        ax.set_xlabel("Run count")
        ax.set_xticks([n for n in range(2, last + 1) if last < 8 or n == 2 or n % 5 == 0])
        ax.set_xlim(2 - 0.06 * (last - 2), last + 0.06 * (last - 2))
        ax.set_ylim(0.58, 1.02)
        ax.set_yticks([0.6, 0.7, 0.8, 0.9, 1.0])
        for level in (0.6, 0.7, 0.9, 1.0):
            ax.axhline(level, color=plot.GRID, lw=0.8, zorder=0)
        ax.spines[["left", "right", "top"]].set_visible(False)
        ax.spines["bottom"].set_color("#c2c2c2")
        ax.tick_params(length=0, colors=plot.GRAY)
    axes[0].set_ylabel(r"PSS (Krippendorff's $\alpha$)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, frameon=False)
    plot.save(fig, "stability_by_run")


if __name__ == "__main__":
    main()
