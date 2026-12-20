"""Step 5b. Combine the genderize.io scores with the hand-checked codes, and compare the
result with the codes used before the rerun. Does not change data/articles.csv.

Usage:  python3 code/05b_apply_hand_codes.py 2026-12-20

Reads
  data/04_clean/articles_clean.csv           the authors (step 4a)
  data/05_gender/rerun_<date>/scores.csv     the scores from step 5a
  data/05_gender/hand_codes.csv              people looked up by hand, with the source
  data/05_gender/earlier_codes.csv           the codes used before December 20, 2026
  data/04_clean/author_names.csv             one spelling per author (step 4a)
  data/04_clean/old_spellings_<date>.csv     spellings used before the cleaning (step 4b)

The code for each author is
  1. the hand-checked code, if there is one
  2. otherwise the genderize.io answer, if its probability is 0.90 or more and its count
     20 or more
  3. otherwise blank: a person looks the author up and adds a row to hand_codes.csv

Writes in data/05_gender/rerun_<date>/
  comparison.csv         one row per author: score, hand-checked, earlier and new code
  uncertain_names.csv    authors whose name is uncertain, or whose new code differs from
                         the earlier one. To_Do says which ones a person has to look up
  articles_proposed.csv  the clean table with the gender codes filled in. Replaces
                         data/articles.csv once a person approves
"""

import csv
import importlib
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
genderize = importlib.import_module("05a_genderize_names")
GENDER_DIR, SLOTS = genderize.GENDER_DIR, genderize.SLOTS
CLEAN_DIR = genderize.ROOT / "data" / "04_clean"
CODES = {"male", "female", "nonbinary", "unknown"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows, columns):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def by_author(path, use):
    """Rows by author, with one spelling per author. Stops if two rows disagree."""
    found = {}
    for r in read(path):
        name = use.get(r["Author"], r["Author"])
        if r["Gender"] not in CODES or found.get(name, r)["Gender"] != r["Gender"]:
            raise SystemExit(f"{path.name}: check the code of {r['Author']}")
        found[name] = r
    return found


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 code/05b_apply_hand_codes.py YYYY-MM-DD")
    out = GENDER_DIR / f"rerun_{sys.argv[1]}"
    people = {}
    for author, row in genderize.author_rows():
        p = people.setdefault(author, {"Author": author, "Times_Listed": 0, "Example_Article": row["Title"],
                                       "Journal": row["Journal"], "Year_Published": row["Year_Published"]})
        p["Times_Listed"] += 1
    # The spelling used now for each spelling in hand_codes.csv and earlier_codes.csv
    use = {r["Listed_As"]: r["Use"] for r in read(CLEAN_DIR / "author_names.csv")}
    for path in sorted(CLEAN_DIR.glob("old_spellings_*.csv")):
        for r in read(path):
            if r["Old"] not in people:
                use[r["Old"]] = use.get(r["New"], r["New"])
    scores = {r["First_Name"]: r for r in read(out / "scores.csv")}
    hand = by_author(GENDER_DIR / "hand_codes.csv", use)
    earlier = by_author(GENDER_DIR / "earlier_codes.csv", use)

    for author in hand:
        if author not in people:
            print("WARNING: in hand_codes.csv but not in the table:", author)

    for author, p in people.items():
        s, h = scores[genderize.first_name(author)], hand.get(author, {})
        clear = s["Needs_Review"] == "False"
        new = h.get("Gender") or (s["Gender"] if clear else "")
        old = earlier.get(author, {}).get("Gender", "")
        p.update({
            "First_Name": s["First_Name"], "Genderize_Answer": s["Gender"],
            "Probability": s["Probability"], "Count": s["Count"],
            "Genderize_Result": "clear" if clear else "uncertain",
            "Hand_Code": h.get("Gender", ""), "Hand_Source": h.get("Source", ""),
            "Earlier_Code": old, "New_Code": new,
            "Code_From": "hand" if h else "genderize.io" if clear else "",
            "Comparison": "no code yet" if not new else "new author" if not old else
                          "same" if old == new else "different",
            "To_Do": "look up" if not new else "check" if old and old != new else "done by hand",
        })

    rows = sorted(people.values(), key=lambda p: p["Author"].lower())
    write(out / "comparison.csv", rows,
          ["Author", "First_Name", "Times_Listed", "Genderize_Answer", "Probability", "Count", "Genderize_Result",
           "Hand_Code", "Earlier_Code", "New_Code", "Code_From", "Comparison"])
    unsure = [p for p in rows if p["Genderize_Result"] == "uncertain" or p["Comparison"] == "different"]
    unsure.sort(key=lambda p: p["To_Do"] == "done by hand")
    write(out / "uncertain_names.csv", unsure,
          ["To_Do", "Author", "Genderize_Answer", "Probability", "Count", "Hand_Code", "Hand_Source",
           "Earlier_Code", "Example_Article", "Journal", "Year_Published"])

    articles = read(genderize.ARTICLES_CSV)
    for row in articles:
        for n in SLOTS:
            name = row[f"Author_{n}"].strip()
            in_analysis = name and int(row["Author_Count"]) <= len(SLOTS)  # R12
            row[f"Author_{n}_Gender"] = people[name]["New_Code"] if in_analysis else ""
    write(out / "articles_proposed.csv", articles, list(articles[0]))

    print(f"{len(rows)} authors. genderize.io:", dict(Counter(p["Genderize_Result"] for p in rows)))
    print("New code against earlier code:", dict(Counter(p["Comparison"] for p in rows)))
    print("uncertain_names.csv:", dict(Counter(p["To_Do"] for p in unsure)))
    print("Clear answers replaced by a hand-checked code:",
          [p["Author"] for p in rows if p["Genderize_Result"] == "clear" and p["Hand_Code"]
           and p["Hand_Code"] != p["Genderize_Answer"]])

    missing = sum(not p["New_Code"] for p in rows)
    print(f"CHECK: {missing} authors still have no code" if missing else "CHECK: every author has a code")


if __name__ == "__main__":
    main()
