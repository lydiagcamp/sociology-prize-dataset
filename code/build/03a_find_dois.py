"""Step 3a. Find the DOI and publisher details of every article in the winner list.

Usage, from the project root:  python3 code/build/03a_find_dois.py [how many]
Reads data/02_apply_rules/winner_list.csv (step 2). Every answer it uses is saved in
data/03_metadata/publisher_answers.jsonl.gz, so the same winner list gives the same
result without the internet. To ask Crossref and OpenAlex again, move that file and the
folder data/03_metadata/cache/ elsewhere first.
With a number at the end it only tries that many articles, as a test.

For each different article, in this order:
  1. the DOI a person chose in data/03_metadata/doi_decisions.csv, if any
  2. the DOI printed on the prize page, if any
  3. a Crossref search
  4. an OpenAlex search, only if Crossref gave no safe match
Each record found is compared with the prize page on four things: title, author
surname, publication year and journal. Rules used in the comparison:
  - every kind of dash counts as a hyphen, and accents and capitals are ignored;
  - a title without its subtitle counts as the same title;
  - a name written "Surname, Given" is turned around;
  - a repository (where a copy is kept) is not a journal, so it is not compared.
A record is accepted (auto) if it is a journal article and all four agree, or if three
agree and the title is still at least half the same: the fourth is then a mistake or
a short form on the prize page, and Why says which.

Writes data/03_metadata/winner_matches.csv, one row per article. Match_Status is
auto (accepted), review (a person should look) or none. The DOI, Pub_ columns come
from the publisher record; Pub_Year is the earliest date, online or in print. To
settle a review row, add it to doi_decisions.csv, with the reason, and rerun; DOI
"none" there means that the article has no DOI.
"""

import csv
import difflib
import gzip
import hashlib
import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "03_metadata"
CACHE = OUT_DIR / "cache"
ANSWERS = OUT_DIR / "publisher_answers.jsonl.gz"  # on GitHub; the cache folder is not
MATCHES = OUT_DIR / "winner_matches.csv"
DECISIONS = OUT_DIR / "doi_decisions.csv"
USER_AGENT = "bibliographic-check/1.0"

FIELDS = ["Title_Key", "Title", "Authors", "Year_Published", "Journal", "N_Prize_Rows", "Award_IDs",
          "Match_Status", "Match_Source", "Why", "Title_Sim", "Year_Diff", "Author_Match", "Journal_Sim",
          "DOI", "OpenAlex_ID", "Pub_Type", "Pub_Title", "Pub_Authors", "Pub_Year", "Pub_Journal"]
SELECT = "DOI,title,subtitle,issued,published-print,published-online,container-title,author,type"
NOTICE = re.compile(r"(erratum|corrigendum|correction|retraction)\b", re.I)  # not the article itself
PAGE_DOI = re.compile(r"\b10\.\d{4,9}/[^\s?\"”]+")


DASHES = re.compile("[\u2010-\u2015\u2212]")  # every kind of dash counts as a hyphen


def ascii_lower(s):
    s = DASHES.sub("-", s or "")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def title_key(t):
    t = ascii_lower(t).replace("&", " and ")
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def surname(name):
    parts = [p for p in re.split(r"\s+", ascii_lower(name).replace(".", " ").replace(",", " ")) if p]
    while parts and parts[-1] in {"jr", "sr", "ii", "iii", "iv"}:
        parts.pop()
    return parts[-1] if parts else ""


def clean(text):
    """Remove the HTML tags and codes that publishers leave in titles and journal names."""
    return " ".join(html.unescape(re.sub(r"</?[a-z]+[^<>]*>", "", text or "")).split())


def journal_sim(page, published):
    a, b = title_key(page), title_key(published)
    if not a or not b:
        return ""
    # Award pages shorten names: "Socius" for "Socius: Sociological Research...", "ASR", "PNAS".
    words = [w for w in b.split() if w not in {"of", "the", "and", "in", "for"}]
    if (len(a) > 3 and b.startswith(a + " ")) or (len(a) > 2 and "".join(w[0] for w in words).startswith(a)):
        return 0.9
    return difflib.SequenceMatcher(None, a, b).ratio()


def main_title_sim(a, b):
    ma, mb = title_key(a.split(":")[0]), title_key(b.split(":")[0])
    return difflib.SequenceMatcher(None, ma, mb).ratio() if ma and mb else 0.0


