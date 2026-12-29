"""Step 5c. Add the institution each author gave when the article was published.

Usage, from the project root, after step 5b:  python3 code/build/05c_add_institutions.py

OpenAlex (openalex.org) records, for each article, the affiliation printed with each author, and
matches it to an institution with a standard name. This script looks up every article by its DOI
and adds Author_1_Institution ... Author_9_Institution to data/articles.csv.

  - Several institutions for one author are all kept, in the order of OpenAlex, separated by "; ".
  - An author is matched to an OpenAlex author of the same article by name, not only by place in
    the list. Matched_By says how: the same name; the same surname and first initial; one surname
    inside the other name ("Garcia" and "Garcia Lopez"); or the same first name at the same place,
    in an article with the same number of authors (a changed surname).
  - Where OpenAlex has no institution, the one in data/05_institutions/filled_gaps.csv is used. That
    file was filled in by reading the articles; each row gives the source and the words that show it.
    A row without an institution is an independent author. A row for an author who is not in the
    table, or who has an institution in OpenAlex, stops the script.
  - Where OpenAlex is wrong or too vague, data/05_institutions/corrections.csv replaces it. The script
    stops if OpenAlex no longer says what the row corrects (OpenAlex_Says).

Every answer is saved in data/05_institutions/openalex_answers_2026-12-28.jsonl.gz, with only the
fields used here and without e-mail addresses. With that file the script needs no internet and gives
the same result. To ask OpenAlex again, change the date in ANSWERS; the answers may then differ.

Reads   data/articles.csv, data/05_institutions/filled_gaps.csv, data/05_institutions/corrections.csv
Writes  data/05_institutions/institutions.csv   one row per article and author, with Source
                                                (OpenAlex, or that of the two files) and Status, what OpenAlex has:
            found                    an institution was found
            no institution matched   OpenAlex has the printed affiliation, but no standard institution for it
            no affiliation           OpenAlex has the author, but no affiliation
            author not matched       no OpenAlex author of the article has this name
            not in OpenAlex          OpenAlex does not have the DOI
            no DOI                   the article has no DOI, so it was not looked up
        data/articles.csv                       with the new columns, each after the author's gender
"""

import csv
import gzip
import importlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
dois = importlib.import_module("03a_find_dois")
ROOT = Path(__file__).resolve().parents[2]
ARTICLES, OUT = ROOT / "data/articles.csv", ROOT / "data/05_institutions"
FILLED, CORRECTIONS = OUT / "filled_gaps.csv", OUT / "corrections.csv"
ANSWERS = OUT / "openalex_answers_2026-12-28.jsonl.gz"
SLOTS = range(1, 10)
EMAIL = re.compile(r"\S+@\S+")


def slim(work):
    """Only the parts of an answer that are used."""
    return {"id": work["id"], "title": work.get("title"), "authors": [
        {"name": a["author"].get("display_name") or "", "printed_name": a.get("raw_author_name") or "",
         "affiliations": [EMAIL.sub("", x).strip() for x in a.get("raw_affiliation_strings") or []],
         "institutions": [{"id": i["id"].rsplit("/", 1)[-1], "name": i["display_name"], "country": i.get("country_code") or ""}
                          for i in a.get("institutions") or []]} for a in work.get("authorships", [])]}


def ask(doi):
    """The OpenAlex record of a DOI, or None if OpenAlex does not have it."""
    url = f"https://api.openalex.org/works/doi:{urllib.parse.quote(doi)}?select=id,title,authorships"
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": dois.USER_AGENT})
            with urllib.request.urlopen(request, timeout=40) as answer:
                return slim(json.load(answer))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(2 ** (attempt + 1))
    return "failed"


def answers(wanted):
    saved = {}
    if ANSWERS.exists():
        with gzip.open(ANSWERS, "rt", encoding="utf-8") as f:
            saved = dict(json.loads(line) for line in f)
    todo = sorted(wanted - saved.keys())
    print(f"{len(wanted)} DOIs, {len(todo)} to look up", flush=True)
    if todo:
        with ThreadPoolExecutor(4) as pool:
            new = dict(zip(todo, pool.map(ask, todo)))
        failed = [d for d, x in new.items() if x == "failed"]
        saved |= {d: x for d, x in new.items() if x != "failed"}
        OUT.mkdir(exist_ok=True)
        with open(ANSWERS, "wb") as raw, gzip.GzipFile("", "wb", fileobj=raw, mtime=0) as f:
            for d in sorted(saved):
                f.write((json.dumps([d, saved[d]], ensure_ascii=False, sort_keys=True) + "\n").encode())
        if failed:
            raise SystemExit(f"{len(failed)} lookups failed; the others are saved. Run the script again.")
    return saved


