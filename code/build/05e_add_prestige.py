"""Step 5e. Say which articles have authors at Ivy League or top-ranked institutions.

Usage, from the project root, after step 5d:  python3 code/build/05e_add_prestige.py

The ranking is the sociology ranking of Wapman, Zhang, Clauset and Larremore, "Quantifying hierarchy and
dynamics in US faculty hiring and retention", Nature 2022 (doi.org/10.1038/s41586-022-05222-x). It ranks 192
US universities by where their PhDs were employed as sociology faculty in 2011-2020: a university ranks high when
its PhDs are hired by other universities that rank high. The data are public (CC BY 3.0 US):
github.com/LarremoreLab/us-faculty-hiring-networks, data/institution-stats.csv, commit 841e9c9 (August 2026).
data/05_institutions/sociology_ranking.csv holds its sociology rows. There, Rank is their OrdinalPrestigeRank + 1,
and Institution is the name (or names) the same university has in institutions.csv, matched by hand.

data/05_institutions/elite_additions.csv lists the institutions that count as elite although this ranking does not
cover them: the 9 non-US universities in the top 25 of the ShanghaiRanking for sociology (2026), and MIT, which has
no ranked sociology program but employs sociologists. Elite is the US top 25 plus these.

An author with several institutions counts for each of them, and Rank is the best one.

Reads   data/05_institutions/articles_without_methods.csv, data/05_institutions/institutions.csv, data/05_institutions/sociology_ranking.csv,
        data/05_institutions/elite_additions.csv
Writes  data/05_institutions/articles_without_methods.csv, with these columns after the authors:
            US_Any               1 if any author was at an institution in the United States, otherwise 0
            Ivy_Any              1 if any author was at an Ivy League university, otherwise 0
            Ivy_First_Author     1 if the first author was, otherwise 0
            Top25_Any            1 if any author was at one of the 25 highest-ranked universities, otherwise 0
            Top25_First_Author   1 if the first author was, otherwise 0
            Elite_Any            1 if any author was at a top 25 university or an institution in elite_additions.csv
            Elite_First_Author   1 if the first author was, otherwise 0
            Best_Rank            the best rank among the authors, 1 to 192; blank if none is ranked, as outside the US
        data/05_institutions/author_prestige.csv    the same for each article and author
"""

import csv
import importlib
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
dois = importlib.import_module("03a_find_dois")
ROOT = Path(__file__).resolve().parents[2]
ARTICLES, FOLDER = ROOT / "data/05_institutions/articles_without_methods.csv", ROOT / "data/05_institutions"
TOP = 25
IVY = {"Brown University", "Columbia University", "Cornell University", "Dartmouth College", "Harvard University",
       "Princeton University", "University of Pennsylvania", "Yale University"}
NEW = ["US_Any", "Ivy_Any", "Ivy_First_Author", "Top25_Any", "Top25_First_Author", "Elite_Any", "Elite_First_Author",
       "Best_Rank"]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def article_key(row):
    return row["DOI"].lower() or dois.title_key(row["Title"])


def main():
    authors = read(FOLDER / "institutions.csv")
    rank = {name: int(r["Rank"]) for r in read(FOLDER / "sociology_ranking.csv") for name in r["Institution"].split("; ") if name}
    added = {r["Institution"] for r in read(FOLDER / "elite_additions.csv")}
    unknown = (IVY | set(rank) | added) - {name for a in authors for name in a["Institution"].split("; ")}
    if unknown:
        raise SystemExit(f"Not in institutions.csv: {sorted(unknown)}")

    out, by_article = [], defaultdict(list)
    for a in authors:
        places = a["Institution"].split("; ")
        best = min((rank[p] for p in places if p in rank), default="")
        row = {**{c: a[c] for c in ("DOI", "Title", "Year_Published", "Author_Number", "Author", "Institution")},
               "US": int("US" in a["Country"].split("; ")), "Ivy": int(bool(IVY & set(places))),
               "Top25": int(best != "" and best <= TOP), "Rank": best}
        row["Elite"] = int(row["Top25"] or bool(added & set(places)))
        out.append(row)
        by_article[article_key(a)].append(row)
    write(FOLDER / "author_prestige.csv", out)

    summary = {}
    for key, rows in by_article.items():
        first = next(r for r in rows if r["Author_Number"] == "1")
        summary[key] = dict(zip(NEW, (max(r["US"] for r in rows), max(r["Ivy"] for r in rows), first["Ivy"],
                                      max(r["Top25"] for r in rows), first["Top25"],
                                      max(r["Elite"] for r in rows), first["Elite"],
                                      min((r["Rank"] for r in rows if r["Rank"] != ""), default=""))))
    table = []
    for r in read(ARTICLES):
        new = {}
        for column, value in r.items():
            if column not in NEW:
                new[column] = value
            if column == "Author_9_Institution":
                new |= summary[article_key(r)]
        table.append(new)
    write(ARTICLES, table)

    n = len(summary)
    for c in NEW[:-1]:
        k = sum(s[c] for s in summary.values())
        print(f"{c:20}{k:5} of {n} articles ({k / n:.0%})")
    print(f"{'Best_Rank':20}{sum(s['Best_Rank'] != '' for s in summary.values()):5} articles have a ranked author")
    print(f"Wrote data/05_institutions/articles_without_methods.csv: {len(table)} rows")


if __name__ == "__main__":
    main()
