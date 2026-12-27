"""Step 8i: combine several runs of the same promptbook and model by majority vote.

The model does not always give the same answer twice. For each article, a method is kept when more than half of the runs
list it, and only_theory is 1 when more than half of the runs say so. No other change is made to the codes.
    Votes    how many runs list each method, including the ones that were dropped
    Flags    "runs disagree" when the runs do not all give the same methods, "no majority" when no method has a majority
             although most runs do not call the article only theory, and "only theory and methods disagree"

Reads   data/08_methods/llm/<promptbook>/<model>/run_<n>.csv     made by 08f
Writes  data/08_methods/llm/<promptbook>/<model>/run_majority.csv

Usage: python3 code/build/08i_majority_vote.py --prompt v6 --model gemma --runs 1 2 3
"""

import argparse
import csv
import importlib
from collections import Counter

compare = importlib.import_module("08g_compare_with_hand_codes")
table = importlib.import_module("08f_build_methods_table")


def vote(rows):
    """One row from the rows of the same article in each run."""
    half = len(rows) / 2
    votes = Counter(m for r in rows for m in dict.fromkeys(compare.methods(r)))
    kept = [m for m, n in votes.most_common() if n > half]
    theory = int(sum(r["Only_Theory"] == "1" for r in rows) > half)
    others = [r for r in rows if "other" in compare.methods(r)] if "other" in kept else []
    kinds = Counter(r["Other_Kind"] for r in others).most_common(1)
    kind = kinds[0][0] if kinds else ""
    name = next((r["Other_Name"] for r in others if r["Other_Kind"] == kind), "")
    checks = [(len({frozenset(compare.methods(r)) for r in rows}) > 1, "runs disagree"),
              (not kept and not theory, "no majority"), (bool(kept) and theory, "only theory and methods disagree")]
    return {"Key": rows[0]["Key"], "DOI": rows[0]["DOI"], "kept": kept, "Other_Name": name, "Other_Kind": kind,
            "Only_Theory": theory,
            "Type": table.paper_type([{"label": m, "other_kind": kind} for m in kept]) if kept or theory else "uncertain",
            "Flags": "; ".join(n for wrong, n in checks if wrong),
            "Votes": "; ".join(f"{m} {n}" for m, n in votes.most_common()),
            "Method_Quotes": rows[0]["Method_Quotes"], "Note": rows[0]["Note"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    a = ap.parse_args()
    if len(a.runs) % 2 == 0 or len(set(a.runs)) != len(a.runs):
        raise SystemExit("Give an odd number of different runs, so that there are no ties.")
    folder = table.OUT / a.prompt / a.model
    runs = [{r["Key"]: r for r in compare.read(folder / f"run_{n}.csv")} for n in a.runs]
    if any(set(r) != set(runs[0]) for r in runs):
        raise SystemExit("The runs do not cover the same articles.")
    rows = [vote([r[key] for r in runs]) for key in runs[0]]
    width = max(4, max(len(r["kept"]) for r in rows))
    out = []
    for r in rows:
        kept = r.pop("kept")
        out.append({"Key": r.pop("Key"), "DOI": r.pop("DOI"),
                    **{f"Method_{i + 1}": kept[i] if i < len(kept) else "" for i in range(width)}, **r})
    path = folder / "run_majority.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    print(f"{len(out)} articles, the runs disagree on {sum('runs disagree' in r['Flags'] for r in out)}: "
          f"{path.relative_to(table.OUT.parent)}")


if __name__ == "__main__":
    main()
