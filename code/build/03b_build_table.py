"""Step 3b. Build the articles table from nothing but the winner list, the list of prizes
and the publisher records. Does not read or change data/articles.csv.

Usage, from the project root:  python3 code/build/03b_build_table.py

One row per entry of the winner list (step 2). The prize columns come from
data/awards.csv. Year, rank and the article come from the winner list, and the article's
details from the publisher record found in step 3a:
  Title           the publisher's. The prize page's if there is no record, if the record
                  lacks the subtitle, or if the record is all in capitals. If the page gives
                  the subtitle without a colon, the colon is added. Words the record runs
                  together are split where the prize page has spaces
  Authors         the publisher's. The prize page's if there is no record, or if the
                  record gives only the initial of a first name. A suffix on the prize page
                  (Jr., III) is kept, because publisher records often leave it out
  Journal         the publisher's, or the prize page's if there is no record
  Year_Published  the earliest date in the record (R10), or the prize page's
  Notes           short notes: the step-2 decisions used, a DOI chosen by hand, a record
                  accepted although one detail differs, and a journal or year that the
                  prize page lacks or gives differently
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
match = importlib.import_module("03a_find_dois")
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
    pub = split_run_together(pub, pages)
    key = match.title_key(pub)
    for page in sorted(pages, key=len, reverse=True):
        longer = match.title_key(page).startswith(key + " ") and ":" not in pub
        if longer and ":" in page or in_capitals(pub) and match.title_key(page) == key:
            return page
        words = page.split()
        n = next((n for n in range(1, len(words)) if match.title_key(" ".join(words[:n])) == key), 0)
        if longer and n and len(words) - n >= 3:  # the page gives the subtitle without a colon
            return f"{pub}: {' '.join(words[n:])}"
    return pub


def split_run_together(pub, pages):
    """'a digital test ofGabrielTardes' monads' -> 'of Gabriel Tardes'', where a prize page has the spaces."""
    page_words = [w for page in pages for w in page.split()]
    out = []
    for word in pub.split(" "):
        for i in range(len(page_words) if re.search("[a-z][A-Z]", word) else 0):
            for j in range(i + 2, min(i + 5, len(page_words)) + 1):
                if "".join(page_words[i:j]).lower() == word.lower():
                    parts, at = [], 0
                    for w in page_words[i:j]:
                        parts.append(word[at:at + len(w)])
                        at += len(w)
                    word = " ".join(parts)
                    break
            else:
                continue
            break
        out.append(word)
    return " ".join(out)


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


def notes(entry, found, row, decisions, doi_reasons):
    """Short notes on what did not come straight from the prize page and the publisher record."""
    out = [f"{d}: {decisions[d]['Decision']} ({decisions[d]['Reason'].rstrip('.')})" for d in names_in(entry["Decision_IDs"])]
    if found["Match_Source"] == "decision":
        reason = doi_reasons[found["Title_Key"]]
        out.append(f"DOI chosen by hand: {reason}" if found["DOI"] else reason if reason.startswith("No DOI") else f"No DOI: {reason}")
    elif found["Why"]:
        out.append(f"Publisher record accepted: {found['Why']}")
    if not entry["Journal"] and row["Journal"]:
        out.append("Journal from the publisher record; the prize page names none")
    if not entry["Year_Published"] and row["Year_Published"]:
        out.append("Year_Published from the publisher record; the prize page gives none")
    elif row["Year_Published"] != entry["Year_Published"]:
        out.append(f"Year_Published is the earliest publisher date (R10); the prize page says {entry['Year_Published']}")
    if row["Author_Count"] > len(SLOTS):
        out.append(f"{row['Author_Count']} authors: the first {len(SLOTS)} are listed, and the article is left out of the gender analysis (R12)")
    return ". ".join(out) + "." if out else ""


def main():
    winners = read(match.ROOT / "data/02_apply_rules/winner_list.csv")
    awards = {a["Award_ID"]: a for a in read(match.ROOT / "data/awards.csv")}
    found = {r["Title_Key"]: r for r in read(match.MATCHES)}
    decisions = {d["Decision_ID"]: d for d in read(match.ROOT / "data/02_apply_rules/decisions.csv")}
    doi_reasons = {d["Title_Key"]: d["Reason"] for d in read(match.DECISIONS)}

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
        row["Notes"] = notes(e, m, row, decisions, doi_reasons)
        rows.append(row)

    order = {a: i for i, a in enumerate(awards)}
    rows.sort(key=lambda r: (order[r["Award_ID"]], -int(r["Year_Won"])))
    write(OUT / "articles_built.csv", COLUMNS, rows)
    print(f"{len(rows)} rows, {len({r['DOI'] or match.title_key(r['Title']) for r in rows})} different articles "
          "-> data/03_metadata/articles_built.csv")


if __name__ == "__main__":
    main()
