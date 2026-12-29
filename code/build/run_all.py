"""Build data/articles.csv from the saved prize pages, running every step in order.

Usage, from the project root:  python3 code/build/run_all.py

It starts from the award pages saved on PAGE_DATE (steps 1a and 1b, which download the
pages, are not rerun) and uses the saved Crossref, OpenAlex and genderize.io answers, so it needs
no internet connection and no key, and it gives the same articles.csv every time.
To start from new pages, run steps 1a and 1b, then change PAGE_DATE to their date.
"""
import subprocess
import sys
from pathlib import Path

PAGE_DATE = "2026-12-19"
ROOT = Path(__file__).resolve().parents[2]
STEPS = [
    ("01c_extract_asa_winners", PAGE_DATE),       # step 1: read the saved pages
    ("01d_extract_european_winners", PAGE_DATE),
    ("02a_build_winner_list",),                   # step 2: apply the sample rules
    ("03a_find_dois",),                           # step 3: find each article's publisher record
    ("03b_build_table",),
    ("04a_clean_table",),                         # step 4: clean titles, names and journals
    ("05a_genderize_names",),                     # step 5: code gender, write data/articles.csv
    ("05b_apply_hand_codes",),
    ("05c_add_institutions",),                    # step 5c: add each author's institution to data/articles.csv
    ("05d_add_prestige",),                        # step 5d: add the Ivy League and top 25 columns
]

for script, *args in STEPS:
    print(f"\n=== {script} {' '.join(args)}", flush=True)
    subprocess.run([sys.executable, f"code/build/{script}.py", *args], cwd=ROOT, check=True)
