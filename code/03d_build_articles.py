"""Step 3d. Build the proposed new articles table. Does not change data/articles.csv.

Usage, from the project root:  python3 code/03d_build_articles.py YYYY-MM-DD
Combines the winner list (step 2c), the publisher details (step 3a) and the current
data/articles.csv, whose hand-checked titles, names and gender codes are kept.
  - an entry already in articles.csv keeps its row; only Prize_Rank, DOI and
    Year_Published are updated (decisions R08 to R10)
  - a new entry for an article already in the table copies that article's details
  - a row that is not in the winner list is removed (decision R13)
  - any other new entry is filled from the publisher record, or from the prize page
    if there is no record
Gender is filled only for authors who already have a code; the rest wait for step 4.

Writes in data/03_metadata/:
  articles_proposed.csv   the proposed table, same columns as articles.csv
  articles_changes.csv    every row added, changed or removed
"""
import csv
import importlib
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

compare = importlib.import_module("02a_compare_asa_winners")
match = importlib.import_module("03a_match_articles")
OUT = Path("data/03_metadata")
SLOTS = range(1, 10)
# Typing faults in the publisher record where the prize page has a fault too
TITLE_FIXES = {"dead of Helmand1": "dead of Helmand", "ofGabrielTardes": "of Gabriel Tardes"}
PER_ARTICLE = ["Title", "Year_Published", "Journal", "DOI", "Author_Count", "Primary_Method"] + \
              [f"Author_{n}{end}" for n in SLOTS for end in ("", "_Gender")]


def plain(text):
    """One style of hyphen, apostrophe and quotation mark."""
    return text.translate(str.maketrans("\u2010\u2011\u2019\u2018\u201c\u201d", "--''\"\""))


def journal_key(name):
    return match.title_key(name).removeprefix("the ")


def journal_name(name, known):
    """Use the spelling already in articles.csv, so that each journal has one name."""
    k = journal_key(name)
    if k in known:
        return known[k]
    for part in (name.split(" / ")[0], name.split(":")[0]):  # "Socius: Sociological Research..."
        if part != name and journal_key(part) in known:
            return known[journal_key(part)]
    return name


def new_title(m):
    """The publisher's title, unless it lacks the subtitle, is partly in capitals, or has
    missing spaces or a footnote number at the end."""
    page, pub = m["Title"], m["Pub_Title"]
    for wrong, right in TITLE_FIXES.items():
        pub = pub.replace(wrong, right)
    if not pub:
        return plain(page)
    capitals = pub.split(":")[0].isupper()
    shorter = match.title_key(page).startswith(match.title_key(pub)) and len(page) > len(pub)
    a, b = match.title_key(page), match.title_key(pub)
    faulty = a != b and a.replace(" ", "") == re.sub(r"\d$", "", b).replace(" ", "")
    return plain(page if capitals or shorter or faulty else pub)


