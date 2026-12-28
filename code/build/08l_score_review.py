"""Step 8l: count the blind review of the 30 held-out articles (made by 08k).

For the hand codes and each model: in how many articles was the whole answer judged acceptable? Articles on which all
four agree were not reviewed and count as acceptable.

Reads   data/08_methods/held_out_30_review.csv, filled in, and the files 08k reads
held_out_30_review.csv is the blind review; held_out_30_review_revised.csv is the same after a second look at some articles.

Usage: python3 code/build/08l_score_review.py --prompt v6 [--sheet data/08_methods/held_out_30_review_revised.csv]
"""

import argparse
import importlib
from math import sqrt

compare = importlib.import_module("08g_compare_with_hand_codes")
review = importlib.import_module("08k_make_review_sheet")


def share(k, n):
    """k of n with its 95% Wilson interval."""
    z, p = 1.96, k / n
    middle, half = p + z * z / (2 * n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    low, high = ((middle + s * half) / (1 + z * z / n) for s in (-1, 1))
    return f"{k} of {n} ({p:.0%}, 95% interval {max(low, 0):.0%} to {min(high, 1):.0%})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--sheet", default=str(review.SHEET), help="another sheet, such as held_out_30_review_revised.csv")
    a = ap.parse_args()
    given, verdict, problems = review.answers(a.prompt), {}, []
    for r in compare.read(a.sheet):
        v = r["Acceptable"].strip().lower()
        if v not in ("yes", "no"):
            problems.append(f"article {r['Order']}, option {r['Option']}: '{v}'")
        verdict[r["Key"], r["Methods"]] = v
    if problems:
        raise SystemExit(f"{len(problems)} lines to finish or fix:\n  " + "\n  ".join(problems))
    for who in ("hand", *review.MODELS):
        fine = [len(set(x.values())) == 1 or verdict[key, x[who]] == "yes" for key, x in given.items()]
        print(f"{who:8}{share(sum(fine), len(fine))}")


if __name__ == "__main__":
    main()
