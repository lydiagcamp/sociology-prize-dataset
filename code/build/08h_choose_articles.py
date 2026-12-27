"""Step 8h: choose the next 10 articles to code by hand (active sampling, adapted from Zhen et al. 2025).

The model has coded the pool several times: at several temperatures (more or less randomness in its answers) and
with several wordings of the same promptbook. Where its answers change, it is unsure. As in the paper,
    uncertainty of an article = disagreement between temperatures + disagreement between wordings
where the disagreement is the average, over all pairs of answers, of
    1 - (methods in both answers / methods in either answer)      0 when the lists are the same, 1 when nothing is shared
    + 1 if the causal claim differs (only v1 to v3 ask for it)
The paper rewords the texts; here the instructions are reworded, because rewording whole articles could change them.
Chosen:
    8 uncertain    the most uncertain articles, but at most 3 of one type of paper and 4 of one decade, so that they
                   are not all the same problem (the limits are dropped if they leave fewer than 8)
    2 random       the next articles in the random order of 08d; they can show errors the model makes every time
Articles chosen in earlier rounds are left out.

Writes  data/08_methods/round_<n>_codes.csv       empty coding sheet, in mixed order, without saying why each was chosen
        data/08_methods/to_read/round_<n>/        the articles (git-ignored)
        data/08_methods/round_<n>_selection.csv   why each was chosen: DON'T OPEN BEFORE CODING

Usage: python3 code/build/08h_choose_articles.py --round 1 --model gemma --prompts v3 v3_reworded_a v3_reworded_b
           --temperatures 0.5 1
       (after 08e with --sample pool, or uncoded from round 2 on, and 08f, for each prompt, and for the first prompt at each temperature;
       the first prompt at its usual temperature, 0, counts in both comparisons)
"""

import argparse
import csv
import hashlib
import importlib
from collections import Counter
from itertools import combinations
from pathlib import Path

draw = importlib.import_module("08d_draw_coding_samples")
codes = importlib.import_module("08g_compare_with_hand_codes").codes

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/08_methods"
UNCERTAIN, RANDOM, MAX_TYPE, MAX_DECADE = 8, 2, 3, 4


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def disagreement(answers):
    def differ(a, b):
        x, y = set(a["methods"]), set(b["methods"])
        return (1 - len(x & y) / len(x | y) if x | y else 0) + (a["claim"] != b["claim"])
    pairs = list(combinations(answers, 2))
    if not pairs:
        return 0
    return sum(differ(a, b) for a, b in pairs) / len(pairs)


def pick_uncertain(rows):
    """rows sorted from most to least uncertain; only articles with some disagreement can be picked."""
    rows = [r for r in rows if r["Uncertainty"] > 0]
    types, decades, picked = Counter(), Counter(), []
    for r in rows:
        if len(picked) < UNCERTAIN and types[r["Type"]] < MAX_TYPE and decades[r["Decade"]] < MAX_DECADE:
            picked.append(r)
            types[r["Type"]] += 1
            decades[r["Decade"]] += 1
    return picked + [r for r in rows if r not in picked][:UNCERTAIN - len(picked)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--prompts", nargs="+", required=True, help="the promptbook, then its rewordings")
    ap.add_argument("--temperatures", nargs="*", default=[], help="besides 0")
    a = ap.parse_args()
    sheet, selection = (DATA / f"round_{a.round}_{x}.csv" for x in ("codes", "selection"))
    if sheet.exists() or selection.exists():
        raise SystemExit(f"Round {a.round} was already drawn.")
    if len(a.prompts) + len(a.temperatures) < 2:
        raise SystemExit("At least two sets of answers are needed.")

    done = {r["Key"] for n in range(1, a.round) for r in read(DATA / f"round_{n}_selection.csv")}
    pool = [r for r in read(DATA / "coding_samples.csv") if r["Role"] == "pool" and r["Key"] not in done]

    def answers_of(prompt, run):
        return {r["Key"]: codes(r) for r in read(DATA / f"llm/{prompt}/{a.model}/run_{run}.csv")}
    by_wording = [answers_of(p, "1") for p in a.prompts]
    by_temperature = by_wording[:1] + [answers_of(a.prompts[0], f"t{float(t):g}") for t in a.temperatures]
    missing = sum(r["Key"] not in t for r in pool for t in by_wording + by_temperature[1:])
    if missing:
        raise SystemExit(f"{missing} answers are missing; run 08e again for the pool, then 08f.")

    for r in pool:
        wording, temperature = (disagreement([t[r["Key"]] for t in x]) for x in (by_wording, by_temperature))
        r.update(Wording=round(wording, 3), Temperature=round(temperature, 3), Uncertainty=round(wording + temperature, 3),
                 Type=by_wording[0][r["Key"]]["type"], Decade=r["Year_Published"][:3] + "0s")
    ranked = sorted(pool, key=lambda r: (-r["Uncertainty"], int(r["Order"])))
    uncertain = pick_uncertain(ranked)
    rest = [r for r in pool if r not in uncertain]
    rest.sort(key=lambda r: int(r["Order"]))
    chosen = [{**r, "Chosen_As": "uncertain"} for r in uncertain]
    chosen += [{**r, "Chosen_As": "random"} for r in rest[:UNCERTAIN + RANDOM - len(uncertain)]]
    chosen.sort(key=lambda r: hashlib.sha256(f"round {a.round}|{r['Key']}".encode()).hexdigest())
    for i, r in enumerate(chosen, 1):
        r["Order"] = i

    draw.write(selection, [{c: r[c] for c in ("Order", "Key", "Chosen_As", "Uncertainty", "Wording", "Temperature", "Type", "Decade")} for r in chosen])
    draw.write(sheet, [{**{c: r[c] for c in ("Order", "Key", "DOI", "Title", "Author_1", "Year_Published")},
                        **{c: "" for c in draw.CODES}} for r in chosen])
    draw.copy_to_read(chosen, DATA / f"to_read/round_{a.round}")
    print(f"The answers disagree on {sum(r['Uncertainty'] > 0 for r in pool)} of {len(pool)} articles. "
          f"{len(chosen)} chosen, see {sheet.name}")


if __name__ == "__main__":
    main()