def main():
    folder = Path("data/02_apply_rules") / f"comparison_{sys.argv[1]}"
    current = compare.read("data/articles.csv")
    fields = list(current[0])
    awards = {a["Award_ID"]: a for a in compare.read("data/awards.csv")}
    found = {r["Title_Key"]: r for r in compare.read(OUT / "winner_matches.csv")}
    left_out = [r for r in compare.read(folder / "left_out.csv")]

    new, old = defaultdict(list), defaultdict(list)
    for e in compare.read(folder / "winner_list.csv"):
        new[e["Award_ID"]].append(e | {"Citation": e["Raw_Text"]})
    for a in current:
        old[a["Award_ID"]].append(a)

    changes, row_of, unpaired = [], {}, []
    for award in new:
        pairs = {i: j for i, j, _ in compare.pair(new[award], old[award])}
        for i, e in enumerate(new[award]):
            if i in pairs:
                row_of[id(old[award][pairs[i]])] = e
            else:
                unpaired.append(e)

    def note(what, row, detail=""):
        changes.append([what, row["Award_ID"], row["Year_Won"], row["Title"], detail])

    # Rows already in the table
    rows, details, by_title = [], {}, {}
    for a in current:
        e = row_of.get(id(a))
        if e is None:
            out = next((x for x in left_out if x["Award_ID"] == a["Award_ID"] and x["Year_Won"] == a["Year_Won"]
                        and match.title_key(a["Title"]) in match.title_key(x["Raw_Text"])), None)
            note("removed", a, out["Reason"] if out else "not in the winner list: no saved page or decision names it (R13)")
            continue
        m, row = found[match.entry_key(e)], dict(a)
        updates = {"Prize_Rank": e["Rank"], "DOI": m["DOI"], "Year_Published": str(m["Pub_Year"])}
        for field, value in updates.items():
            if value and value.lower() != a[field].lower():
                row[field] = value
                note("changed", a, f"{field}: {a[field] or '(blank)'} -> {value}")
        if row["Prize_Rank"] != a["Prize_Rank"] and a["Prize_Type"] == a["Prize_Rank"]:
            row["Prize_Type"] = row["Prize_Rank"]
        rows.append(row)
        details.setdefault(m["DOI"] or m["Title_Key"], row)
        by_title.setdefault(match.title_key(row["Title"]), row)

    known_journals = {journal_key(a["Journal"]): a["Journal"] for a in current if a["Journal"]}
    codes, spellings = defaultdict(Counter), defaultdict(Counter)
    for a in current:
        for n in SLOTS:
            if a[f"Author_{n}"]:
                spellings[match.title_key(a[f"Author_{n}"])][a[f"Author_{n}"]] += 1
            if a[f"Author_{n}"] and a[f"Author_{n}_Gender"]:
                codes[match.title_key(a[f"Author_{n}"])][a[f"Author_{n}_Gender"]] += 1

    # New rows
    for e in unpaired:
        m, award = found[match.entry_key(e)], awards[e["Award_ID"]]
        row = dict.fromkeys(fields, "") | {
            "Award_ID": e["Award_ID"], "Award_Name": award["Award_Name"], "Subfield": award["Subfield"],
            "ASA": award["ASA"], "Source_Award_Page": award["Source_URL"], "Year_Won": e["Year_Won"],
            "Prize_Type": e["Rank"], "Prize_Rank": e["Rank"]}
        same = details.get(m["DOI"] or m["Title_Key"]) or by_title.get(m["Title_Key"])
        if same:
            row |= {f: same[f] for f in PER_ARTICLE}
        else:
            names = [plain(n.strip()) for n in (m["Pub_Authors"] or m["Authors"]).split(";") if n.strip()]
            row |= {"Title": new_title(m), "DOI": m["DOI"], "Author_Count": len(names),
                    "Year_Published": m["Pub_Year"] or m["Year_Published"],
                    "Journal": journal_name(m["Pub_Journal"] or m["Journal"], known_journals)}
            for n, name in zip(SLOTS, names):
                # Same name but for accents or full stops: use the spelling already in the table
                known = spellings.get(match.title_key(name))
                row[f"Author_{n}"] = known.most_common(1)[0][0] if known else name
                code = codes.get(match.title_key(name), {})
                row[f"Author_{n}_Gender"] = next(iter(code)) if len(code) == 1 else ""
            if len(names) > len(SLOTS):
                row["Notes"] = f"{len(names)} authors; only the first {len(SLOTS)} are listed"
            details[m["DOI"] or m["Title_Key"]] = row
        note("added", row, "article already in the table for another prize" if same else "new article")
        last = max((i for i, r in enumerate(rows) if r["Award_ID"] == row["Award_ID"]), default=len(rows) - 1)
        rows.insert(last + 1, row)

    no_code = {r[f"Author_{n}"] for r in rows if int(r["Author_Count"]) <= len(SLOTS)  # R12
               for n in SLOTS if r[f"Author_{n}"] and not r[f"Author_{n}_Gender"]}
    with open(OUT / "articles_proposed.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    with open(OUT / "articles_changes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Change", "Award_ID", "Year_Won", "Title", "Detail"])
        w.writerows(sorted(changes))
    print(f"articles.csv: {len(current)} rows; proposed: {len(rows)} rows, "
          f"{len({r['DOI'].lower() or match.title_key(r['Title']) for r in rows})} different articles")
    print(dict(Counter(c[0] for c in changes)), "|", len(no_code), "authors still need a gender code")


if __name__ == "__main__":
    main()
