"""Step 5a. Ask genderize.io for the gender of every author's first name.

Reads data/04_clean/articles_clean.csv (step 4a) and changes nothing in it. Articles with more than nine
authors are left out (decision R12).

The first name is the first word of the author name, keeping letters (accents
included) and hyphens. The runs before December 2026 deleted accented letters, so
"René" was sent as "Ren".

If a first name with accents has no saved answer but the same name without accents does
("Balázs", "Balazs"), that answer is used and the name is not sent.

A first name that is a single letter ("J. Scott Long") is not sent, because it has no
gender to find. It is marked as needing review.

Every answer is saved in raw_answers.json as it arrives. With the same date, only names
without a saved answer are sent, so a run that stops can be started again, and a date
already in the repository costs nothing. A new date sends every name again.

Needs a genderize.io key in the environment variable GENDERIZE_API_KEY. The script
stops after the first ten names if the key does not have enough names left. Without a key,
saved answers are used, and first names that were never sent are marked as needing review.

Usage:  python3 code/05a_genderize_names.py 2026-12-20

Output: data/05_gender/rerun_<date>/scores.csv
    First_Name, Gender, Probability, Count, Needs_Review
    Needs_Review is True when the probability is below 0.90, the count is below 20,
    or genderize.io has no answer.
"""

import csv
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTICLES_CSV = ROOT / "data" / "04_clean" / "articles_clean.csv"
GENDER_DIR = ROOT / "data" / "05_gender"
SLOTS = range(1, 10)
BATCH_SIZE = 10
PROBABILITY_THRESHOLD = 0.90
COUNT_THRESHOLD = 20


def first_name(author):
    word = unicodedata.normalize("NFC", author).split()[0]
    return "".join(c for c in word if c.isalpha() or c == "-")


def no_accents(name):
    name = unicodedata.normalize("NFD", name.replace("\u0131", "i"))
    return "".join(c for c in name if not unicodedata.combining(c))


def author_rows():
    """Yield (author, article row) for each author in the gender analysis."""
    with open(ARTICLES_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if int(row["Author_Count"]) > len(SLOTS):  # R12
                continue
            for n in SLOTS:
                if row[f"Author_{n}"].strip():
                    yield row[f"Author_{n}"].strip(), row


def ask(names, key):
    query = urllib.parse.urlencode([("apikey", key)] + [("name[]", n) for n in names])
    try:
        with urllib.request.urlopen("https://api.genderize.io?" + query, timeout=60) as resp:
            answers, left = json.load(resp), resp.headers.get("x-rate-limit-remaining")
    except urllib.error.HTTPError as e:
        why = {401: "the key was not accepted", 402: "the subscription is not active",
               429: "the limit on names has been reached"}.get(e.code, "unexpected answer")
        raise SystemExit(f"genderize.io error {e.code}: {why}. Names already answered are saved.")
    if len(answers) != len(names):
        raise SystemExit(f"genderize.io sent {len(answers)} answers for {len(names)} names; stopped")
    for n, a in zip(names, answers):
        if a["name"] != n:
            print(f"WARNING: asked for {n}, answer is for {a['name']}")
    return answers, left


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"\d{4}-\d\d-\d\d", sys.argv[1]):
        raise SystemExit("Usage: python3 code/05a_genderize_names.py YYYY-MM-DD")
    date = sys.argv[1]
    out = GENDER_DIR / f"rerun_{date}"
    cache = out / "raw_answers.json"
    saved = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    names = sorted({first_name(a) for a, _ in author_rows()} - {""})
    todo = [n for n in names if len(n) > 1 and n not in saved and no_accents(n) not in saved]
    print(f"{len(names)} first names, {len(todo)} to send")
    if todo:
        key = os.environ.get("GENDERIZE_API_KEY")
        if not key and not saved:
            raise SystemExit("Set GENDERIZE_API_KEY first (see the README)")
        if not key:
            print("No key: these first names were not sent and need a person:", ", ".join(todo))
            todo = []
        out.mkdir(parents=True, exist_ok=True)
        for i in range(0, len(todo), BATCH_SIZE):
            batch = todo[i : i + BATCH_SIZE]
            answers, left = ask(batch, key)
            saved.update(zip(batch, answers))
            cache.write_text(json.dumps(saved, ensure_ascii=False, indent=0), encoding="utf-8")
            print(f"{i + len(batch)} of {len(todo)} done; names left on the key: {left}", flush=True)
            if left is not None and int(left) < len(todo) - i - len(batch):
                raise SystemExit("The key does not have enough names left for the rest. Answers so far are saved.")
            time.sleep(0.25)

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "scores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["First_Name", "Gender", "Probability", "Count", "Needs_Review"])
        for n in names:
            a = saved.get(n) or saved.get(no_accents(n), {})  # single letters are never sent
            p, c = a.get("probability") or 0, a.get("count") or 0
            needs = not a.get("gender") or p < PROBABILITY_THRESHOLD or c < COUNT_THRESHOLD
            w.writerow([n, a.get("gender") or "", p, c, needs])
    print(f"Saved {out.relative_to(ROOT)}/scores.csv")


if __name__ == "__main__":
    main()
