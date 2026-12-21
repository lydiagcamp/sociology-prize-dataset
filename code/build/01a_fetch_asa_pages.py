"""Step 1a. Save a dated copy of every ASA award page listed in data/awards.csv.

Usage, from the project root:  python3 code/build/01a_fetch_asa_pages.py [YYYY-MM-DD]
Pages go to data/01_winner_pages/asa/<date>/, with manifest.csv recording the URL,
time, HTTP status and SHA-256 of each. Pages already saved are not refetched.
"""
import csv
import hashlib
import re
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; award-page-archiver/1.0)"}
KEYS = re.compile(rb"AIza[0-9A-Za-z_-]{35}")  # Google keys some sites print in their pages; blanked before saving
PAUSE = 1.0  # seconds between requests

day = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()
out = Path("data/01_winner_pages/asa") / day
out.mkdir(parents=True, exist_ok=True)
manifest = out / "manifest.csv"

with open("data/awards.csv", encoding="utf-8-sig") as f:
    urls = sorted({r["Source_URL"] for r in csv.DictReader(f) if r["ASA"] == "1"})
old = {}
if manifest.exists():
    with open(manifest, encoding="utf-8") as f:
        old = {r["URL"]: r for r in csv.DictReader(f)}

rows, failed = [], []
session = requests.Session()
session.headers.update(HEADERS)
for url in urls:
    path = out / (url.rstrip("/").rsplit("/", 1)[-1] + ".html")
    if path.exists() and old.get(url, {}).get("Status") == "200":
        rows.append(old[url])
        continue
    status, digest = "", ""
    for attempt in range(3):
        try:
            r = session.get(url, timeout=60)
            status = str(r.status_code)
            if r.status_code == 200:
                page = KEYS.sub(b"KEY-REMOVED", r.content)
                path.write_bytes(page)
                digest = hashlib.sha256(page).hexdigest()
                break
            if r.status_code == 404:
                break
        except requests.RequestException as e:
            status = type(e).__name__
        time.sleep(PAUSE * 2 ** (attempt + 1))
    if status != "200":
        failed.append((url, status))
    rows.append({"URL": url, "File": path.name if status == "200" else "",
                 "Fetched_UTC": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "Status": status, "SHA256": digest})
    time.sleep(PAUSE)

with open(manifest, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["URL", "File", "Fetched_UTC", "Status", "SHA256"])
    w.writeheader()
    w.writerows(rows)
print(f"{len(rows) - len(failed)} of {len(rows)} pages saved in {out}")
for url, status in failed:
    print("FAILED", status, url)
