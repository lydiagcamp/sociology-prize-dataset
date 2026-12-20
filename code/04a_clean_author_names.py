"""Step 4a. Clean the authors' names, so that each person has one spelling.

Usage, from the project root, after step 3d:  python3 code/04a_clean_author_names.py
Reads and updates data/03_metadata/articles_proposed.csv. Does not change data/articles.csv.

1. Compare every pair of author names. A pair is looked at when
     - the letters are the same, ignoring accents, capitals and full stops, or
     - the surname is the same and the first name is the same, starts the other one, or is
       nearly the same, or
     - the two full names are nearly the same.
2. Look up one article of each person in OpenAlex (answers are cached) and compare the
   author ID and the ORCID, the personal number that researchers register.
     same person        an ID is shared, or the letters are the same and an ID is missing
     different people   both have an ID and they differ
     not enough known   an ID is missing and the letters differ; the names are left alone
3. For the same person, use the spelling of the OpenAlex profile if it is one of the two,
   and otherwise the longer one.

Writes
  data/04_gender/author_name_pairs.csv     every pair looked at in this run, with the IDs and the verdict
  data/04_gender/author_names.csv          the spellings replaced, and why. Rows from earlier runs are kept
  data/03_metadata/articles_proposed.csv   the proposed table, with the names cleaned
"""
import csv
import difflib
import importlib
import itertools
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
match = importlib.import_module("03a_match_articles")
PROPOSED = match.OUT_DIR / "articles_proposed.csv"
GENDER_DIR = match.ROOT / "data" / "04_gender"
PAIRS = GENDER_DIR / "author_name_pairs.csv"
NAMES = GENDER_DIR / "author_names.csv"
SLOTS = range(1, 10)


def letters(name):
    return "".join(c for c in match.ascii_lower(name.replace("ı", "i")) if c.isalpha())


def alike(a, b, share):
    return difflib.SequenceMatcher(None, a, b).ratio() > share


def why_listed(a, b):
    if letters(a) == letters(b):
        return "same letters"
    (fa, la), (fb, lb) = [(letters(n.split()[0]), letters(n.split()[-1])) for n in (a, b)]
    if la == lb and fa == fb:
        return "same first name and surname"
    if la == lb and (fa.startswith(fb) or fb.startswith(fa) or alike(fa, fb, 0.8)):
        return "same surname, similar first name"
    if alike(letters(a), letters(b), 0.92):
        return "similar full name"
    return ""


def ids(name, dois):
    """OpenAlex ID, ORCID, workplace and profile name of this author on the first article that has them."""
    for doi in dois:
        work = match.get_json(f"https://api.openalex.org/works/doi:{doi}", "openalex") or {}
        for a in work.get("authorships", []):
            person = a["author"]
            if person.get("id") and letters(person["display_name"])[-4:] == letters(name)[-4:] \
                    and letters(a.get("raw_author_name") or person["display_name"])[:1] == letters(name)[:1] \
                    and (letters(name) == letters(a.get("raw_author_name") or "")
                         or not any(letters(name) == letters(o.get("raw_author_name") or "")
                                    for o in work["authorships"])):
                return (person["id"].split("/")[-1], (person.get("orcid") or "").split("/")[-1],
                        "; ".join(i["display_name"] for i in a["institutions"][:1]),
                        re.sub("[\u2010\u2011]", "-", person["display_name"]))
    return "", "", "", ""


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, columns, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(columns)
        w.writerows(rows)


def main():
    articles = read(PROPOSED)
    use = {r["Listed_As"]: r for r in read(NAMES)} if NAMES.exists() else {}
    dois = {}
    for r in articles:
        for n in SLOTS:
            if r[f"Author_{n}"]:
                found = dois.setdefault(r[f"Author_{n}"], [])
                if r["DOI"] and r["DOI"] not in found:
                    found.append(r["DOI"])

    pairs = []
    for a, b in itertools.combinations(sorted(dois), 2):
        why = why_listed(a, b)
        if not why:
            continue
        x, y = ids(a, dois[a]), ids(b, dois[b])
        shared = x[0] and x[0] == y[0] or x[1] and x[1] == y[1]
        if shared or why == "same letters" and not (x[0] and y[0]):
            verdict = "same person"
            keep = next((n for n in (a, b) if n in (x[3], y[3])), max(a, b, key=len))
            reason = "Same author ID" if shared else "Same letters; an author ID is missing"
            evidence = "; ".join(f"{k} {v}" for k, v in (("OpenAlex", x[0] or y[0]), ("ORCID", x[1] or y[1])) if v)
            other = b if keep == a else a
            use[other] = {"Listed_As": other, "Use": keep, "Reason": reason, "Evidence": evidence}
        else:
            verdict = "different people" if x[0] and y[0] else "not enough known"
        pairs.append([a, b, why, verdict, *x[:3], *y[:3]])
        print(f"{verdict:17} {a} | {b}")

    write(PAIRS, ["Name_1", "Name_2", "Why_Listed", "Verdict", "OpenAlex_ID_1", "ORCID_1", "Workplace_1",
                  "OpenAlex_ID_2", "ORCID_2", "Workplace_2"], pairs)
    columns = ["Listed_As", "Use", "Reason", "Evidence"]
    write(NAMES, columns, [[r[c] for c in columns] for _, r in sorted(use.items())])

    changed = 0
    for row in articles:
        for n in SLOTS:
            if row[f"Author_{n}"] in use:
                row[f"Author_{n}"] = use[row[f"Author_{n}"]]["Use"]
                changed += 1
    # A person coded under one spelling keeps that code under the other
    codes = {}
    for row in articles:
        for n in SLOTS:
            if row[f"Author_{n}_Gender"]:
                codes.setdefault(row[f"Author_{n}"], set()).add(row[f"Author_{n}_Gender"])
    cleaned = {r["Use"] for r in use.values()}
    for row in articles:
        for n in SLOTS:
            name = row[f"Author_{n}"]
            if name in cleaned and not row[f"Author_{n}_Gender"] and len(codes.get(name, ())) == 1:
                row[f"Author_{n}_Gender"] = next(iter(codes[name]))
    write(PROPOSED, list(articles[0]), [list(r.values()) for r in articles])
    print(f"{len(use)} spellings on record; {changed} names changed in articles_proposed.csv")


if __name__ == "__main__":
    main()
