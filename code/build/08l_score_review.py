"""Step 8l: count the verdicts of the review of the 40 held-out articles.

The rules were written before any verdict was given:
    acceptable article    no method is wrong and none is missing (borderline is allowed)
    fully correct article the same, without anything borderline
The reviewer saw the model's codes, so this is an expert review and not an agreement between independent coders.

Reads   data/08_methods/held_out_review.csv    made by 08k, filled in by hand
Usage: python3 code/build/08l_score_review.py
"""

import argparse
import importlib
from collections import Counter, defaultdict
from math import sqrt

compare = importlib.import_module("08g_compare_with_hand_codes")
sheet = importlib.import_module("08k_make_review_sheet")


def share(k, n):
    """k of n with its 95% Wilson interval."""
    z, p = 1.96, k / n
    middle, half = p + z * z / (2 * n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    low, high = ((middle + s * half) / (1 + z * z / n) for s in (-1, 1))
    return f"{k} of {n} ({p:.0%}, 95% interval {max(low, 0):.0%} to {min(high, 1):.0%})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", default=str(sheet.SHEET), help="another sheet, for testing")
    a = ap.parse_args()
    rows, problems = compare.read(a.sheet), []
    articles, per_method, missed = defaultdict(list), defaultdict(Counter), Counter()
    for r in rows:
        last = r["Model_Answer"] == sheet.MISSING
        verdict = r["Verdict"].strip().lower()
        where = f"article {r['Order']}, {r['Model_Answer']}"
        if verdict not in (("none", "borderline", "missing") if last else ("correct", "borderline", "wrong")):
            problems.append(f"{where}: verdict '{verdict}'")
            continue
        if verdict not in ("correct", "none") and not r["Reason"].strip():
            problems.append(f"{where}: no reason")
        added = [m.strip().lower().replace(" ", "_") for m in r["Missing_Methods"].split(";") if m.strip()]
        if last and (verdict == "none") == bool(added):
            problems.append(f"{where}: verdict '{verdict}' and Missing_Methods don't fit together")
        articles[r["Key"]].append(verdict)
        if last:
            missed.update((m, verdict) for m in added)
        else:
            per_method[r["Model_Answer"]][verdict] += 1
    if problems:
        raise SystemExit(f"{len(problems)} lines to finish or fix:\n  " + "\n  ".join(problems[:20]))

    n = len(articles)
    bad = {"wrong", "missing"}
    print(f"Acceptable articles     {share(sum(not bad & set(v) for v in articles.values()), n)}")
    print(f"Fully correct articles  {share(sum(not (bad | {'borderline'}) & set(v) for v in articles.values()), n)}")
    print("\nThe model's answers       correct  borderline  wrong")
    for m, c in sorted(per_method.items(), key=lambda x: -sum(x[1].values())):
        print(f"{m:32}{c['correct']:>3}{c['borderline']:>9}{c['wrong']:>9}")
    print("\nNot listed by the model")
    for (m, verdict), k in missed.most_common():
        print(f"  {m}: {k} ({verdict})")


if __name__ == "__main__":
    main()
