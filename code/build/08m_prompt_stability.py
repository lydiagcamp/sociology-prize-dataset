"""Step 8m: prompt stability scores (PSS), after Barrie, Palaiologou and Tornberg (arXiv:2407.02039v3).

PSS is Krippendorff's alpha with the sets of answers as the "raters". 1 is perfect agreement, 0 is chance.
    intra   the same promptbook, model and settings, run several times
    inter   the same instructions in different words, one run each
It measures stability, not accuracy.

An article can have several methods, so alpha (nominal) is calculated for:
    type           quantitative, qualitative, mixed, theory or uncertain
    all methods    the whole set of methods counts as one label, so one difference makes two sets different
    each method    listed or not
    mean of methods    the plain average of the alphas of the methods

Differences from the paper: rewordings are written by hand or by a model and approved, not made by PEGASUS at many
temperatures; there are fewer runs and rewordings; and the 95% intervals resample whole articles, because the answers
for one article belong together (the paper resamples single answers).

The 40 held-out articles are left out, unless --with-held-out is given. Then the number of articles with each method is
not shown or saved, because comparing it with the number without them would hint at the answers for these articles
before they are coded by hand.

Reads   data/08_methods/llm/<promptbook>/<model>/run_<n>.csv    made by 08f (held-out articles are left out there)
        with --with-held-out also the saved answers of the held-out articles, run_<n>/*.json
Writes  data/08_methods/llm/<name>_pss.csv

Usage: python3 code/build/08m_prompt_stability.py --name v6_intra --sets v6/gemma/run_1 v6/gemma/run_2 v6/gemma/run_3
       python3 code/build/08m_prompt_stability.py --name v5_inter --sets v5/gemma/run_1 v5_reworded_a/gemma/run_1 v5_reworded_b/gemma/run_1
"""

import argparse
import importlib
import json

import numpy as np

compare = importlib.import_module("08g_compare_with_hand_codes")
draw = importlib.import_module("08d_draw_coding_samples")
table = importlib.import_module("08f_build_methods_table")
DRAWS, SEED = 2000, 1


def alpha(counts, weights=None):
    """Krippendorff's alpha for nominal labels. counts: articles x labels, how many raters gave each label.
    weights: samples x articles, how often each article is in each bootstrap sample."""
    w = np.ones((1, len(counts))) if weights is None else weights
    m = counts.sum(1)[0]
    observed = w @ ((m * m - (counts ** 2).sum(1)) / (m - 1))
    totals = w @ counts
    n = totals.sum(1)
    expected = (n ** 2 - (totals ** 2).sum(1)) / (n - 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(expected > 0, 1 - observed / expected, np.nan)


def count(labels):
    """labels: one list per article, with one label per rater."""
    names = {x: i for i, x in enumerate(sorted({x for row in labels for x in row}))}
    out = np.zeros((len(labels), len(names)))
    for i, row in enumerate(labels):
        for x in row:
            out[i, names[x]] += 1
    return out


def saved_answer(name, key):
    """The codes of one held-out article, in the form of the tables made by 08f."""
    record = json.loads((compare.OUT / name / f"{key}.json").read_text(encoding="utf-8"))
    found = json.loads(record["response"]["choices"][0]["message"]["content"])["methods"]
    return {"Key": key, "Type": table.paper_type(found), **{f"Method_{i + 1}": m["label"] for i, m in enumerate(found)}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--sets", nargs="+", required=True, help="at least two, as <promptbook>/<model>/run_<n>")
    ap.add_argument("--same-articles-as", help="use only the articles that are also in this set")
    ap.add_argument("--with-held-out", action="store_true", help="include the held-out articles")
    a = ap.parse_args()
    if len(set(a.sets)) < 2 or len(set(a.sets)) != len(a.sets):
        raise SystemExit("Give at least two different sets.")
    sets = [{r["Key"]: r for r in compare.read(compare.OUT / f"{s}.csv")} for s in a.sets]
    keys = set.intersection(*(set(s) for s in sets))
    if a.same_articles_as:
        keys &= {r["Key"] for r in compare.read(compare.OUT / f"{a.same_articles_as}.csv")}
    held_out = {r["Key"] for r in compare.read(compare.DATA / "held_out_codes.csv") if r["Role"] == "code"}
    keys -= held_out
    if a.with_held_out:
        for name, s in zip(a.sets, sets):
            s.update({k: saved_answer(name, k) for k in held_out})
        keys |= held_out
    keys = sorted(keys)

    methods = [[frozenset(compare.methods(s[k])) for s in sets] for k in keys]
    found = sorted({m for row in methods for x in row for m in x})
    tables = {"type": count([[s[k]["Type"] for s in sets] for k in keys]),
              "all methods": count([["; ".join(sorted(x)) for x in row] for row in methods]),
              **{m: count([[str(m in x) for x in row] for row in methods]) for m in found}}
    weights = np.random.default_rng(SEED).multinomial(len(keys), np.full(len(keys), 1 / len(keys)), DRAWS).astype(float)
    score = {c: alpha(t)[0] for c, t in tables.items()}
    boot = {c: alpha(t, weights) for c, t in tables.items()}
    score["mean of methods"] = np.mean([score[m] for m in found])
    boot["mean of methods"] = np.nanmean([boot[m] for m in found], axis=0)

    rows = []
    for c in ["type", "all methods", "mean of methods"] + sorted(found, key=lambda m: -score[m]):
        low, high = np.nanpercentile(boot[c], [2.5, 97.5])
        listed = sum(any(c in x for x in row) for row in methods) if c in found and not a.with_held_out else ""
        rows.append({"Outcome": c, "PSS": f"{score[c]:.3f}", "Low_95": f"{low:.3f}", "High_95": f"{high:.3f}",
                     "Articles": len(keys), "Articles_With_Method": listed, "Sets": "; ".join(a.sets)})
    draw.write(compare.OUT / f"{a.name}_pss.csv", rows)
    print(f"{a.name}: {len(keys)} articles, {len(sets)} sets of answers")
    for c, labels in (("type", [{s[k]["Type"] for s in sets} for k in keys]), ("all methods", [set(row) for row in methods])):
        same = sum(len(x) == 1 for x in labels)
        print(f"  the same in all sets, {c}: {same} ({same / len(keys):.1%})")
    for r in rows:
        print(f"  {r['Outcome']:32}{r['PSS']}  ({r['Low_95']} to {r['High_95']})  {r['Articles_With_Method']}")


if __name__ == "__main__":
    main()
