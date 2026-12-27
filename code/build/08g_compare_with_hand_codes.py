"""Step 8g: compare the model's codes with the hand codes, article by article.

Reads   data/08_methods/<sheet>_codes.csv                               hand codes (pilot, held_out, ...)
        data/08_methods/llm/<promptbook>/<model>/run_<n>.csv            the model's codes (made by 08f)
Writes  data/08_methods/llm/<promptbook>/<model>/<sheet>_run_<n>.csv    both codes side by side, and what differs

Prints
    - how often the two agree on: all the methods (same set, any order), the type of
      paper, the causal claim, and its basis (only when both found a claim), with 95% intervals (Wilson) and,
      for type and causal claim, Cohen's kappa (agreement beyond chance); the first method listed is shown for information only
    - for each method: found by both, only by the model, only by hand, precision and recall

The causal claim is compared only when both the sheet and the promptbook have it (v1 to v3); only theory is
compared when the sheet has that column (from v4 on).

Hand sheet: an article with no methods must have Only_Theory 1 (in the older sheets: "theory" in Notes); a row with nothing filled in is not coded yet
and is skipped. A misspelled label stops the script, so that typing errors don't count as disagreements.
The type of an article coded "other" by hand is compared only if Other_Kind is filled in.

Usage: python3 code/build/08g_compare_with_hand_codes.py --sheet pilot --prompt v1 --model gemma
"""

import argparse
import csv
import importlib
from collections import Counter
from math import sqrt
from pathlib import Path

table = importlib.import_module("08f_build_methods_table")
promptbook_labels = importlib.import_module("08e_run_model").promptbook_labels

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/08_methods"
OUT = DATA / "llm"
BASES = ("stated", "design", "both")


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def methods(row):
    cells = [row[c].strip().lower().replace(" ", "_").replace("-", "_")
             for c in sorted((c for c in row if c.startswith("Method_") and c[7:].isdigit()), key=lambda c: int(c[7:]))]
    return [c for c in cells if c]


def codes(row):
    """The codes of one article, in the same form for the hand sheet and the model's table."""
    found = methods(row)
    kind = (row.get("Other_Kind") or "").strip().lower()
    claim, theory = ((row.get(c) or "").strip() for c in ("Causal_Claim", "Only_Theory"))
    return {"methods": found, "main": found[0] if found else "none",
            "type": row.get("Type") or table.paper_type([{"label": m, "other_kind": kind} for m in found]),
            "claim": {"0.0": "0", "1.0": "1"}.get(claim, claim),
            "theory": {"0.0": "0", "1.0": "1"}.get(theory, theory),
            "basis": (row.get("Causal_Basis") or "").strip().lower()}


def hand_codes(path, labels):
    """The coded rows of a hand sheet, checked for typing errors."""
    rows, errors = {}, []
    for r in read(path):
        filled = [r.get(c) or "" for c in ("Other_Name", "Only_Theory", "Causal_Claim", "Causal_Basis", "Notes")]
        if not methods(r) and not any(x.strip() for x in filled):
            continue
        h, name = codes(r), f"row {r['Order']} ({r['Author_1']})"
        errors += [f"{name}: unknown method {m}" for m in h["methods"] if m not in labels]
        if "Only_Theory" in r:
            if h["theory"] not in ("0", "1"):
                errors.append(f"{name}: Only_Theory must be 0 or 1")
            elif (h["theory"] == "1") == bool(h["methods"]):
                errors.append(f"{name}: Only_Theory must be 1 when there are no methods, and 0 when there are")
        elif not h["methods"] and "theory" not in r["Notes"].lower():
            errors.append(f'{name}: no methods, and Notes does not say "theory"')
        if "Causal_Claim" not in r:
            pass
        elif h["claim"] not in ("0", "1"):
            errors.append(f"{name}: Causal_Claim must be 0 or 1")
        elif (h["claim"] == "1") != (h["basis"] in BASES) or (h["claim"] == "0" and h["basis"]):
            errors.append(f"{name}: Causal_Basis must be stated, design or both when the claim is 1, and empty when 0")
        rows[r["Key"]] = (r, h)
    if errors:
        raise SystemExit("Please correct the hand sheet:\n  " + "\n  ".join(errors))
    return rows


