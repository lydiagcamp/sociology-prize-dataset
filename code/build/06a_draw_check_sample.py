"""Step 6a. Draw the random sample of cells for the hand check, and write the checklist.

Usage, from the project root, after step 5b:  python3 code/build/06a_draw_check_sample.py

The sample is 160 cells of data/articles.csv, drawn from every filled cell of the columns
in CHECKS: the prize, year and rank, the title, each author and each author's gender code,
the journal, the year published and the DOI. The other columns are copied from these (the
prize name, subfield, ASA, Prize_Type, Author_Count) or are notes. With 160 cells, finding
0 or 1 wrong cells is enough to say, with 95% confidence, that fewer than 3% of all these
cells are wrong.

The draw is fixed: each cell gets a number from a hash of SEED, the row's prize, year, rank
and title, and the column name, and the 160 cells with the smallest numbers are drawn.
Anyone who runs this on the same articles.csv gets the same 160 cells, with any version of
Python.

Reads
  data/articles.csv                      the final table (step 5b)
  data/awards.csv                        the order of the prizes
  data/02_apply_rules/winner_list.csv    what each prize page says about each row
  data/01_winner_pages/*/*/manifest.csv  the web address of each saved prize page
  data/05_gender/gender_codes.csv        where each author's gender code came from

Writes
  data/06_random_check/checklist.csv    one row per drawn cell: what to check, the links, and
                                        empty columns for the answer (OK: yes or no; Notes:
                                        what is right, when it is wrong)
  data/06_random_check/checklist.html   the same cells, to read in a browser: clickable links,
                                        the text of the prize page, and the source of a gender code

The script stops instead of writing over a checklist that already has answers in it.
"""

import csv
import hashlib
import html
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/06_random_check"
SEED = "2026-12-20"
SIZE = 160
SLOTS = range(1, 10)
ANSWERS = ["OK", "Notes"]
CHECKS = {  # column -> what to check, and on which page
    "Award_ID": ("The article is listed on this prize's page", "prize"),
    "Year_Won": ("The prize page gives this year for the article", "prize"),
    "Prize_Rank": ("The prize page gives this rank (winner, honorable mention, runner-up)", "prize"),
    "Title": ("The title matches the article's page, word for word (style of capitals aside)", "article"),
    "Author": ("The article's page has this author, at this place in the list, spelled this way", "article"),
    "Gender": ("The code matches its source", "gender"),
    "Journal": ("The article was published in this journal", "article"),
    "Year_Published": ("This is the earliest year the article's page gives (online or in print, R10)", "article"),
    "DOI": ("The DOI opens this article", "article"),
}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def page_entries(articles):
    """The winner_list entry of each row of articles.csv. Step 3b builds one row per entry
    and sorts them by prize and year (a stable sort), so sorting the entries the same way
    lines them up with the rows."""
    order = {a["Award_ID"]: i for i, a in enumerate(read(ROOT / "data/awards.csv"))}
    entries = sorted(read(ROOT / "data/02_apply_rules/winner_list.csv"),
                     key=lambda e: (order[e["Award_ID"]], -int(e["Year_Won"])))
    for row, e in zip(articles, entries, strict=True):
        if (row["Award_ID"], row["Year_Won"], row["Prize_Rank"]) != (e["Award_ID"], e["Year_Won"], e["Rank"]):
            sys.exit(f"articles.csv and winner_list.csv do not line up at {row['Award_ID']} {row['Year_Won']}")
    return entries


def saved_pages():
    """File name -> (web address, saved copy)."""
    pages = {}
    for manifest in sorted(ROOT.glob("data/01_winner_pages/*/*/manifest.csv")):
        for m in read(manifest):
            pages[m["File"]] = (m["URL"], manifest.parent / m["File"])
    return pages


def page_text(path, cache={}):
    """The words of a saved page, with the tags taken out, in lower case."""
    if path not in cache:
        raw = re.sub(r"<(script|style)\b.*?</\1>", " ", path.read_text(encoding="utf-8", errors="replace"),
                     flags=re.S | re.I)
        cache[path] = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", raw)).split()).lower()
    return cache[path]


def jump_text(entry, saved):
    """A few words of the entry that appear exactly once on the saved page, so the link
    scrolls to them (a text fragment, #:~:text=, which Safari, Chrome and Edge follow).
    First the start of the title, then any five words in a row of the page's text.
    Empty if none are found."""
    text = page_text(saved)
    tries = [entry["Title"].split()[:n] for n in (6, 5, 4)]
    raw = entry["Raw_Text"].split()
    tries += [raw[k:k + 5] for k in range(len(raw) - 4)]
    for words in tries:
        if len(words) >= 3 and text.count(" ".join(words).lower()) == 1:
            return " ".join(words)
    return ""


def cells(articles):
    """Every filled cell to check, as (row index, column), in the draw's order."""
    out = []
    for i, row in enumerate(articles):
        columns = ["Award_ID", "Year_Won", "Prize_Rank", "Title"]
        columns += [c for s in SLOTS for c in (f"Author_{s}", f"Author_{s}_Gender")]
        columns += ["Journal", "Year_Published", "DOI"]
        out += [(i, c) for c in columns if row[c]]
    def number(cell):
        row = articles[cell[0]]
        key = "|".join([SEED, row["Award_ID"], row["Year_Won"], row["Prize_Rank"], row["Title"], cell[1]])
        return hashlib.sha256(key.encode("utf-8")).hexdigest()
    return out, sorted(sorted(out, key=number)[:SIZE])


