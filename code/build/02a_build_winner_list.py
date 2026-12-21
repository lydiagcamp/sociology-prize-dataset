"""Step 2. Build the list of prize-winning articles from the page entries and the decision log.

Usage, from the project root:  python3 code/build/02a_build_winner_list.py
Run 01c and 01d first. Reads data/01_winner_pages/extracted_asa.csv,
extracted_european.csv and data/02_apply_rules/decisions.csv.

  1. Automatic rule: keep entries that name an article (types article,
     article_unquoted and title_only). Books, chapters, years without an award
     and entries that name only a person are left out.
  2. Decision log: each exclude, add or correct row is then applied. A decision
     points to its page entry with Entry_Text, some words that occur in exactly
     one entry of that award. The script stops if it finds none or several.

Writes to data/02_apply_rules/:
  winner_list.csv  one row per prize-winning article, as printed on the page
                   plus the decisions; Decision_IDs names those applied
  left_out.csv     every page entry not used, and why
"""
import csv
from pathlib import Path

PAGES = Path("data/01_winner_pages")
OUT = Path("data/02_apply_rules")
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
            continue  # rules and whole-prize decisions are applied in step 0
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


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    entries = read(PAGES / "extracted_asa.csv") + read(PAGES / "extracted_european.csv")
    for e in entries:
        e["Page_File"] = e["File"]
    out = apply(read(OUT / "decisions.csv"), entries)
    kept = [e for e in entries if id(e) not in out]
    blank = [e["Raw_Text"][:90] for e in kept if not e["Title"] and e["Type"] != "article_unquoted" or not e["Year_Won"]]
    if blank:
        raise SystemExit("Needs a decision (no title or prize year):\n" + "\n".join(blank))

    def write(name, fields, rows):
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    write("winner_list.csv", FIELDS, kept)
    write("left_out.csv", ["Award_ID", "Year_Won", "Reason", "Page_File", "Raw_Text"],
          [e | {"Reason": out[id(e)]} for e in entries if id(e) in out])
    print(f"{len(entries)} entries -> {len(kept)} prize-winning articles; {len(out)} left out")
    print("used a logged decision:", sum(bool(e.get("Decision_IDs")) for e in kept))


if __name__ == "__main__":
    main()
