"""Step 1b. Save a dated copy of the pages that list European prize winners.

Usage, from the project root:  python3 code/build/01b_fetch_european_pages.py [YYYY-MM-DD]
Pages go to data/01_winner_pages/european/<date>/, with manifest.csv recording the
URL, time, HTTP status and SHA-256 of each. Pages already saved are not refetched.
The SASE page is an Internet Archive copy because sase.org was down on 2026-12-19.
"""
import csv
import hashlib
import re
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import requests

BSA = "https://www.britsoc.co.uk/opportunities/sage-prize-for-innovationexcellence/"
PAGES = {
    "bsa_sage_current.html": BSA,
    "bsa_sage_archive.html": BSA + "sage-prize-for-innovationexcellence-winners-archive/",
    "esr_best_article.html": "https://ecsrnet.eu/esr-best-article-of-the-year-prize/",
    "sase_ser_best_article.html": "https://web.archive.org/web/20251118230409id_/https://sase.org/awards/ser-best-article-prize/",
    "bjs_prize.html": "https://web.archive.org/web/20250810154517id_/https://www.lse.ac.uk/sociology/british-journal-of-sociology/prizes",
    "bsa_climate_article.html": "https://www.britsoc.co.uk/groups/study-groups/environment-society-and-changing-climates-study-group/climate-change-article-prize/previous-prize-winners/",
    "eas_publication_prize.html": "https://www.european-academy-sociology.eu/publication-prizes",
    "bjs_news.html": "https://www.lse.ac.uk/sociology/british-journal-of-sociology/news-and-events",
    "news_esr_2026.html": "https://ecsrnet.eu/news/prize-to-the-best-paper-published-in-the-european-sociological-review-in-2025-announced-at-the-ecsr-annual-conference-in-dublin/",
    "news_esr_2018.html": "https://www.fafo.no/en/about-fafo/news/topplassering-for-artikkel",
    "news_bjs_2020.html": "https://www.kent.ac.uk/school-of-social-sciences/news/5414/paper-co-authored-by-sspssrs-dr-robert-de-vries-wins-british-journal-of-sociology-prize",
}
KEYS = re.compile(rb"AIza[0-9A-Za-z_-]{35}")  # Google keys some sites print in their pages; blanked before saving
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; award-page-archiver/1.0)"}

out = Path("data/01_winner_pages/european") / (sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat())
out.mkdir(parents=True, exist_ok=True)
manifest = out / "manifest.csv"
old = {}
if manifest.exists():
    with open(manifest, encoding="utf-8") as f:
        old = {r["File"]: r for r in csv.DictReader(f)}

rows = []
for name, url in PAGES.items():
    if (out / name).exists() and old.get(name, {}).get("Status") == "200":
        rows.append(old[name])
        continue
    status, digest = "", ""
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=90)
            status = str(r.status_code)
            if r.status_code == 200:
                page = KEYS.sub(b"KEY-REMOVED", r.content)
                (out / name).write_bytes(page)
                digest = hashlib.sha256(page).hexdigest()
                break
        except requests.RequestException as e:
            status = type(e).__name__
        time.sleep(2 ** (attempt + 1))
    rows.append({"URL": url, "File": name, "Status": status, "SHA256": digest,
                 "Fetched_UTC": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    print(status, name)

with open(manifest, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["URL", "File", "Fetched_UTC", "Status", "SHA256"])
    w.writeheader()
    w.writerows(rows)
