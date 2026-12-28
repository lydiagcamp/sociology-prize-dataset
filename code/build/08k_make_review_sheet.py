"""Step 8k: make the sheet for the blind review of the 30 held-out articles.

For each article, the different answers of the hand codes and of the three models (majority of three runs) are listed
as options A, B, ... in a random but fixed order, with the methods in alphabetical order. The sheet does not say whose
answer an option is, or how many gave it. Articles on which all four agree are left out.

To fill in for every option:  Acceptable   yes or no, by the rules of the promptbook; several options can be yes
                              Reason       short, when the answer is no
If no option is right, all are no, and the right methods go under Reason.

Reads   data/08_methods/held_out_30_codes.csv, data/08_methods/llm/<promptbook>/<model>/run_majority.csv
Writes  data/08_methods/held_out_30_review.csv    never overwritten

Usage: python3 code/build/08k_make_review_sheet.py --prompt v6
"""

import argparse
import hashlib
import importlib

compare = importlib.import_module("08g_compare_with_hand_codes")
draw = importlib.import_module("08d_draw_coding_samples")

HAND, SHEET = compare.DATA / "held_out_30_codes.csv", compare.DATA / "held_out_30_review.csv"
MODELS = ("gemma", "luna", "terra")


def answer(row):
    return "; ".join(sorted(set(compare.methods(row)))) or ("only theory" if row["Only_Theory"] == "1" else "no majority")


def answers(prompt):
    """{article: {"hand": answer, "gemma": answer, ...}}"""
    found = {"hand": {r["Key"]: r for r in compare.read(HAND)}}
    for m in MODELS:
        found[m] = {r["Key"]: r for r in compare.read(compare.OUT / prompt / m / "run_majority.csv")}
    return {key: {who: answer(rows[key]) for who, rows in found.items()} for key in found["hand"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    a = ap.parse_args()
    if SHEET.exists():
        raise SystemExit(f"{SHEET.name} already exists and is not overwritten, because it may be filled in.")
    given, out = answers(a.prompt), []
    for r in compare.read(HAND):
        options = sorted(set(given[r["Key"]].values()), key=lambda x: hashlib.sha256(f"{r['Key']}|{x}".encode()).hexdigest())
        if len(options) > 1:
            out += [{**{c: r[c] for c in ("Order", "Key", "Title", "Author_1", "Year_Published")}, "Option": "ABCD"[i],
                     "Methods": x, "Acceptable": "", "Reason": ""} for i, x in enumerate(options)]
    draw.write(SHEET, out)
    print(f"{len({r['Key'] for r in out})} of {len(given)} articles to review, {len(out)} options: {SHEET.relative_to(compare.ROOT)}")


if __name__ == "__main__":
    main()
