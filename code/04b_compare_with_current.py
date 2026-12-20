"""Step 4b. Compare the clean table with data/articles.csv. Changes no data.

Usage, from the project root, after step 4a:  python3 code/04b_compare_with_current.py YYYY-MM-DD
The date is today's. Run it before articles.csv is replaced.

Writes in data/04_clean/
  changes_<date>.csv          every cell that differs, with Kind:
                                style    same letters: capitals, commas, accents, hyphens
                                initial  same first name and surname: a middle name or initial
                                         added or left out
                                wording  anything else; a person reads these
  old_spellings_<date>.csv    the old and new spelling of each author, which step 5b uses to
                              find the hand-checked gender codes. Gender is not compared here
"""
import csv
import difflib
import importlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
build = importlib.import_module("03d_build_articles")
clean = importlib.import_module("04a_clean_table")
match, SLOTS, letters = build.match, build.SLOTS, clean.letters


def authors(row):
    return [row[f"Author_{n}"] for n in SLOTS if row[f"Author_{n}"]]


def alike(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def ends(name):
    return letters(name.split()[0]), letters(match.surname(name))


def kind(field, a, b):
    if letters(a) == letters(b) and [c for c in a if c.isdigit()] == [c for c in b if c.isdigit()]:
        return "style"
    if field == "Author" and a and b and ends(a) == ends(b):
        return "initial"
    return "wording"


def pair_rows(old, new):
    """Pair rows of the same prize and year, by DOI and otherwise by the most similar title."""
    waiting = defaultdict(list)
    for row in new:
        waiting[row["Award_ID"], row["Year_Won"]].append(row)
    for a in sorted(old, key=lambda r: not r["DOI"]):
        options = waiting[a["Award_ID"], a["Year_Won"]]
        b = max(options, default=None, key=lambda r: (
            bool(a["DOI"]) and r["DOI"].lower() == a["DOI"].lower(), alike(letters(a["Title"]), letters(r["Title"]))))
        if b is not None:
            options.remove(b)
        yield a, b
    for options in waiting.values():
        for b in options:
            yield None, b


def pair_names(old, new):
    """Pair the authors of one article, best match first."""
    options = sorted(((ends(a)[1] == ends(b)[1]) + alike(letters(a), letters(b)), i, j)
                     for i, a in enumerate(old) for j, b in enumerate(new))
    left, right, pairs = set(range(len(old))), set(range(len(new))), []
    for score, i, j in reversed(options):
        if score > 0.6 and i in left and j in right:
            left.remove(i)
            right.remove(j)
            pairs.append((old[i], new[j]))
    return pairs + [(old[i], "") for i in sorted(left)] + [("", new[j]) for j in sorted(right)]


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 code/04b_compare_with_current.py YYYY-MM-DD")
    old, new = build.read(match.ROOT / "data/articles.csv"), build.read(clean.OUT / "articles_clean.csv")
    changes, spelling, same = [], defaultdict(Counter), 0
    for a, b in pair_rows(old, new):
        row = a or b
        before = len(changes)

        def note(field, x, y, what=None):
            changes.append([what or kind(field, x, y), field, x, y, row["Award_ID"], row["Year_Won"],
                            row["Title"], (b or a)["DOI"]])
        if a is None or b is None:
            note("Row", "" if a is None else "in the table", "" if b is None else "in the table", "wording")
            continue
        for field in build.COLUMNS:
            if not field.startswith("Author_") and field != "Primary_Method" and a[field] != b[field]:
                note(field, a[field], b[field])
        if a["Author_Count"] != b["Author_Count"]:
            note("Author_Count", a["Author_Count"], b["Author_Count"])
        pairs = pair_names(authors(a), authors(b))
        for x, y in pairs:
            if x and y:
                spelling[x][y] += 1
            if x != y:
                note("Author", x, y)
        if all(x and y for x, y in pairs) and [dict(pairs)[x] for x in authors(a)] != authors(b):
            note("Author order", "; ".join(authors(a)), "; ".join(authors(b)), "wording")
        same += len(changes) == before

    rank = {"wording": 0, "initial": 1, "style": 2}
    with open(clean.OUT / f"changes_{sys.argv[1]}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Kind", "Field", "Now", "Proposed", "Award_ID", "Year_Won", "Article", "DOI"])
        w.writerows(sorted(changes, key=lambda c: (rank[c[0]], c[1:])))
    with open(clean.OUT / f"old_spellings_{sys.argv[1]}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Old", "New"])
        w.writerows((x, y) for x in sorted(spelling) for y in sorted(spelling[x]) if x != y)
    print(f"{len(old)} rows now, {len(new)} proposed; {same} the same apart from gender")
    for key, n in sorted(Counter((c[1], c[0]) for c in changes).items()):
        print(f"  {key[0]:18} {key[1]:8} {n}")
    for x, found in spelling.items():
        if len(found) > 1:
            print("CHECK: more than one new spelling:", x, dict(found))


if __name__ == "__main__":
    main()
