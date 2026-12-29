"""Step 8d: draw the articles that are coded by hand, before any model is run.

All articles are put in one random order (by the SHA-256 of the seed and the article's Key), then split:
    held_out      the first 150. The first 40 are used once, to check the final prompt (see 08k).
                  (The plan was 60; it became 40 before any of them was coded or scored.)
                  Numbers 41-150 are a reserve: coding can continue down the list, in order, before scoring.
                  These articles are never used to improve the prompt.
    development   the next 150, used to improve the prompt. The first 10 are the pilot; later rounds take
                  the articles on which the model's answers disagree the most.
The rest are not in any sample.

Reads   data/05_institutions/articles_without_methods.csv and data/08_methods/text_check.csv (for the Key)
Writes  data/08_methods/coding_samples.csv   the 300 articles: Sample, Order, Role, Key, DOI, ...
        data/08_methods/pilot_codes.csv      empty coding sheet for the 10 pilot articles
        data/08_methods/held_out_codes.csv   empty coding sheet for the 150 held-out articles, in order
        data/08_methods/to_read/<sample>/    a copy of the 10 pilot and the first 40 held-out articles, numbered
                                             like the sheets (git-ignored)
A coding sheet that already exists is never overwritten.

Usage: python3 code/build/08d_draw_coding_samples.py   (same samples every time)
"""

import csv
import hashlib
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/08_methods"
SEED = "2026-12-27"
HELD_OUT, TO_CODE, DEVELOPMENT, PILOT = 150, 40, 150, 10
CODES = ["Method_1", "Method_2", "Method_3", "Method_4", "Other_Name", "Other_Kind", "Only_Theory", "Notes"]


def file_key(r):
    """Same Key as in 08c."""
    if r["DOI"]:
        return r["DOI"].lower().replace("/", "_").replace(":", "_")
    return f"nodoi_{r['Author_1'].split()[-1].lower()}_{r['Year_Published']}"


def write(path, rows):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def copy_to_read(rows, folder):
    """Copy the articles into one folder, named "01 Smith 2022 - What Isn't Christian ....pdf"."""
    folder.mkdir(parents=True, exist_ok=True)
    for r in rows:
        source = next((p for e in ("pdf", "xml", "html") if (p := OUT / e / f"{r['Key']}.{e}").exists()), None)
        if source is None:
            print(f"no local copy of {r['Key']}")
            continue
        title = re.sub(r"[^\w\s'-]", "", r["Title"])[:60].strip()
        shutil.copyfile(source, folder / f"{r['Order']:02d} {r['Author_1'].split()[-1]} {r['Year_Published']} - {title}{source.suffix}")


def main():
    articles = {}
    with open(ROOT / "data/05_institutions/articles_without_methods.csv", newline="") as f:
        for r in csv.DictReader(f):
            articles.setdefault(file_key(r), r)
    with open(OUT / "text_check.csv", newline="") as f:
        assert set(articles) == {r["Key"] for r in csv.DictReader(f)}, "articles_without_methods.csv and text_check.csv differ"

    order = sorted(articles, key=lambda k: hashlib.sha256(f"{SEED}|{k}".encode()).hexdigest())
    rows = []
    for i, key in enumerate(order[:HELD_OUT + DEVELOPMENT]):
        held = i < HELD_OUT
        n = i + 1 if held else i + 1 - HELD_OUT
        role = ("code" if n <= TO_CODE else "reserve") if held else ("pilot" if n <= PILOT else "pool")
        r = articles[key]
        rows.append({"Sample": "held_out" if held else "development", "Order": n, "Role": role, "Key": key,
                     **{c: r[c] for c in ("DOI", "Title", "Author_1", "Year_Published", "Journal")}})
    write(OUT / "coding_samples.csv", rows)

    for sample, in_sheet, to_copy in (("pilot", ("pilot",), "pilot"), ("held_out", ("code", "reserve"), "code")):
        copy_to_read([r for r in rows if r["Role"] == to_copy], OUT / "to_read" / sample)
        sheet = OUT / f"{sample}_codes.csv"
        if sheet.exists():
            print(f"{sheet.name} already exists and was left alone")
            continue
        write(sheet, [{**{c: r[c] for c in ("Order", "Role", "Key", "DOI", "Title", "Author_1", "Year_Published")},
                       **{c: "" for c in CODES}} for r in rows if r["Role"] in in_sheet])
    print(f"{len(rows)} articles drawn from {len(order)}")


if __name__ == "__main__":
    main()
