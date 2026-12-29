"""Step 5d. Fill in the institutions OpenAlex does not have, with a language model that reads the articles.

Usage, from the project root, after step 5c:
    python3 code/build/05d_fill_institutions.py            uses the saved answers; no key and no articles needed
    python3 code/build/05d_fill_institutions.py --ask      asks the model about the articles without a saved answer

For each author, the institution is
  1. the one in data/05_institutions/manual_institutions.csv, if there is one (looked up by a person)
  2. otherwise the one OpenAlex has (step 5c)
  3. otherwise the one the model finds in the article
An author can have several institutions; all are kept, separated by "; ", as in step 5c.

--ask sends one article per call to Gemma 4 31B through OpenRouter, with the model, host and settings of step 8e:
the instructions (code/promptbook/institutions_v2.md), the names of the institutions OpenAlex found for the other
authors, the authors to look for, and the parts of the article where an affiliation can be: the first 8,000
characters, the last 4,000, the 600 before the references, and each passage where an author's surname is near a word
such as "university" or an e-mail address. It needs the texts made by step 8c, which are
copyrighted and not on GitHub, and an OpenRouter key: asked for (hidden), or read from OPENROUTER_API_KEY. The key is
never saved. Each answer is saved as soon as it arrives, so a run that stops can be started again. To ask again for
every article, first move the file with the answers elsewhere.

Version 1 of the instructions asked for only the main institution of each author. Its answers are kept in
model_answers_v1.jsonl for the record, and are not used.

Each institution the model gives is only used if its quote is really in the article, or in the affiliation OpenAlex recorded, and
the quote is not empty. Case, spaces, accents and punctuation are ignored in this comparison. A name that differs
from one of OpenAlex only in punctuation, "at" or "the" gets the spelling of OpenAlex, and so does a name listed in
other_names.csv.

Reads   data/05_institutions/articles_without_methods.csv, data/05_institutions/openalex_institutions.csv, data/05_institutions/manual_institutions.csv,
        data/05_institutions/other_names.csv
Writes  data/05_institutions/model_answers_v2.jsonl every answer, with the settings, the fingerprints of the
                                                    instructions and the text, and whether each quote was found
        data/05_institutions/institutions.csv       one row per article and author, with Source: OpenAlex, model, by hand,
                                                    "independent author" (no institution), or blank if missing
        data/05_institutions/articles_without_methods.csv                           with Author_1_Institution ... Author_9_Institution
"""

import argparse
import csv
import hashlib
import importlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path
from threading import Lock

sys.path.insert(0, str(Path(__file__).resolve().parent))
dois = importlib.import_module("03a_find_dois")
ROOT = Path(__file__).resolve().parents[2]
ARTICLES, FOLDER = ROOT / "data/05_institutions/articles_without_methods.csv", ROOT / "data/05_institutions"
ANSWERS = FOLDER / "model_answers_v2.jsonl"
PROMPT = ROOT / "code/promptbook/institutions_v2.md"
STATES = ["institution", "independent", "not stated"]
TEXT = {"type": "string"}
PLACE_FIELDS = {"institution": TEXT, "country": TEXT, "quote": TEXT}


