"""Step 6b. Count the wrong cells in the hand check, and give the highest error rate that the
check still allows, with 95% confidence.

Usage, from the project root, after the checklist is filled in:  python3 code/build/06b_count_errors.py

Reads
  data/06_random_check/checklist.csv   the drawn cells (step 6a), with the OK column filled in:
                                       yes (or 1) if the cell is right, no (or 0) if it is wrong

Writes
  data/06_random_check/results.csv     for each kind of cell and for all cells: how many were
                                       checked, how many were wrong, and the 95% upper bound

The upper bound is the exact one-sided (Clopper-Pearson) bound: the largest error rate under
which finding this few wrong cells would still happen at least 5% of the time.
"""

import csv
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data/06_random_check"
RIGHT, WRONG = {"yes", "1"}, {"no", "0"}


def upper_bound(n, wrong, confidence=0.95):
    def chance(p):  # the chance of finding `wrong` or fewer wrong cells in n, if the rate is p
        return sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(wrong + 1))
    low, high = wrong / n, 1.0
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if chance(mid) > 1 - confidence else (low, mid)
    return high


def kind(column):
    if column.endswith("_Gender"):
        return "Author gender"
    return "Author name" if column.startswith("Author_") else column


def main():
    with open(DIR / "checklist.csv", newline="", encoding="utf-8") as f:
        cells = list(csv.DictReader(f))
    unanswered = [c["Check_ID"] for c in cells if c["OK"].strip().lower() not in RIGHT | WRONG]
    if unanswered:
        sys.exit(f"{len(unanswered)} cells have no answer yet: {', '.join(unanswered[:10])}")

    groups = defaultdict(list)
    for c in cells:
        groups[kind(c["Column"])].append(c["OK"].strip().lower() in WRONG)
    rows = [{"Cells": k, "Checked": len(v), "Wrong": sum(v), "Upper_Bound_95": f"{upper_bound(len(v), sum(v)):.3f}"}
            for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1]))]
    every = [w for v in groups.values() for w in v]
    rows.append({"Cells": "All", "Checked": len(every), "Wrong": sum(every),
                 "Upper_Bound_95": f"{upper_bound(len(every), sum(every)):.3f}"})

    with open(DIR / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    total = rows[-1]
    print(f"{total['Wrong']} of {total['Checked']} cells wrong; with 95% confidence, fewer than "
          f"{float(total['Upper_Bound_95']):.1%} of all cells are wrong")
    for w in (c for c in cells if c["OK"].strip().lower() in WRONG):
        print(f"  wrong: {w['Check_ID']} row {w['Row']} {w['Column']}: {w['Value']} ({w['Notes']})")
    print("-> data/06_random_check/results.csv")


if __name__ == "__main__":
    main()
