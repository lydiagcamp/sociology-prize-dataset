"""Step 8b: download, through NYU's subscriptions, the articles of publishers
whose sites let a script fetch the PDF: Springer, Cambridge and Project MUSE.

Turn on the NYU VPN with "2 - All Traffic" first: the publishers recognise NYU
by where the connection comes from. The script stops if the connection is not NYU's.

For each article still without a file, it opens the DOI's page, reads the PDF
link the publisher puts there for reference managers (citation_pdf_url), and
keeps the file if it really is a PDF. One article every 3 seconds.

Same folders as step 8a: the PDFs go in data/08_methods/pdf/ (git-ignored),
and data/08_methods/pdf_sources.csv records where each came from.

Usage: python3 code/build/08b_download_through_nyu.py
"""

import csv
import importlib.util
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "step8a", ROOT / "code/build/08a_download_open_access.py")
step8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step8a)

PUBLISHERS = {"10.1007": "Springer", "10.1017": "Cambridge", "10.1353": "Project MUSE"}
HEADERS = step8a.HEADERS
PAUSE = 3.0
PDF_LINK = [r'name="citation_pdf_url"\s+content="([^"]+)"',
            r'content="([^"]+)"\s+name="citation_pdf_url"']


def on_nyu_network():
    try:
        org = requests.get("https://ipinfo.io/org", headers=HEADERS, timeout=30).text
    except requests.RequestException:
        return False
    return "New York University" in org


def pdf_link(doi):
    try:
        page = requests.get("https://doi.org/" + doi, headers=HEADERS, timeout=60)
    except requests.RequestException:
        return None
    for pattern in PDF_LINK:
        m = re.search(pattern, page.text)
        if m:
            return m.group(1).replace("&amp;", "&")
    return None


def main():
    if not on_nyu_network():
        raise SystemExit("Not on NYU's network: connect the VPN with '2 - All Traffic' first.")
    with open(step8a.ARTICLES, newline="") as f:
        dois = sorted({r["DOI"].lower() for r in csv.DictReader(f) if r["DOI"]})
    todo = [d for d in dois if d.split("/")[0] in PUBLISHERS and not step8a.has_file(d)]
    sources = step8a.load_sources()
    print(f"{len(todo)} Springer, Cambridge and Project MUSE articles without a file")

    got, failed = 0, []
    for doi in todo:
        url = pdf_link(doi)
        time.sleep(PAUSE)
        pdf = step8a.download(url) if url else None
        if pdf:
            step8a.PDF_DIR.joinpath(step8a.file_name(doi)).write_bytes(pdf)
            name = PUBLISHERS[doi.split("/")[0]]
            sources[doi] = step8a.record(doi, f"NYU access: {name}", url, pdf)
            got += 1
            time.sleep(PAUSE)
        else:
            failed.append(doi)
    step8a.save_sources(sources)
    print(f"Downloaded {got}; not found {len(failed)}")
    for doi in failed:
        print("  ", doi)


if __name__ == "__main__":
    main()
