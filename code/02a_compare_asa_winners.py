"""Step 2a. Compare the winners extracted from the ASA pages with data/articles.csv.

Usage, from the project root:  python3 code/02a_compare_asa_winners.py YYYY-MM-DD
Run code/01c_extract_asa_winners.py first. Changes no data. Within each award, pairs
each extracted entry with the recorded article whose title is closest, then
writes to data/02_apply_rules/comparison_<date>/:
  asa_winner_comparison.csv  one row per entry or article, with Status
      matched              on the page and in the data
      on_page_not_in_data  listed on the page, not recorded for that award
      in_data_not_on_page  recorded, no entry on the page pairs with it
      logged_as_dropped    listed, and already excluded in data/02_apply_rules/dropped_rows.csv
  asa_field_differences.csv  matched pairs where a field differs
"""
import csv
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

MIN_SIMILARITY = 0.75


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def key(s):
    s = unicodedata.normalize("NFKD", s.lower().replace("&", "and"))
    return re.sub(r"[^a-z0-9]", "", s)


def similarity(a, b):
    """0 to 1; a title printed without its subtitle still counts as the same."""
    ka, kb = key(a), key(b)
    if not ka or not kb:
        return 0
    short, long = sorted((ka, kb), key=len)
    if len(short) >= 18 and long.startswith(short):
        return 0.99
    return SequenceMatcher(None, ka, kb, autojunk=False).ratio()


def match(entry, title):
    """Without quotation marks the title sits inside the whole entry."""
    if entry["Title"]:
        return similarity(entry["Title"], title)
    return 1 if len(key(title)) >= 18 and key(title) in key(entry["Citation"]) else 0


def pair(entries, articles):
    """Pair one to one, best title match first; the same year wins ties."""
    options = []
    for i, e in enumerate(entries):
        for j, a in enumerate(articles):
            s = match(e, a["Title"])
            if s >= MIN_SIMILARITY:
                options.append((s + 0.01 * (e["Year_Won"] == a["Year_Won"]), i, j))
    left, right, pairs = set(), set(), []
    for s, i, j in sorted(options, reverse=True):
        if i not in left and j not in right:
            left.add(i)
            right.add(j)
            pairs.append((i, j, s))
    return pairs


def surname(name):
    words = re.sub(r",?\s+(Jr|Sr|II|III|IV)\.?$", "", name.strip()).split()
    return key(words[-1]) if words else ""


def differences(e, a):
    """Yield (field, page value, data value) where a matched pair disagrees."""
    for field in ("Year_Won", "Year_Published"):
        if e[field] and e[field] != a[field]:
            yield field, e[field], a[field]
    if e["Rank"] != a["Prize_Rank"]:
        yield "Prize_Rank", e["Rank"], a["Prize_Rank"]
    if e["Journal"] and similarity(re.sub("^the ", "", e["Journal"], flags=re.I),
                                   re.sub("^the ", "", a["Journal"], flags=re.I)) < 0.9:
        yield "Journal", e["Journal"], a["Journal"]
    names = [a[f"Author_{n}"] for n in range(1, 10) if a[f"Author_{n}"]]
    page = e["Authors"].split("; ") if e["Authors"] else []
    if e["Type"] != "article_unquoted" and sorted(map(surname, page)) != sorted(map(surname, names)):
        yield "Authors", e["Authors"], "; ".join(names)


def main():
    folder = Path("data/01_winner_pages/asa") / sys.argv[1]
    out = Path("data/02_apply_rules") / f"comparison_{sys.argv[1]}"
    out.mkdir(parents=True, exist_ok=True)
    entries, articles, dropped = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in read(folder / "extracted_winners.csv"):
        entries[r["Award_ID"]].append(r)
    for r in read("data/articles.csv"):
        if r["ASA"] == "1":
            articles[r["Award_ID"]].append(r)
    for r in read("data/02_apply_rules/dropped_rows.csv"):
        dropped[r["Award_ID"]].append(r["Title"])

    results, diffs = [], []
    for award in sorted(entries.keys() | articles.keys()):
        E, A = entries[award], articles[award]
        pairs = pair(E, A)
        for i, j, s in pairs:
            e, a = E[i], A[j]
            results.append([award, "matched", e["Type"], a["Year_Won"], a["Title"], f"{min(s, 1):.2f}", e["Raw_Text"]])
            diffs += [[award, a["Year_Won"], a["Title"], *d, e["Raw_Text"]] for d in differences(e, a)]
        for i in set(range(len(E))) - {p[0] for p in pairs}:
            e = E[i]
            gone = any(match(e, t) >= MIN_SIMILARITY for t in dropped[award])
            results.append([award, "logged_as_dropped" if gone else "on_page_not_in_data", e["Type"],
                            e["Year_Won"], e["Title"], "", e["Raw_Text"]])
        for j in set(range(len(A))) - {p[1] for p in pairs}:
            results.append([award, "in_data_not_on_page", "", A[j]["Year_Won"], A[j]["Title"], "", ""])

    def write(name, header, rows):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([header] + rows)

    write("asa_winner_comparison.csv", ["Award_ID", "Status", "Type", "Year_Won", "Title", "Similarity", "Raw_Text"], results)
    write("asa_field_differences.csv", ["Award_ID", "Year_Won", "Title", "Field", "On_Page", "In_Data", "Raw_Text"], diffs)
    print(dict(Counter(r[1] for r in results)))
    print("not in data, by type:", dict(Counter(r[2] for r in results if r[1] == "on_page_not_in_data")))
    print("differences:", dict(Counter(d[3] for d in diffs)))


if __name__ == "__main__":
    main()