def title_sim(a, b):
    ka, kb = title_key(a), title_key(b)
    short, long = sorted((ka, kb), key=len)
    if len(short.split()) >= 3 and long.startswith(short + " "):
        return 0.95  # one title is the other without its subtitle
    full = difflib.SequenceMatcher(None, ka, kb).ratio()
    # Award pages often drop subtitles; count a strong main-title match, slightly discounted.
    return max(full, 0.95 * main_title_sim(a, b))


USED, SAVED = {}, {}  # answers used in this run; answers in publisher_answers.jsonl.gz


def slim(x):
    """Keep only the parts of an answer that the scripts use. Leaves out abstracts."""
    keep = {"message", "items", "DOI", "title", "subtitle", "issued", "published-print", "published-online",
            "date-parts", "container-title", "author", "type", "given", "family", "name", "results", "id", "doi",
            "publication_year", "primary_location", "source", "display_name", "authorships", "raw_author_name",
            "institutions", "orcid"}
    if isinstance(x, dict):
        return {k: slim(v) for k, v in x.items() if k in keep}
    return [slim(v) for v in x] if isinstance(x, list) else x


def saved_answers():
    if not SAVED and ANSWERS.exists():
        with gzip.open(ANSWERS, "rt", encoding="utf-8") as f:
            SAVED.update(json.loads(line) for line in f)
    return SAVED


def save_answers():
    """Add the answers used in this run to the file that goes on GitHub (steps 3a and 4a share it)."""
    together = saved_answers() | USED
    with open(ANSWERS, "wb") as raw, gzip.GzipFile("", "wb", fileobj=raw, mtime=0) as f:
        for key in sorted(together):
            f.write((json.dumps([key, together[key]], ensure_ascii=False, sort_keys=True) + "\n").encode())


def get_json(url, tag):
    """The saved answer if there is one; otherwise ask, and save the answer."""
    key = f"{tag}_{hashlib.sha1(url.encode()).hexdigest()}"
    if key not in USED:
        saved = saved_answers()
        USED[key] = saved[key] if key in saved else slim(fetch_json(url, CACHE / f"{key}.json"))
    return USED[key]


def fetch_json(url, f):
    CACHE.mkdir(parents=True, exist_ok=True)
    if f.exists():
        return json.loads(f.read_text())
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            data = json.load(urllib.request.urlopen(req, timeout=30))
            f.write_text(json.dumps(data))
            time.sleep(1.1)  # Crossref's public limit is one request per second
            return data
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "60"))
                if wait > 300:
                    raise RuntimeError(f"rate limited for {wait}s: {url[:80]}")
                print(f"  rate limited; waiting {wait}s", file=sys.stderr)
                time.sleep(min(wait, 600))
            elif e.code == 404:
                return None
            else:
                print(f"  HTTP {e.code} (attempt {attempt + 1}): {url[:120]}", file=sys.stderr, flush=True)
                time.sleep(2 ** attempt)
        except RuntimeError:
            raise
        except Exception as e:
            print(f"  {type(e).__name__} (attempt {attempt + 1}): {url[:120]}", file=sys.stderr, flush=True)
            time.sleep(2 ** attempt)
    raise RuntimeError(f"failed: {url}")


def entry_text(r):
    """The title, or the whole line if the page has no quotation marks to mark the title."""
    return r["Title"] or re.sub(r"^\W*\d{4}\W*", "", r["Raw_Text"])


def entry_key(r):
    return title_key(entry_text(r))