def kind(column):
    if column.endswith("_Gender"):
        return "Gender"
    return "Author" if column.startswith("Author_") else column


def evidence(name, code):
    """What the gender code rests on, and a link to check it."""
    if not code:
        return "no code (more than nine authors, R12)", ""
    if code["Code_From"] == "hand":
        source = code["Hand_Source"]
        if source.startswith("http"):
            return "hand code; source: page linked", source
        search = "https://www.google.com/search?q=" + quote(f'"{name}" sociology')
        return f"hand code; source: {source or 'not recorded'}", search
    return (f"genderize.io: {code['Genderize_Answer']}, probability {code['Probability']}, "
            f"{code['Count']} people with the name {code['First_Name']}"), ""


def main():
    articles = read(ROOT / "data/articles.csv")
    entries = page_entries(articles)
    pages = saved_pages()
    codes = {c["Author"]: c for c in read(ROOT / "data/05_gender/gender_codes.csv")}

    checklist = OUT / "checklist.csv"
    if checklist.exists() and any(r.get(a, "").strip() for r in read(checklist) for a in ANSWERS):
        sys.exit(f"{checklist.relative_to(ROOT)} already has answers in it; nothing was written")

    every, drawn = cells(articles)
    rows, cards, e = [], [], html.escape
    for n, (i, column) in enumerate(drawn, 1):
        row, entry = articles[i], entries[i]
        task, where = CHECKS[kind(column)]
        url, saved = pages[entry["Page_File"]]
        jump = jump_text(entry, saved)
        prize_link = url + ("#:~:text=" + quote(jump, safe="") if jump else "")
        article_link = ("https://doi.org/" + row["DOI"] if row["DOI"] else
                        "https://scholar.google.com/scholar?q=" + quote(f'"{row["Title"]}"'))
        value, source, link = row[column], "", {"prize": prize_link, "article": article_link}.get(where, "")
        if where == "gender":
            name = row[column.removesuffix("_Gender")]
            source, link = evidence(name, codes[name])
            value = f"{name}: {row[column]}"
        elif kind(column) == "Author":
            value = f"{column.removeprefix('Author_')} of {row['Author_Count']}: {row[column]}"

        rows.append({"Check_ID": f"C{n:03d}", "Row": i + 1, "Column": column, "Value": value, "Check": task,
                     "Link": link, "Gender_Source": source, "Title": row["Title"],
                     "Saved_Page": saved.relative_to(ROOT).as_posix()} | dict.fromkeys(ANSWERS, ""))

        links = [(prize_link, "Prize page" + ("" if jump else " (find the entry yourself)")),
                 (article_link, "Article (DOI)" if row["DOI"] else "Search Google Scholar (no DOI)")]
        if where == "gender" and link:
            links.insert(0, (link, "Open the source" if "google" not in link else "Search for a page with a pronoun"))
        cards.append(f"""<section id="C{n:03d}">
<h2>C{n:03d} <span>row {i + 1}, column {e(column)}</span></h2>
<p class="value">{e(value)}</p>
<p class="task"><b>Check:</b> {e(task)}.{f" <b>Source:</b> {e(source)}." if source else ""}</p>
<p class="links">{"".join(f'<a href="{e(u)}" target="_blank">{e(t)}</a>' for u, t in links)}</p>
<p class="context">{e(row["Title"])} · {e(row["Award_Name"])}, {e(row["Year_Won"])} · {e(row["Journal"])}, {e(row["Year_Published"])}</p>
<p class="raw"><b>What the prize page says:</b> {e(entry["Raw_Text"])}</p>
</section>""")

    OUT.mkdir(parents=True, exist_ok=True)
    with open(checklist, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "checklist.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Random check: {SIZE} cells</title>
<style>
body {{ font: 15px/1.45 -apple-system, Helvetica, sans-serif; max-width: 52em; margin: 2em auto; padding: 0 1em; color: #222; }}
section {{ border-top: 1px solid #ccc; padding: 1em 0 1.2em; }}
h2 {{ font-size: 1.05em; margin: 0; }} h2 span {{ font-weight: normal; color: #777; font-size: .9em; }}
.value {{ font-size: 1.2em; font-weight: 600; margin: .4em 0; }}
.links a {{ margin-right: 1.2em; }} .context {{ color: #666; font-size: .9em; }}
.raw {{ background: #f5f5f2; padding: .6em .8em; font-size: .9em; }}
</style></head><body>
<h1>Random check: {SIZE} cells of articles.csv</h1>
<p>Drawn by code/build/06a_draw_check_sample.py with seed {SEED}, from the {len(every):,} cells that can be checked.
For each cell, write yes or no in the OK column of checklist.csv; when it is wrong, say what is right in Notes.</p>
{"".join(cards)}
</body></html>
""", encoding="utf-8")
    counts = Counter(kind(c) for _, c in drawn)
    print(f"{len(rows)} of {len(every):,} cells drawn (seed {SEED}): " + ", ".join(f"{k} {v}" for k, v in counts.most_common()))
    print("-> data/06_random_check/checklist.csv and checklist.html")


if __name__ == "__main__":
    main()