def schema_of(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


FIELDS = {"number": {"type": "integer"}, "status": {"type": "string", "enum": STATES}, "quote": TEXT,
          "affiliations": {"type": "array", "items": schema_of(PLACE_FIELDS)}}
PLACE = re.compile(r"universi|college|institut|professor|department|lecturer|scholar|fellow|correspond|@", re.I)
REFERENCES = re.compile(r"\n\s*(references|bibliography|works cited|literature cited)\s*\n", re.I)
ATTEMPTS = 3  # times an article is sent when the answer is not in the right format, each time with the next seed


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


def letters(text):
    """Only the letters and digits, without accents, to compare a quote with a text."""
    return re.sub(r"[^a-z0-9]", "", dois.ascii_lower(text.replace("\u0131", "i")))


def words(name):
    """The words of a name in order, without "at" and "the", to find two spellings of the same name."""
    return tuple(w for w in dois.title_key(name).split() if w not in ("at", "the"))


def in_record(quote, author):
    """Whether a quote is in the affiliation OpenAlex recorded for an author. The model saw it as
    "Name (database record: affiliation)" and sometimes copies all of that."""
    quote = letters(quote).removeprefix(letters(author["Author"] + " (database record:"))
    return bool(quote) and quote in letters(author["Printed_Affiliation"])


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parts(text, authors):
    """The parts of an article where an affiliation can be, in order, with [...] where something is left out."""
    keep = [(0, 8000), (len(text) - 4000, len(text))]
    keep += [(m.start() - 600, m.start()) for m in REFERENCES.finditer(text)]
    for a in authors:
        surname = a["Author"].replace(" Jr.", "").split()[-1]
        for m in re.finditer(re.escape(surname), text, re.I):
            if PLACE.search(text[max(0, m.start() - 150):m.end() + 250]):
                keep.append((m.start() - 150, m.end() + 400))
    merged = []
    for start, end in sorted((max(0, a), min(len(text), b)) for a, b in keep):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(end, merged[-1][1])
        else:
            merged.append([start, end])
    return "\n[...]\n".join(text[a:b] for a, b in merged)


def ask(gaps, names, max_cost):
    """Send each article once, and save each answer as it arrives."""
    run = importlib.import_module("08e_run_model")
    samples = importlib.import_module("08d_draw_coding_samples")
    files = {article_key(r): samples.file_key(r) for r in read(ARTICLES)}
    known = run.fingerprints(run.DATA / "text_SHA256SUMS.txt")
    spec, prompt = run.MODELS["gemma"], PROMPT.read_text(encoding="utf-8")
    key = os.environ.get("OPENROUTER_API_KEY") or getpass("OpenRouter key (hidden): ")
    schema = schema_of({"authors": {"type": "array", "items": schema_of(FIELDS)}})
    spent, new, stop, lock = [], [], [], Lock()

    def one(article):
        file, authors = files[article], gaps[article]
        text = (run.DATA / f"text/{file}.txt").read_text(encoding="utf-8")
        if known[f"text/{file}.txt"] != sha(text):
            raise SystemExit(f"The text of {file} differs from its fingerprint.")
        people = "\n".join(f"{a['Author_Number']}. {a['Author']}" + (f" (database record: {a['Printed_Affiliation']})"
                                                                    if a["Printed_Affiliation"] else "") for a in authors)
        content = (f"{prompt}\nSTANDARD NAMES\n" + "\n".join(names) + f"\n\nAUTHORS\n{people}\n\n"
                   f"ARTICLE\n<<<\n{parts(text, authors)}\n>>>")
        body = run.request_body(spec, "", "", ["x"]) | {
            "messages": [{"role": "user", "content": content}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "institutions", "strict": True, "schema": schema}}}
        first_seed = body["seed"]
        for attempt in range(ATTEMPTS):
            body["seed"] = first_seed + attempt  # the same request would give the same bad answer
            if stop or sum(spent) >= max_cost:
                return
            try:
                data = run.call(body, key)
            except (run.Stop, RuntimeError) as e:
                stop.append(str(e))
                return
            spent.append(run.cost_of(data))
            try:
                found = json.loads(data["choices"][0]["message"]["content"])["authors"]
                good = (sorted(x["number"] for x in found) == sorted(int(a["Author_Number"]) for a in authors)
                        and all(set(x) == set(FIELDS) and x["status"] in STATES
                                and bool(x["affiliations"]) == (x["status"] == "institution")
                                and all(set(p) == set(PLACE_FIELDS) for p in x["affiliations"]) for x in found))
            except (KeyError, IndexError, TypeError, ValueError):
                good = False
            if good:
                break
            print(f"{article}: answer not in the right format (seed {body['seed']}, "
                  f"ended by {data['choices'][0].get('finish_reason')})", flush=True)
        else:
            print(f"{article}: no valid answer after {ATTEMPTS} tries")
            return
        for x in found:
            author = next(a for a in authors if int(a["Author_Number"]) == x["number"])
            for part in [x, *x["affiliations"]]:
                quote = letters(part["quote"])
                part["quote_found"] = ("article" if quote and quote in letters(text) else
                                       "database record" if in_record(part["quote"], author) else "no")
                part["quote"] = re.sub(r"\S+@\S+", "[e-mail]", part["quote"])
        answer = {"article": article, "authors": found, "model": data.get("model"), "host": data.get("provider"),
                "settings": {k: v for k, v in body.items() if k not in ("messages", "response_format")},
                "prompt_sha256": sha(prompt), "names_sha256": sha("\n".join(names)), "text_sha256": sha(text),
                "sent_characters": len(content),
                "sent_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cost": run.cost_of(data)}
        with lock:
            new.append(answer)
            with open(ANSWERS, "a", encoding="utf-8") as f:
                f.write(json.dumps(answer, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, gaps))
    print(f"{len(new)} of {len(gaps)} articles answered, ${sum(spent):.2f} spent" + (f"; stopped: {stop[0]}" if stop else ""))
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ask", action="store_true", help="ask the model about the articles without a saved answer")
    ap.add_argument("--max-cost", type=float, default=2.0, help="dollars")
    a = ap.parse_args()

    rows = read(FOLDER / "openalex_institutions.csv")
    manual = {(article_key(r), r["Author"]): r for r in read(FOLDER / "manual_institutions.csv")}
    country = {n: c for r in rows if r["Status"] == "found"
               for n, c in zip(r["Institution"].split("; "), r["Country"].split("; "))}
    ids = {n: i for r in rows if r["Status"] == "found"
           for n, i in zip(r["Institution"].split("; "), r["Institution_ID"].split("; "))}
    spelling = {words(n): n for n in sorted(country)}
    spelling |= {words(r["Model_Name"]): r["Standard_Name"] for r in read(FOLDER / "other_names.csv")}
    gaps = defaultdict(list)
    for r in rows:
        if r["Status"] != "found" and (article_key(r), r["Author"]) not in manual:
            gaps[article_key(r)].append(r)

    saved = {}
    if ANSWERS.exists():
        saved = {x["article"]: x for x in map(json.loads, ANSWERS.read_text(encoding="utf-8").splitlines())}
    todo = {k: v for k, v in gaps.items() if k not in saved}
    if todo and a.ask:
        saved |= {x["article"]: x for x in ask(todo, sorted(country), a.max_cost)}
        ANSWERS.write_text("".join(json.dumps(saved[k], ensure_ascii=False) + "\n" for k in sorted(saved)), encoding="utf-8")
    left = [k for k in gaps if k not in saved]
    if left:
        print(f"WARNING: {len(left)} articles have no answer yet; run this script with --ask")

    found = {(k, x["number"]): x for k, answer in saved.items() for x in answer["authors"]}
    out, cells = [], defaultdict(dict)
    for r in rows:
        k, n = article_key(r), int(r["Author_Number"])
        hand, x = manual.pop((k, r["Author"]), None), found.get((k, n))
        new = {"Institution": "", "Country": "", "Institution_ID": "", "Source": "", "Evidence": ""}
        if hand:
            new = {c: hand[c] for c in ("Institution", "Country", "Institution_ID", "Evidence")} | {"Source": "by hand"}
        elif r["Status"] == "found":
            new = {c: r[c] for c in ("Institution", "Country", "Institution_ID")} | {"Source": "OpenAlex",
                                                                                  "Evidence": r["Printed_Affiliation"]}
        elif x and x["status"] == "independent" and x["quote_found"] != "no":
            new |= {"Source": "independent author", "Evidence": x["quote"]}
        elif x:
            places = {}
            for p in x["affiliations"]:
                name = p["institution"].strip()
                name = spelling.get(words(name), name)
                if name and p["quote_found"] != "no":
                    places.setdefault(name, p)
                else:
                    print(f"  not used: {r['Author']} ({r['Year_Published']}), {name}: quote not found: {p['quote']}")
            if places:
                new = {"Institution": "; ".join(places), "Country": "; ".join(country.get(n, p["country"]) for n, p in places.items()),
                       "Institution_ID": "; ".join(ids.get(n, "") for n in places), "Source": "model",
                       "Evidence": " | ".join(dict.fromkeys(p["quote"] for p in places.values()))}
        out.append({c: r[c] for c in ("DOI", "Title", "Year_Published", "Author_Number", "Author")} | new
                   | {"OpenAlex_Status": r["Status"]})
        cells[k][n] = new["Institution"]
    if manual:
        raise SystemExit(f"manual_institutions.csv has authors that are not in the table: {sorted(manual)}")
    write(FOLDER / "institutions.csv", out)

    table = []
    for r in read(ARTICLES):
        new = {}
        for column, value in r.items():
            if column.endswith("_Institution"):
                continue
            new[column] = value
            if re.fullmatch(r"Author_\d_Gender", column):
                n = int(column.split("_")[1])
                new[f"Author_{n}_Institution"] = cells[article_key(r)].get(n, "")
        table.append(new)
    write(ARTICLES, table)

    print("Source:", dict(Counter(r["Source"] or "missing" for r in out)))
    for r in out:
        if not r["Source"]:
            x = found.get((article_key(r), int(r["Author_Number"])), {})
            why = "no answer" if not x else "not stated" if x["status"] == "not stated" else "quote not found"
            print(f"  missing: {r['Author']} ({r['Year_Published']}), {why}")
    print(f"Wrote data/05_institutions/articles_without_methods.csv: {len(table)} rows")


if __name__ == "__main__":
    main()