def likeness(ours, theirs):
    """(score, how) for two names."""
    ours, theirs = (x.replace("\u0131", "i").replace("\u2019", "'") for x in (ours, theirs))  # Turkish i, apostrophe
    a, b = dois.title_key(ours).split(), dois.title_key(theirs).split()
    if not a or not b:
        return 0, ""
    if a == b:
        return 4, "same name"
    x, y = dois.surname(ours).replace("-", " ").split(), dois.surname(theirs).replace("-", " ").split()
    initial = a[0][0] == b[0][0]
    if x == y and initial:
        return 3, "surname and first initial"
    if initial and (set(x) & set(b[1:]) or set(y) & set(a[1:])):
        return 2, "part of surname and first initial"
    return 0, ""


def match(authors, record):
    """{place of our author: (OpenAlex author, how)}, each OpenAlex author used once."""
    theirs, pairs = record["authors"], []
    for n, name in authors.items():
        for j, t in enumerate(theirs):
            score, how = max(likeness(name, t["printed_name"]), likeness(name, t["name"]))
            first = [dois.title_key(x).split()[:1] for x in (name, t["printed_name"] or t["name"])]
            if not score and j == n - 1 and len(theirs) == len(authors) and first[0] == first[1] and len(first[0][0]) > 1:
                score, how = 1, "first name and place in the list"
            if score:
                pairs.append((-score, abs(j - (n - 1)), n, j, how))
    found, used = {}, set()
    for _, _, n, j, how in sorted(pairs):
        if n not in found and j not in used:
            found[n] = (theirs[j], how)
            used.add(j)
    return found


def main():
    with open(ARTICLES, newline="", encoding="utf-8") as f:
        articles = list(csv.DictReader(f))
    records = answers({r["DOI"].lower() for r in articles if r["DOI"]})

    filled = {}
    for path in (FILLED, CORRECTIONS):
        with open(path, newline="", encoding="utf-8") as f:
            filled |= {(r["DOI"].lower() or dois.title_key(r["Title"]), r["Author"]): r for r in csv.DictReader(f)}

    rows, cells = [], {}
    for r in articles:
        key = r["DOI"].lower() or dois.title_key(r["Title"])
        authors = {n: r[f"Author_{n}"].strip() for n in SLOTS if r[f"Author_{n}"].strip()}
        if key in cells:
            continue
        record = records.get(r["DOI"].lower())
        found = match(authors, record) if record else {}
        cells[key] = {}
        for n, name in authors.items():
            them, how = found.get(n, ({}, ""))
            places = list({i["id"]: i for i in them.get("institutions", [])}.values())
            state = ("found" if places else "no DOI" if not r["DOI"] else "not in OpenAlex" if not record
                     else "author not matched" if not them else "no institution matched" if them["affiliations"]
                     else "no affiliation")
            gap = filled.pop((key, name), None)
            if gap and gap.get("OpenAlex_Says", "") != "; ".join(i["name"] for i in places):
                raise SystemExit(f"{name} ({key}): OpenAlex does not say what filled_gaps.csv or corrections.csv expects")
            cells[key][n] = gap["Institution"] if gap else "; ".join(i["name"] for i in places)
            rows.append({"DOI": r["DOI"], "Title": r["Title"], "Year_Published": r["Year_Published"], "Author_Number": n,
                         "Author": name, "Status": state, "Institution": cells[key][n],
                         "Source": (gap["Source"] if gap["Institution"] else "independent author") if gap else "OpenAlex" if places else "",
                         "Country": gap["Country"] if gap else "; ".join(i["country"] for i in places),
                         "Institution_ID": gap["Institution_ID"] if gap else "; ".join(i["id"] for i in places),
                         "Printed_Affiliation": " | ".join(them.get("affiliations", [])),
                         "OpenAlex_Name": them.get("printed_name") or them.get("name", ""), "Matched_By": how})
    if filled:
        raise SystemExit(f"filled_gaps.csv or corrections.csv has authors that are not in the table: {sorted(filled)}")
    OUT.mkdir(exist_ok=True)
    with open(OUT / "institutions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    table = []
    for r in articles:
        new, place = {}, cells[r["DOI"].lower() or dois.title_key(r["Title"])]
        for column, value in r.items():
            if column.endswith("_Institution"):
                continue
            new[column] = value
            if column.startswith("Author_") and column.endswith("_Gender"):
                n = int(column.split("_")[1])
                new[f"Author_{n}_Institution"] = place.get(n, "")
        table.append(new)
    with open(ARTICLES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(table[0]))
        w.writeheader()
        w.writerows(table)

    def missing(rs):
        k = sum(not x["Source"] for x in rs)
        return f"{k} of {len(rs)} missing ({k / len(rs):.1%})"
    print("All authors:  ", missing(rows), dict(Counter(x["Source"] or "missing" for x in rows)))
    print("In OpenAlex:  ", dict(Counter(x["Status"] for x in rows)))
    print("First authors:", missing([x for x in rows if x["Author_Number"] == 1]))
    print("Matched by:", dict(Counter(x["Matched_By"] for x in rows if x["Matched_By"])))
    print(f"Wrote data/articles.csv: {len(table)} rows")


if __name__ == "__main__":
    main()
