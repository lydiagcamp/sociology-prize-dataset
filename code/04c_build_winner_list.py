"""Step 4c. Build the list of prize-winning articles from the web pages and the decision log.

Usage, from the project root:  python3 code/04c_build_winner_list.py YYYY-MM-DD
Run 03c and 03d first. Reads their two extracted_winners.csv files and
data/04_apply_rules/decisions.csv. articles.csv is read only at the end, to
report how the new list compares with it; it is never changed.

  1. Automatic rule: keep entries that name an article (types article,
     article_unquoted and title_only). Books, chapters, years without an award
     and entries that name only a person are left out.
  2. Decision log: each exclude, add or correct row is then applied. A decision
     points to its page entry with Entry_Text, some words that occur in exactly
     one entry of that award. The script stops if it finds none or several.

Writes to data/04_apply_rules/comparison_<date>/:
  winner_list.csv       one row per prize-winning article, as printed on the page
                        plus the decisions; Decision_IDs names those applied
  left_out.csv          every page entry not used, and why
  list_vs_articles.csv  rows found only in the new list or only in articles.csv,
                        and rows whose prize year or rank differ
"""
import csv
import importlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

compare = importlib.import_module("04a_compare_asa_winners")

KEEP = {"article", "article_unquoted", "title_only"}
WHY_OUT = {"book": "book", "chapter": "book chapter", "no_award": "no award given that year",
           "no_title": "page names no article title"}
FIELDS = ["Award_ID", "Year_Won", "Rank", "Authors", "Title", "Journal", "Year_Published", "Type",
          "Decision_IDs", "Page_File", "Raw_Text"]


def apply(decisions, entries):
    """Apply the decisions in place; returns {id of entry: reason it is left out}."""
    out = {id(e): WHY_OUT[e["Type"]] for e in entries if e["Type"] not in KEEP}
    for d in decisions:
        if d["Action"] not in ("exclude", "add", "correct"):
            continue  # rules and whole-prize decisions are applied in steps 1 and 2
        if d["Action"] == "add" and not d["Entry_Text"]:
            entries.append(dict.fromkeys(FIELDS, "") | {
                "Award_ID": d["Award_ID"], "Year_Won": d["Year_Won"], "Rank": d["Rank"], "Title": d["Title"],
                "Authors": d["Authors"], "Type": "from_decision_log", "Decision_IDs": d["Decision_ID"]})
            continue
        found = [e for e in entries if e["Award_ID"] == d["Award_ID"] and d["Entry_Text"] in e["Raw_Text"]]
        if len(found) != 1:
            raise SystemExit(f"{d['Decision_ID']}: {len(found)} page entries contain: {d['Entry_Text']}")
        e = found[0]
        e["Decision_IDs"] = "; ".join(filter(None, [e.get("Decision_IDs", ""), d["Decision_ID"]]))
        if d["Action"] == "exclude":
            out[id(e)] = f"{d['Decision_ID']}: {d['Reason']}"
        else:
            if d["Action"] == "add":
                out.pop(id(e), None)
            for field in ("Year_Won", "Rank", "Authors", "Title"):
                if d[field]:
                    e[field] = d[field]
    return out


def main():
    date = sys.argv[1]
    folder = Path("data/04_apply_rules") / f"comparison_{date}"
    folder.mkdir(parents=True, exist_ok=True)
    entries = [e for part in ("asa", "european")
               for e in compare.read(Path("data/03_winner_pages") / part / date / "extracted_winners.csv")]
    for e in entries:
        e["Page_File"] = e["File"]
    out = apply(compare.read("data/04_apply_rules/decisions.csv"), entries)
    kept = [e for e in entries if id(e) not in out]
    blank = [e["Raw_Text"][:90] for e in kept if not e["Title"] and e["Type"] != "article_unquoted" or not e["Year_Won"]]
    if blank:
        raise SystemExit("Needs a decision (no title or prize year):\n" + "\n".join(blank))

    def write(name, fields, rows):
        with open(folder / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    write("winner_list.csv", FIELDS, kept)
    write("left_out.csv", ["Award_ID", "Year_Won", "Reason", "Page_File", "Raw_Text"],
          [e | {"Reason": out[id(e)]} for e in entries if id(e) in out])

    new, old, rows = defaultdict(list), defaultdict(list), []
    for e in kept:
        new[e["Award_ID"]].append(e)
    for a in compare.read("data/articles.csv"):
        old[a["Award_ID"]].append(a)
    same = 0
    for award in sorted(new.keys() | old.keys()):
        N, O = new[award], old[award]
        pairs = compare.pair(N, O)
        for i, j, _ in pairs:
            diffs = [f"{f}: list {N[i][f]}, articles.csv {O[j][g]}"
                     for f, g in (("Year_Won", "Year_Won"), ("Rank", "Prize_Rank")) if N[i][f] != O[j][g]]
            same += not diffs
            if diffs:
                rows.append([award, O[j]["Year_Won"], "differs", O[j]["Title"], "; ".join(diffs)])
        for i in set(range(len(N))) - {p[0] for p in pairs}:
            rows.append([award, N[i]["Year_Won"], "only in new list", N[i]["Title"] or N[i]["Citation"], ""])
        for j in set(range(len(O))) - {p[1] for p in pairs}:
            rows.append([award, O[j]["Year_Won"], "only in articles.csv", O[j]["Title"], ""])
    header = ["Award_ID", "Year_Won", "Status", "Title", "Detail"]
    write("list_vs_articles.csv", header, [dict(zip(header, r)) for r in rows])

    print(f"{len(entries)} entries -> {len(kept)} prize-winning articles; {len(out)} left out")
    print("used a logged decision:", sum(bool(e.get("Decision_IDs")) for e in kept))
    print(f"same award, year and rank as articles.csv: {same}; other rows:", dict(Counter(r[2] for r in rows)))


if __name__ == "__main__":
    main()
