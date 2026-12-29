"""Step 5b. Combine the genderize.io scores with the hand-checked codes, and write the
table that steps 5c to 5e add to, data/05_institutions/articles_without_methods.csv.

Usage, from the project root, after step 5a:  python3 code/build/05b_apply_hand_codes.py

Reads
  data/04_clean/articles_clean.csv   the clean table (step 4a)
  data/05_gender/scores.csv          the genderize.io scores (step 5a)
  data/05_gender/hand_codes.csv      people looked up by hand, with the source

The code for each author is
  1. the hand-checked code, if there is one
  2. otherwise the genderize.io answer, if its probability is 0.90 or more and its count
     20 or more
  3. otherwise blank: a person looks the author up and adds a row to hand_codes.csv
Authors of articles with more than nine authors get no code (R12).
A row of hand_codes.csv that names no author in the table stops the script.

Writes
  data/05_gender/gender_codes.csv      one row per author: the score, the hand code, the code used
  data/05_gender/uncertain_names.csv   authors whose name is uncertain; To_Do says which ones
                                       a person still has to look up
  data/05_institutions/articles_without_methods.csv   the table with gender
"""

import csv
import importlib
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
genderize = importlib.import_module("05a_genderize_names")
GENDER_DIR, SLOTS = genderize.GENDER_DIR, genderize.SLOTS
CODES = {"male", "female", "nonbinary", "unknown"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows, columns):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def hand_codes(people):
    """The hand-checked rows by author. Stops if a code is not one of CODES, if two rows
    for one author disagree, or if a row names no author in the table."""
    found = {}
    for r in read(GENDER_DIR / "hand_codes.csv"):
        name = r["Author"]
        if r["Gender"] not in CODES or found.get(name, r)["Gender"] != r["Gender"]:
            raise SystemExit(f"hand_codes.csv: check the code of {name}")
        if name not in people:
            raise SystemExit(f"hand_codes.csv: {name} is not an author in the table")
        found[name] = r
    return found


def main():
    people = {}
    for author, row in genderize.author_rows():
        p = people.setdefault(author, {"Author": author, "Times_Listed": 0, "Example_Article": row["Title"],
                                       "Journal": row["Journal"], "Year_Published": row["Year_Published"]})
        p["Times_Listed"] += 1
    scores = {r["First_Name"]: r for r in read(GENDER_DIR / "scores.csv")}
    hand = hand_codes(people)

    for author, p in people.items():
        s, h = scores[genderize.first_name(author)], hand.get(author, {})
        clear = s["Needs_Review"] == "False"
        code = h.get("Gender") or (s["Gender"] if clear else "")
        p.update({
            "First_Name": s["First_Name"], "Genderize_Answer": s["Gender"],
            "Probability": s["Probability"], "Count": s["Count"],
            "Genderize_Result": "clear" if clear else "uncertain",
            "Hand_Code": h.get("Gender", ""), "Hand_Source": h.get("Source", ""), "Gender": code,
            "Code_From": "hand" if h else "genderize.io" if clear else "",
            "To_Do": "done by hand" if h else "" if clear else "look up",
        })

    rows = sorted(people.values(), key=lambda p: p["Author"].lower())
    write(GENDER_DIR / "gender_codes.csv", rows,
          ["Author", "First_Name", "Times_Listed", "Genderize_Answer", "Probability", "Count", "Genderize_Result",
           "Hand_Code", "Hand_Source", "Gender", "Code_From"])
    unsure = sorted((p for p in rows if p["Genderize_Result"] == "uncertain"), key=lambda p: p["To_Do"] != "look up")
    write(GENDER_DIR / "uncertain_names.csv", unsure,
          ["To_Do", "Author", "Genderize_Answer", "Probability", "Count", "Hand_Code", "Hand_Source",
           "Example_Article", "Journal", "Year_Published"])

    articles = read(genderize.ARTICLES_CSV)
    for row in articles:
        for n in SLOTS:
            name = row[f"Author_{n}"].strip()
            in_analysis = name and int(row["Author_Count"]) <= len(SLOTS)  # R12
            row[f"Author_{n}_Gender"] = people[name]["Gender"] if in_analysis else ""
    write(genderize.ROOT / "data/05_institutions/articles_without_methods.csv", articles, list(articles[0]))

    print(f"{len(rows)} authors. genderize.io:", dict(Counter(p["Genderize_Result"] for p in rows)))
    print("Codes:", dict(Counter(p["Gender"] for p in rows)), "| from:", dict(Counter(p["Code_From"] for p in rows)))
    print("Clear answers replaced by a hand-checked code:",
          [p["Author"] for p in rows if p["Genderize_Result"] == "clear" and p["Hand_Code"]
           and p["Hand_Code"] != p["Genderize_Answer"]])
    missing = sum(not p["Gender"] for p in rows)
    print(f"CHECK: {missing} authors still have no code" if missing else "CHECK: every author has a code")
    print(f"Wrote data/05_institutions/articles_without_methods.csv: {len(articles)} rows")


if __name__ == "__main__":
    main()
