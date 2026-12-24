"""Step 8c, manual check: draw a random sample of 30 converted texts to compare by eye with the PDFs.

The sample is stratified by where the file came from, because each kind of file goes wrong differently:
    JSTOR          scans with a cover page and an OCR text layer
    publisher      PDFs from the publishers' own sites (through NYU)
    free copy      open-access copies, author manuscripts and web copies
    XML / HTML     full texts that never were PDFs
Each stratum gets its share of the 30, at least 3. Only texts that passed the automatic checks are
drawn; the flagged ones are looked at one by one anyway.

Reads   data/08_methods/text_check.csv and data/08_methods/pdf_sources.csv (local only)
Writes  data/08_methods/text_sample.csv, with empty columns for the check:
        Start_OK, Middle_OK, End_OK, Cleaning_OK (yes / no), Notes

Usage: python3 code/build/08c_draw_sample.py   (the seed is fixed, so the same sample comes out each time)
"""

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/08_methods"
SIZE, MINIMUM, SEED = 30, 3, 20261224


def stratum(row, source):
    if row["Extractor"] in ("xml", "html"):
        return "XML / HTML"
    if "JSTOR" in source:
        return "JSTOR"
    if source.startswith(("open access", "web copy")):
        return "free copy"
    return "publisher"


def main():
    with open(OUT / "pdf_sources.csv", newline="") as f:
        sources = {r["DOI"].lower(): r["Source"] for r in csv.DictReader(f)}
    with open(OUT / "text_check.csv", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["Status"] == "ok"]

    groups = {}
    for r in rows:
        source = sources.get(r["DOI"].lower() or r["Key"], "")
        groups.setdefault(stratum(r, source), []).append(r)

    shares = {g: max(MINIMUM, round(SIZE * len(m) / len(rows))) for g, m in groups.items()}
    while sum(shares.values()) > SIZE:  # take the excess from the biggest stratum
        shares[max(shares, key=lambda g: len(groups[g]))] -= 1

    rng = random.Random(SEED)
    sample = []
    for g in sorted(groups):
        for r in rng.sample(sorted(groups[g], key=lambda r: r["Key"]), shares[g]):
            sample.append({"Key": r["Key"], "DOI": r["DOI"], "Stratum": g, "File": r["File"], "Pages": r["Pages"],
                           "Words": r["Words"], "Start_OK": "", "Middle_OK": "", "End_OK": "",
                           "Cleaning_OK": "", "Notes": ""})

    with open(OUT / "text_sample.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sample[0]))
        w.writeheader()
        w.writerows(sample)
    print({g: f"{shares[g]} of {len(m)}" for g, m in sorted(groups.items())})


if __name__ == "__main__":
    main()
