"""Step 8k: make the sheet for checking the model's codes for the 40 held-out articles.

Each article gets one line per method (or one line "only_theory"), and a last line "anything missing?".
The codes are the majority of the runs (see 08i). The votes and flags are left out of the sheet on purpose, so that
they don't influence the reviewer. The quote comes from the first run that lists the method.

To fill in, using the final promptbook, after looking through the article itself:
    Verdict            for a method or only_theory: correct, borderline (debatable, but defensible) or wrong
                       for "anything missing?": none, borderline (could be added, but fine without) or missing
    Missing_Methods    the labels that are missing or could be added, separated by ";"
    Reason             short, with the rule of the promptbook; required unless the verdict is correct or none

Reads   data/08_methods/coding_samples.csv, data/08_methods/llm/<promptbook>/<model>/run_<n>/*.json
Writes  data/08_methods/held_out_review.csv    never overwritten

Usage: python3 code/build/08k_make_review_sheet.py --prompt v6 --model gemma --runs 1 2 3
"""

import argparse
import importlib
import json

compare = importlib.import_module("08g_compare_with_hand_codes")
draw = importlib.import_module("08d_draw_coding_samples")
majority = importlib.import_module("08i_majority_vote")

SHEET = compare.DATA / "held_out_review.csv"
MISSING = "anything missing?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    a = ap.parse_args()
    if SHEET.exists():
        raise SystemExit(f"{SHEET.name} already exists and is not overwritten, because it may hold verdicts.")
    if len(a.runs) % 2 == 0 or len(set(a.runs)) != len(a.runs):
        raise SystemExit("Give an odd number of different runs, so that there are no ties.")

    out = []
    for article in compare.read(compare.DATA / "coding_samples.csv"):
        if article["Role"] != "code":
            continue
        rows, quotes = [], {}
        for n in a.runs:
            path = compare.OUT / a.prompt / a.model / f"run_{n}" / f"{article['Key']}.json"
            answer = json.loads(json.loads(path.read_text(encoding="utf-8"))["response"]["choices"][0]["message"]["content"])
            found = answer["methods"]
            others = [m for m in found if m["label"] == "other"]
            for m in found:
                quotes.setdefault(m["label"], m["quote"])
            rows.append({"Key": article["Key"], "DOI": article["DOI"],
                         **{f"Method_{i + 1}": m["label"] for i, m in enumerate(found)},
                         "Other_Name": "; ".join(m["other_name"] for m in others),
                         "Other_Kind": "; ".join(m["other_kind"] for m in others),
                         "Only_Theory": str(answer["only_theory"]), "Method_Quotes": "", "Note": ""})
        result = majority.vote(rows)
        codes = result["kept"] + (["only_theory"] if result["Only_Theory"] else [])
        for code in codes + [MISSING]:
            out.append({**{c: article[c] for c in ("Order", "Key", "Title", "Author_1", "Year_Published")},
                        "Model_Answer": code,
                        "Other_Name": f"{result['Other_Name']} ({result['Other_Kind']})" if code == "other" else "",
                        "Verdict": "", "Missing_Methods": "", "Reason": "", "Quote": quotes.get(code, "")})
    draw.write(SHEET, out)
    print(f"{len({r['Key'] for r in out})} articles, {len(out)} lines: {SHEET.relative_to(compare.ROOT)}")


if __name__ == "__main__":
    main()
