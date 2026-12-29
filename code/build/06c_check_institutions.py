"""Step 6c. Draw the random check of the author institutions (step 5c), and count it once it is filled in.

Usage, from the project root, after step 5d:
    python3 code/build/06c_check_institutions.py            draws the sample and writes the checklist
    python3 code/build/06c_check_institutions.py --count    counts the filled-in checklist

The checklist has three groups:
    random     60 of all authors with an institution. Only this group is used for the error rate of the column
    filled     15 more of the authors whose institution was filled in or corrected by an AI
    doubtful   the authors the AI marked CHECK in filled_gaps.csv, except those found on a CV
The draw is fixed: each author gets a number from a hash of SEED, the article and the author, and the smallest
numbers are drawn. The Ivy League, top 25 and elite columns are calculated from the institutions, so they are
right when the institution is.

Reads   data/05_institutions/institutions.csv, data/05_institutions/filled_gaps.csv
Writes  data/06_random_check/institutions_checklist.csv    to fill in: OK (yes or no), Notes (what is right, if no)
        data/06_random_check/institutions_checklist.html   the same, with links to click
        data/06_random_check/institutions_results.csv      with --count

The script does not write over a checklist that has answers in it.
"""

import csv
import hashlib
import html
import importlib
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
errors = importlib.import_module("06b_count_errors")
ROOT = Path(__file__).resolve().parents[2]
OUT, PLACES = ROOT / "data/06_random_check", ROOT / "data/05_institutions"
SHEET = OUT / "institutions_checklist.csv"
SEED = "2026-12-28"
SIZES = {"random": 60, "filled": 15}
TASK = ("The article gives this institution for this author. Another name for the same place is fine. "
        "It is wrong if an institution shown here is not the author's, or if the main one is missing")


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def name(row):
    return row["DOI"] or row["Title"], row["Author"]


def number(row):
    return hashlib.sha256("|".join([SEED, *name(row)]).encode("utf-8")).hexdigest()


def draw():
    if SHEET.exists() and any(r["OK"].strip() or r["Notes"].strip() for r in read(SHEET)):
        raise SystemExit(f"{SHEET.name} already has answers in it; nothing was written")
    authors = sorted((r for r in read(PLACES / "institutions.csv") if r["Institution"]), key=number)
    unsure = {name(r) for r in read(PLACES / "filled_gaps.csv") if r["Note"].startswith("CHECK") and "CV" not in r["Source"]}
    groups = {"random": authors[:SIZES["random"]]}
    taken = {name(r) for r in groups["random"]}
    groups["doubtful"] = [r for r in authors if name(r) in unsure - taken]
    by_ai = [r for r in authors if r["Source"] not in ("OpenAlex", "the author's CV") and name(r) not in taken | unsure]
    groups["filled"] = by_ai[:SIZES["filled"]]

    rows, cards, e = [], [], html.escape
    for group, drawn in groups.items():
        for r in drawn:
            i = f"I{len(rows) + 1:02d}"
            link = "https://doi.org/" + r["DOI"] if r["DOI"] else "https://scholar.google.com/scholar?q=" + quote(f'"{r["Title"]}"')
            rows.append({"Check_ID": i, "Group": group, "Author": r["Author"], "Year_Published": r["Year_Published"],
                         "Institution": r["Institution"], "Link": link, "Title": r["Title"], "OK": "", "Notes": ""})
            search = "https://www.google.com/search?q=" + quote(f'"{r["Author"]}" sociology CV {r["Year_Published"]}')
            cards.append(f"""<section><h2>{i} <span>{group}</span></h2>
<p class="value">{e(r["Author"])}, {r["Year_Published"]}: {e(r["Institution"])}</p>
<p class="links"><a href="{e(link)}" target="_blank">Open the article</a> <a href="{e(search)}" target="_blank">Search for a CV</a></p>
<p class="context">{e(r["Title"])}</p></section>""")
    write(SHEET, rows)
    SHEET.with_suffix(".html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Check of {len(rows)} institutions</title>
<style>
body {{ font: 15px/1.45 -apple-system, Helvetica, sans-serif; max-width: 52em; margin: 2em auto; padding: 0 1em; color: #222; }}
section {{ border-top: 1px solid #ccc; padding: 1em 0; }}
h2 {{ font-size: 1.05em; margin: 0; }} h2 span {{ font-weight: normal; color: #777; font-size: .9em; }}
.value {{ font-size: 1.2em; font-weight: 600; margin: .4em 0; }}
.links a {{ margin-right: 1.2em; }} .context {{ color: #666; font-size: .9em; }}
</style></head><body>
<h1>Check of {len(rows)} institutions</h1>
<p><b>Check:</b> {e(TASK)}. Write yes or no in the OK column of {SHEET.name}; if no, say what is right in Notes.</p>
{"".join(cards)}
</body></html>
""", encoding="utf-8")
    print(f"{len(authors)} authors with an institution;", ", ".join(f"{g} {len(d)}" for g, d in groups.items()))
    print(f"-> {SHEET.relative_to(ROOT)} and .html")


def count():
    rows = read(SHEET)
    answer = {r["Check_ID"]: r["OK"].strip().lower() for r in rows}
    open_ones = [i for i, a in answer.items() if a not in errors.RIGHT | errors.WRONG]
    if open_ones:
        raise SystemExit(f"{len(open_ones)} rows have no answer yet: {', '.join(open_ones[:10])}")
    out = []
    for group in dict.fromkeys(r["Group"] for r in rows):
        wrong = [answer[r["Check_ID"]] in errors.WRONG for r in rows if r["Group"] == group]
        bound = f"{errors.upper_bound(len(wrong), sum(wrong)):.3f}" if group == "random" else ""
        out.append({"Group": group, "Checked": len(wrong), "Wrong": sum(wrong), "Upper_Bound_95": bound})
        print(f"{group}: {sum(wrong)} of {len(wrong)} wrong" + (f"; with 95% confidence, fewer than {float(bound):.1%} of the column" if bound else ""))
    for r in rows:
        if answer[r["Check_ID"]] in errors.WRONG:
            print(f"  wrong: {r['Check_ID']} {r['Author']}: {r['Institution']} ({r['Notes']})")
    write(OUT / "institutions_results.csv", out)


if __name__ == "__main__":
    count() if "--count" in sys.argv else draw()
