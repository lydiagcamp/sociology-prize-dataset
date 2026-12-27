"""Step 8f: turn the saved answers of one run into a table, one row per article.

The model's codes are copied as they are. The script only adds what follows from them:
    Only_Theory   the model's own answer from v4 on; for v1 to v3, 1 when no method was found
    Type          quantitative, qualitative, mixed, theory, or uncertain (an "other" method of unsure kind)
    Flags         things to look at; a flag never changes a code:
                  "qualitative paper claims causality", "theory paper claims causality",
                  "claim and basis disagree", "design basis without a causal design",
                  "stated without the word cause" (in the quote given),
                  "only theory and methods disagree" (only theory with methods, or neither),
                  "other without a name", "method listed twice", "quote not found" (not in the article's text)
                  The flags about causality only exist for v1 to v3, the versions that ask for a causal claim.

The held-out articles that are coded by hand (Role "code" in coding_samples.csv) are left out until --with-held-out is
given, so that nobody sees the model's answers for them before they are coded.

Merge with data/articles.csv on Key (built from the DOI, see 08c), and check that DOI agrees.

Reads   data/08_methods/llm/<promptbook>/<model>/run_<n>/*.json
Writes  data/08_methods/llm/<promptbook>/<model>/run_<n>.csv

Usage: python3 code/build/08f_build_methods_table.py --prompt v1 --model gemma --run 1
"""

import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/08_methods"
OUT = DATA / "llm"
QUALITATIVE = {"qualitative_interviews", "ethnography", "archival_qualitative", "qualitative_content_analysis",
               "document_or_content_analysis"}
CAUSE_WORD = re.compile(r"\bcaus(e|es|ed|ing|al|ally|ality|ation)\b", re.I)  # not "because"
CAUSAL_DESIGNS = {"experiment", "difference_in_differences", "instrumental_variable", "regression_discontinuity"}


def plain(text):
    """Letters and digits only; joined letters such as the single character "\ufb01" become "fi"."""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).lower())


def paper_type(methods):
    if not methods:
        return "theory"
    kinds = {m["other_kind"] or "unsure" if m["label"] == "other"
             else "qualitative" if m["label"] in QUALITATIVE else "quantitative" for m in methods}
    if {"quantitative", "qualitative"} <= kinds:
        return "mixed"
    return "uncertain" if "unsure" in kinds else kinds.pop()


def flags(answer, kind, text):
    methods, claim, basis = answer["methods"], answer.get("causal_claim"), answer.get("causal_basis")
    labels = [m["label"] for m in methods if m["label"] != "other"]
    quotes = [m["quote"] for m in methods] + ([answer["causal_quote"]] if claim else [])
    checks = [
        (claim and kind in ("qualitative", "theory"), f"{kind} paper claims causality"),
        (bool(claim) != bool(basis), "claim and basis disagree"),
        (basis in ("design", "both") and not CAUSAL_DESIGNS & set(labels), "design basis without a causal design"),
        (basis in ("stated", "both") and not CAUSE_WORD.search(answer["causal_quote"]), "stated without the word cause"),
        ("only_theory" in answer and bool(answer["only_theory"]) == bool(methods), "only theory and methods disagree"),
        (any(m["label"] == "other" and not m["other_name"].strip() for m in methods), "other without a name"),
        (len(labels) != len(set(labels)), "method listed twice"),
        (any(not plain(q) or plain(q) not in text for q in quotes), "quote not found"),
    ]
    return "; ".join(name for wrong, name in checks if wrong)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--run", default="1")
    ap.add_argument("--with-held-out", action="store_true", help="only after the held-out articles are coded by hand")
    a = ap.parse_args()
    folder = OUT / a.prompt / a.model / f"run_{a.run}"
    with open(DATA / "text_check.csv", newline="") as f:
        dois = {r["Key"]: r["DOI"] for r in csv.DictReader(f)}

    with open(DATA / "coding_samples.csv", newline="") as f:
        held_out = {r["Key"] for r in csv.DictReader(f) if r["Role"] == "code"}

    answers, hidden = {}, 0
    for path in sorted(folder.glob("*.json")):
        if path.stem in held_out and not a.with_held_out:
            hidden += 1
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        answers[record["key"]] = json.loads(record["response"]["choices"][0]["message"]["content"])
    if not answers:
        raise SystemExit(f"no saved answers in {folder}")

    width = max(4, max(len(x["methods"]) for x in answers.values()))
    rows = []
    for key, x in answers.items():
        text = plain((DATA / f"text/{key}.txt").read_text(encoding="utf-8"))
        kind = paper_type(x["methods"])
        labels = [m["label"] for m in x["methods"]]
        others = [m for m in x["methods"] if m["label"] == "other"]
        rows.append({"Key": key, "DOI": dois[key],
                     **{f"Method_{i + 1}": labels[i] if i < len(labels) else "" for i in range(width)},
                     "Other_Name": "; ".join(m["other_name"] for m in others),
                     "Other_Kind": "; ".join(m["other_kind"] for m in others),
                     "Only_Theory": x.get("only_theory", int(not labels)), "Type": kind,
                     **({"Causal_Claim": x["causal_claim"], "Causal_Basis": x["causal_basis"]} if "causal_claim" in x else {}),
                     "Flags": flags(x, kind, text), "Method_Quotes": " | ".join(m["quote"] for m in x["methods"]),
                     **({"Causal_Quote": x["causal_quote"]} if "causal_claim" in x else {}), "Note": x["note"]})
    path = folder.with_name(folder.name + ".csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    if hidden:
        print(f"{hidden} held-out articles left out until they are coded by hand (--with-held-out)")
    print(f"{len(rows)} articles, {sum(bool(r['Flags']) for r in rows)} with a flag: {path.relative_to(OUT.parent)}")


if __name__ == "__main__":
    main()