def load_winners():
    """One record per different article; the same title in several prizes is merged."""
    with open(ROOT / "data/02_apply_rules/winner_list.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    groups = defaultdict(list)
    for r in rows:
        r["Text"] = entry_text(r)
        groups[entry_key(r)].append(r)
    arts = []
    for k, rs in groups.items():
        def common(field):
            c = Counter(r[field] for r in rs if r[field])
            return c.most_common(1)[0][0] if c else ""
        dois = [m[0].rstrip(".,;)").lower() for r in rs if (m := PAGE_DOI.search(r["Raw_Text"]))]
        arts.append({"Title_Key": k, "Title": rs[0]["Text"], "Whole_Line": not rs[0]["Title"],
                     "Authors": max((r["Authors"] for r in rs), key=len), "Year_Published": common("Year_Published"),
                     "Journal": common("Journal"), "N_Prize_Rows": len(rs),
                     "Award_IDs": "; ".join(sorted({r["Award_ID"] for r in rs})), "Page_DOI": dois[0] if dois else ""})
    return arts


def score(art, cand):
    names = {surname(n) for n in cand["authors"]} - {""}
    if art["Whole_Line"]:
        text = f" {art['Title_Key']} "
        ts = 1.0 if len(title_key(cand["title"])) > 15 and title_key(cand["title"]) in text else 0.0
        am = any(f" {title_key(n)} " in text for n in names)
    else:
        ts = max(title_sim(art["Title"], cand["title"]), title_sim(art["Title"], cand["full_title"]))
        # Compare spaces-free surnames, so that "De Leon" and "de León" agree.
        page = {re.sub(r" (jr|sr|ii|iii|iv)$", "", title_key(n)).replace(" ", "") for n in art["Authors"].split(";")}
        am = any(p.endswith(title_key(n).replace(" ", "")) for n in names for p in page if p)
    yd = ""
    if art["Year_Published"] and cand["years"]:
        yd = min(abs(int(art["Year_Published"]) - y) for y in cand["years"])
    js = journal_sim(art["Journal"], cand["journal"])
    return ts, yd, am, js


def status(ts, yd, am, js, kind):
    """Return (status, what is uncertain)."""
    why = []
    if ts < 0.93 and not (ts >= 0.85 and js != "" and js >= 0.6):
        why.append("title differs")
    if not am:
        why.append("author not found")
    if yd != "" and yd > 2:
        why.append("year differs")
    if js != "" and js < 0.5:
        why.append("journal differs")
    if kind not in ("journal-article", "article"):
        why.append(f"not a journal article: {kind}")
    if not why:
        return "auto", ""
    # Three of four agree: a journal article whose title, author, year or journal differs,
    # but only one of them, is the same article with a mistake on the prize page.
    if len(why) == 1 and not why[0].startswith("not a journal article") and ts >= 0.5:
        return "auto", why[0] + " (the other three agree)"
    return ("review" if ts >= 0.6 else "none"), "; ".join(why)


def crossref_record(it):
    years = {d["date-parts"][0][0] for k in ("issued", "published-print", "published-online")
             if (d := it.get(k)) and d.get("date-parts") and d["date-parts"][0] and d["date-parts"][0][0]}
    title = clean((it.get("title") or [""])[0])
    sub = clean((it.get("subtitle") or [""])[0])
    full = f"{title}: {sub}" if sub and title_key(sub) not in title_key(title) else title
    return {"doi": it["DOI"].lower(), "title": title, "full_title": full, "years": years, "type": it.get("type", ""),
            "journal": clean((it.get("container-title") or [""])[0]),
            "authors": [f"{a.get('given', '')} {a.get('family', '') or a.get('name', '')}".strip()
                        for a in it.get("author", [])]}


def crossref_by_doi(doi):
    data = get_json("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/"), "crossref_doi")
    return [crossref_record(data["message"])] if data else []


def crossref_search(art):
    q = art["Title"][:400] if art["Whole_Line"] else f"{art['Title']} {surname(art['Authors'].split(';')[0])}"
    data = get_json("https://api.crossref.org/works?" + urllib.parse.urlencode(
        {"query.bibliographic": q, "rows": 5, "select": SELECT}), "crossref")
    wanted = {"journal-article", "proceedings-article", "book-chapter"}
    return [crossref_record(it) for it in (data or {}).get("message", {}).get("items", []) if it.get("type") in wanted]


def given_first(name):
    """'Karatasli, Sahan Savas' -> 'Sahan Savas Karatasli'."""
    surname_part, _, given = name.partition(",")
    return f"{given.strip()} {surname_part.strip()}" if given.strip() else name


def openalex_search(art):
    data = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode({
        "search": art["Title_Key"][:250], "per-page": 5,
        "select": "id,doi,title,publication_year,type,primary_location,authorships"}), "oa_search")
    out = []
    for w in (data or {}).get("results", []):
        src = ((w.get("primary_location") or {}).get("source") or {})
        out.append({"doi": (w.get("doi") or "").replace("https://doi.org/", "").lower(),
                    "openalex_id": w["id"].replace("https://openalex.org/", ""), "title": clean(w.get("title")),
                    "full_title": clean(w.get("title")), "type": w.get("type") or "",
                    "years": {w["publication_year"]} if w.get("publication_year") else set(),
                    # A repository is where a copy is kept, not the journal: then the page's journal is used.
                    "journal": "" if src.get("type") == "repository" else clean(src.get("display_name")),
                    "authors": [given_first(a["author"]["display_name"]) for a in w.get("authorships", [])]})
    return out