def share(name, pairs, kappa=False):
    n = len(pairs)
    if not n:
        print(f"  {name:<14} nothing to compare")
        return
    k = sum(a == b for a, b in pairs)
    p, z = k / n, 1.96
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    line = f"  {name:<14} {k} of {n} ({p:.0%}), 95% interval {max(mid - half, 0):.0%} to {min(mid + half, 1):.0%}"
    if kappa:
        a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
        chance = sum(a[c] * b[c] for c in a) / n ** 2
        line += f", kappa {(p - chance) / (1 - chance):.2f}" if chance < 1 else ", kappa not defined (one code only)"
    print(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", required=True, help="pilot, held_out, ...")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--run", default="1")
    a = ap.parse_args()
    folder = OUT / a.prompt / a.model
    labels = promptbook_labels(a.prompt)
    hand = hand_codes(DATA / f"{a.sheet}_codes.csv", labels)
    model = {r["Key"]: r for r in read(folder / f"run_{a.run}.csv")}
    if not hand:
        raise SystemExit("No article is coded by hand yet.")
    missing = [k for k in hand if k not in model]
    if missing:
        raise SystemExit(f"The model has no answer yet for {len(missing)} of the coded articles: {', '.join(missing)}")

    causal = all("Causal_Claim" in r for r in (next(iter(hand.values()))[0], next(iter(model.values()))))
    theory = "Only_Theory" in next(iter(hand.values()))[0]
    pairs, rows, per = [], [], {m: Counter() for m in labels}
    for key, (r, h) in hand.items():
        m = codes(model[key])
        pairs.append((h, m))
        hs, ms = set(h["methods"]), set(m["methods"])
        for label in hs | ms:
            per[label]["both" if label in hs & ms else "hand" if label in hs else "model"] += 1
        differs = [name for name, wrong in (
            ("methods", hs != ms),
            ("type", h["type"] != m["type"] and h["type"] != "uncertain"),
            ("only theory", theory and h["theory"] != m["theory"]),
            ("causal claim", causal and h["claim"] != m["claim"]),
            ("causal basis", causal and h["claim"] == m["claim"] == "1" and h["basis"] != m["basis"])) if wrong]
        rows.append({"Order": r["Order"], "Key": key, "Title": r["Title"], "Differs": "; ".join(differs),
                     "Hand_Methods": "; ".join(h["methods"]), "Model_Methods": "; ".join(m["methods"]),
                     "Only_Hand": "; ".join(sorted(hs - ms)), "Only_Model": "; ".join(sorted(ms - hs)),
                     "Hand_Type": h["type"], "Model_Type": m["type"],
                     **({"Hand_Theory": h["theory"], "Model_Theory": m["theory"]} if theory else {}),
                     **({"Hand_Causal": f"{h['claim']} {h['basis']}".strip(),
                         "Model_Causal": f"{m['claim']} {m['basis']}".strip()} if causal else {}),
                     "Hand_Notes": r["Notes"], "Model_Note": model[key]["Note"], "Model_Flags": model[key]["Flags"],
                     "Method_Quotes": model[key]["Method_Quotes"],
                     **({"Causal_Quote": model[key]["Causal_Quote"]} if causal else {})})

    print(f"{len(rows)} articles coded by hand, compared with {a.model}, promptbook {a.prompt}, run {a.run}\n\nAgreement")
    share("all methods", [(set(h["methods"]), set(m["methods"])) for h, m in pairs])
    share("type", [(h["type"], m["type"]) for h, m in pairs if h["type"] != "uncertain"], kappa=True)
    if theory:
        share("only theory", [(h["theory"], m["theory"]) for h, m in pairs], kappa=True)
    if causal:
        share("causal claim", [(h["claim"], m["claim"]) for h, m in pairs], kappa=True)
        share("causal basis", [(h["basis"], m["basis"]) for h, m in pairs if h["claim"] == m["claim"] == "1"])
    share("(first method)", [(h["main"], m["main"]) for h, m in pairs])
    print(f"\n{'Method':<30}{'both':>6}{'only model':>12}{'only hand':>11}{'precision':>11}{'recall':>8}")
    for label, c in per.items():
        if c:
            found, true = c["both"] + c["model"], c["both"] + c["hand"]
            print(f"{label:<30}{c['both']:>6}{c['model']:>12}{c['hand']:>11}"
                  f"{f'{c['both'] / found:.0%}' if found else '-':>11}{f'{c['both'] / true:.0%}' if true else '-':>8}")
    path = folder / f"{a.sheet}_run_{a.run}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\n{sum(bool(r['Differs']) for r in rows)} articles differ, see {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")


if __name__ == "__main__":
    main()
