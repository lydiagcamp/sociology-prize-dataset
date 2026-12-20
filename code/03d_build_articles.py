"""Step 3d. Build the articles table from nothing but the winner list, the list of prizes
and the publisher records. Does not read or change data/articles.csv.

Usage, from the project root:  python3 code/03d_build_articles.py YYYY-MM-DD

One row per entry of the winner list (step 2c). The prize columns come from
data/awards.csv. Year, rank and the article come from the winner list, and the article's
details from the publisher record found in step 3a:
  Title           the publisher's. The prize page's if there is no record, if the record
                  lacks the subtitle, or if the record is all in capitals
  Authors         the publisher's. The prize page's if there is no record, or if the
                  record gives only the initial of a first name. A suffix on the prize page
                  (Jr., III) is kept, because publisher records often leave it out
  Journal         the publisher's, or the prize page's if there is no record
  Year_Published  the earliest date in the record (R10), or the prize page's
Rows for the same article (same DOI) get the same details. Nothing is respelled here:
that is step 4. Gender is blank until step 5.

Writes data/03_metadata/articles_built.csv, with the columns of articles.csv.
"""
import csv
import importlib
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
match = importlib.import_module("03a_match_articles")
OUT = match.OUT_DIR
SLOTS = range(1, 10)
COLUMNS = ["Award_ID", "Award_Name", "Subfield", "Title"] + \
          [f"Author_{n}{end}" for n in SLOTS for end in ("", "_Gender")] + \
          ["Year_Won", "Year_Published", "Journal", "DOI", "Prize_Type", "Prize_Rank", "Author_Count",
           "Primary_Method", "Source_Award_Page", "Notes", "ASA"]


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(path, columns, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, columns)
        w.writeheader()
        w.writerows(rows)


def names_in(text):
    return [n.strip() for n in text.split(";") if n.strip()]


def in_capitals(title):
    """True if the title, or the part before the colon, is all in capitals."""
    first = title.split(":")[0]
    return first.isupper() and len(first.split()) > 1


def choose_title(records):
    """One title for an article, from its publisher record and the prize pages that name it."""
    pub = records[0]["Pub_Title"]
    pages = [m["Title"] for m in records]
    if not pub:
        return max(pages, key=len)
    key = match.title_key(pub)
    for page in sorted(pages, key=len, reverse=True):
        longer = match.title_key(page).startswith(key + " ") and ":" in page and ":" not in pub
        if longer or in_capitals(pub) and match.title_key(page) == key:
            return page
    return pub


def only_initial(name):
    return len(re.sub(r"[^a-z]", "", match.ascii_lower(name.split()[0]))) < 2


def choose_authors(records):
    pages = [names_in(m["Authors"]) for m in records]
    pub = names_in(records[0]["Pub_Authors"])
    if not pub:
        return max(pages, key=len)
    chosen = []
    for name in pub:
        full = [p for page in pages for p in page
                if match.surname(p) == match.surname(name) and not only_initial(p)
                and match.ascii_lower(p)[0] == match.ascii_lower(name)[0]]
        name = max(full, key=len) if only_initial(name) and full else name
        suffix = {m.group(1) for page in pages for p in page if match.surname(p) == match.surname(name)
                  and match.ascii_lower(p)[0] == match.ascii_lower(name)[0]
                  for m in [re.search(r",? (Jr\.?|Sr\.?|II|III|IV)$", p)] if m}
        if len(suffix) == 1 and not re.search(r" (Jr|Sr|II|III|IV)\.?$", name):
            name += " " + suffix.pop().rstrip(".").replace("Jr", "Jr.").replace("Sr", "Sr.")
        chosen.append(name)
    return chosen


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 code/03d_build_articles.py YYYY-MM-DD")
    winners = read(match.ROOT / "data/02_apply_rules" / f"comparison_{sys.argv[1]}" / "winner_list.csv")
    awards = {a["Award_ID"]: a for a in read(match.ROOT / "data/awards.csv")}
    found = {r["Title_Key"]: r for r in read(match.MATCHES)}

    groups = defaultdict(list)  # the records of each article
    for m in found.values():
        groups[m["DOI"] or m["Title_Key"]].append(m)

    rows = []
    for e in winners:
        m, award = found[match.entry_key(e)], awards[e["Award_ID"]]
        records = sorted(groups[m["DOI"] or m["Title_Key"]], key=lambda r: (not r["Pub_Title"], r["Title_Key"]))
        first, names = records[0], choose_authors(records)
        row = dict.fromkeys(COLUMNS, "") | {
            "Award_ID": e["Award_ID"], "Award_Name": award["Award_Name"], "Subfield": award["Subfield"],
            "ASA": award["ASA"], "Source_Award_Page": award["Source_URL"], "Year_Won": e["Year_Won"],
            "Prize_Type": e["Rank"], "Prize_Rank": e["Rank"], "Title": choose_title(records), "DOI": m["DOI"],
            "Year_Published": first["Pub_Year"] or first["Year_Published"],
            "Journal": first["Pub_Journal"] or first["Journal"], "Author_Count": len(names)}
        row |= {f"Author_{n}": name for n, name in zip(SLOTS, names)}
        rows.append(row)

    order = {a: i for i, a in enumerate(awards)}
    rows.sort(key=lambda r: (order[r["Award_ID"]], -int(r["Year_Won"])))
    write(OUT / "articles_built.csv", COLUMNS, rows)
    print(f"{len(rows)} rows, {len({r['DOI'] or match.title_key(r['Title']) for r in rows})} different articles "
          "-> data/03_metadata/articles_built.csv")


if __name__ == "__main__":
    main()
