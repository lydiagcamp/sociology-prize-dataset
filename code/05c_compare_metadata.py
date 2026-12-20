"""Step 5c. Compare the details found in step 5a with data/articles.csv. Changes no data.

Usage, from the project root:  python3 code/05c_compare_metadata.py YYYY-MM-DD
Pairs each entry of the winner list with its row in articles.csv (as in step 4c)
and lists the fields that differ in data/05_metadata/metadata_vs_articles.csv.
"""
import csv
import importlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

compare = importlib.import_module("04a_compare_asa_winners")
match = importlib.import_module("05a_match_articles")

found = {r["Title_Key"]: r for r in compare.read("data/05_metadata/winner_matches.csv")}
new, old = defaultdict(list), defaultdict(list)
for e in compare.read(Path("data/04_apply_rules") / f"comparison_{sys.argv[1]}" / "winner_list.csv"):
    new[e["Award_ID"]].append(e | {"Citation": e["Raw_Text"]})
for a in compare.read("data/articles.csv"):
    old[a["Award_ID"]].append(a)

rows, tested, agree = {}, Counter(), Counter()
for award in new:
    for i, j, _ in compare.pair(new[award], old[award]):
        m = found[match.entry_key(new[award][i])]
        a = old[award][j]
        authors = [a[f"Author_{n}"] for n in range(1, 10) if a[f"Author_{n}"]]
        pub = [n for n in m["Pub_Authors"].split("; ") if n]
        for field, ours, theirs, same in [
            ("DOI", a["DOI"].lower(), m["DOI"], a["DOI"].lower() == m["DOI"]),
            ("Year_Published", a["Year_Published"], m["Pub_Year"], a["Year_Published"] == m["Pub_Year"]),
            ("Journal", a["Journal"], m["Pub_Journal"],
             match.title_key(a["Journal"]).removeprefix("the ") == match.title_key(m["Pub_Journal"]).removeprefix("the ")),
            ("Author_Count", len(authors), len(pub), len(authors) == len(pub)),
            ("Surnames", "; ".join(authors), "; ".join(pub),
             [match.surname(n) for n in authors] == [match.surname(n) for n in pub]),
        ]:
            if not ours or not theirs:
                continue
            key = (m["Match_Status"], field)
            tested[key] += 1
            agree[key] += same
            if not same:
                rows[m["Title_Key"], field] = [field, m["Match_Status"], ours, theirs, a["Title"], m["DOI"], a["Notes"]]

with open("data/05_metadata/metadata_vs_articles.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Field", "Match_Status", "In_Articles", "From_Publisher", "Title", "DOI", "Notes"])
    w.writerows(sorted(rows.values(), key=lambda r: [str(x) for x in r]))
for key in sorted(tested):
    print(f"{key[0]:7} {key[1]:15} {agree[key]} of {tested[key]} rows agree")