def best(art, cands, source):
    scored = []
    for c in cands:
        if NOTICE.match(c["title"]) and not NOTICE.match(art["Title"]):
            continue
        ts, yd, am, js = score(art, c)
        rank = ts + 0.1 * am + 0.1 * (js or 0) - 0.02 * min(yd or 0, 10) + 0.05 * (c["type"] in ("journal-article", "article"))
        scored.append((rank, ts, yd, am, js, c))
    if not scored:
        return {"Match_Status": "none", "Match_Source": source, "Why": "nothing found", "Title_Sim": 0}
    _, ts, yd, am, js, c = max(scored, key=lambda x: x[0])
    state, why = status(ts, yd, am, js, c["type"])
    return {"Match_Status": state, "Match_Source": source, "Why": why, "Title_Sim": round(ts, 3), "Year_Diff": yd,
            "Author_Match": int(am), "Journal_Sim": round(js, 3) if js != "" else "", "DOI": c["doi"],
            "OpenAlex_ID": c.get("openalex_id", ""), "Pub_Type": c["type"], "Pub_Title": c["full_title"],
            "Pub_Authors": "; ".join(c["authors"]), "Pub_Year": min(c["years"]) if c["years"] else "",
            "Pub_Journal": c["journal"]}


def match_one(art, decided):
    if art["Title_Key"] in decided:
        doi = decided[art["Title_Key"]]
        found = best(art, crossref_by_doi(doi), "decision") if doi != "none" else {}
        return found | {"Match_Status": "auto", "Match_Source": "decision", "Why": "", "DOI": "" if doi == "none" else doi}
    if art["Page_DOI"]:
        found = best(art, crossref_by_doi(art["Page_DOI"]), "doi_on_page")
        if found["Match_Status"] == "auto":
            return found
    return best(art, crossref_search(art), "crossref_search")


def main():
    decided = {}
    if DECISIONS.exists():
        with open(DECISIONS, newline="", encoding="utf-8") as f:
            decided = {r["Title_Key"]: r["DOI"].strip().lower() for r in csv.DictReader(f)}
    arts = load_winners()
    unused = decided.keys() - {a["Title_Key"] for a in arts}
    if unused:
        raise SystemExit("doi_decisions.csv has titles that are not in the winner list:\n" + "\n".join(sorted(unused)))
    if len(sys.argv) > 1:
        arts = arts[::max(1, len(arts) // int(sys.argv[1]))]
    print(f"{len(arts)} different articles", flush=True)

    order, searches_left = {"auto": 2, "review": 1, "none": 0}, True
    out = []
    for n, art in enumerate(arts, 1):
        res = match_one(art, decided)
        if res["Match_Status"] != "auto" and searches_left:
            try:
                alt = best(art, openalex_search(art), "openalex_search")
                if (order[alt["Match_Status"]], alt["Title_Sim"]) > (order[res["Match_Status"]], res["Title_Sim"]):
                    res = alt
            except RuntimeError as e:
                searches_left = "rate limited" not in str(e)
                print(f"  OpenAlex search failed: {e}", file=sys.stderr, flush=True)
        out.append({k: art.get(k, "") for k in FIELDS} | res)
        if n % 100 == 0:
            print(f"  {n} done", flush=True)
    out.sort(key=lambda r: (-{"review": 2, "none": 1, "auto": 0}[r["Match_Status"]], r["Title_Key"]))
    target = MATCHES if len(sys.argv) < 2 else CACHE / "test_matches.csv"
    with open(target, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(out)
    if target == MATCHES:
        save_answers()
    # The same article can appear under two spellings of its title; its DOI shows it is one.
    print(len({r["DOI"] or r["Title_Key"] for r in out}), "different articles once equal DOIs are merged")
    print(dict(Counter(r["Match_Status"] for r in out)), "->", target.relative_to(ROOT))


if __name__ == "__main__":
    main()
