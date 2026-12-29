"""Step 8a: download the free (open-access) copies of the articles.

For each DOI in data/05_institutions/articles_without_methods.csv, ask OpenAlex where a free copy is, try each
PDF link it lists, and keep the first file that really is a PDF. If none works
and the article is in PubMed Central, take its full text (XML) from Europe PMC's
official API instead.

The files are copyrighted, so they stay on this computer only:
    data/08_methods/pdf/            (git-ignored)
    data/08_methods/xml/            (git-ignored)
What goes in the repo is the record of where each one came from:
    data/08_methods/pdf_sources.csv (DOI, Source, URL, SHA256, Date)

Run it again at any time: it skips DOIs that already have a file.
Not part of run_all.py, because it needs the internet and its files are private.

Usage: python3 code/build/08a_download_open_access.py
"""

import csv
import datetime
import hashlib
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
ARTICLES = ROOT / "data/05_institutions/articles_without_methods.csv"
OUT = ROOT / "data/08_methods"
PDF_DIR = OUT / "pdf"
XML_DIR = OUT / "xml"
SOURCES = OUT / "pdf_sources.csv"
FIELDS = ["DOI", "Source", "URL", "SHA256", "Date"]
HEADERS = {"User-Agent": "bibliographic-check/1.0"}
PAUSE = 1.0  # seconds between downloads


def file_name(doi, ext="pdf"):
    """A DOI as a safe file name: 10.1177/0003122419 -> 10.1177_0003122419.pdf"""
    return doi.lower().replace("/", "_").replace(":", "_") + "." + ext


def has_file(doi):
    return (PDF_DIR / file_name(doi)).exists() or (XML_DIR / file_name(doi, "xml")).exists()


def load_sources():
    if not SOURCES.exists():
        return {}
    with open(SOURCES, newline="") as f:
        return {r["DOI"]: r for r in csv.DictReader(f)}


def save_sources(sources):
    with open(SOURCES, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for doi in sorted(sources):
            w.writerow(sources[doi])


def free_pdf_links(dois):
    """OpenAlex: DOI -> (list of (source name, pdf url), best copy first; PMC id or None)."""
    links = {}
    for i in range(0, len(dois), 50):
        batch = dois[i:i + 50]
        r = requests.get(
            "https://api.openalex.org/works",
            params={"filter": "doi:" + "|".join(batch), "per-page": 50,
                    "select": "doi,ids,best_oa_location,locations"},
            headers=HEADERS, timeout=60)
        r.raise_for_status()
        for work in r.json()["results"]:
            doi = work["doi"].replace("https://doi.org/", "").lower()
            found = []
            for loc in [work.get("best_oa_location")] + work.get("locations", []):
                if loc and loc.get("is_oa") and loc.get("pdf_url"):
                    name = (loc.get("source") or {}).get("display_name") or "unknown"
                    url = osf_link(loc["pdf_url"])
                    if url not in [u for _, u in found]:
                        found.append((name, url))
            pmcid = (work.get("ids") or {}).get("pmcid")
            if pmcid:
                # OpenAlex gives https://www.ncbi.nlm.nih.gov/pmc/articles/7805570
                pmcid = "PMC" + pmcid.rstrip("/").split("/")[-1].removeprefix("PMC")
            links[doi] = (found, pmcid)
        time.sleep(PAUSE)
    return links


def osf_link(url):
    """OSF gives a web page for https://osf.io/ab12c_v1/download but the file for
    https://osf.io/download/ab12c/."""
    if url.startswith("https://osf.io/") and url.endswith("/download"):
        file_id = url.split("/")[3].split("_")[0]
        return f"https://osf.io/download/{file_id}/"
    return url


def europe_pmc_xml(pmcid):
    """Full text from Europe PMC's API (open-access articles only), or None."""
    try:
        r = requests.get(
            f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML",
            headers=HEADERS, timeout=60)
    except requests.RequestException:
        return None
    if r.status_code == 200 and b"<body" in r.content:
        return r.content
    return None


def record(doi, source, url, content):
    return {"DOI": doi, "Source": source, "URL": url,
            "SHA256": hashlib.sha256(content).hexdigest(),
            "Date": datetime.date.today().isoformat()}


def download(url):
    """Return the bytes if the link gives a real PDF, else None."""
    try:
        r = requests.get(url, headers=HEADERS, timeout=60, allow_redirects=True)
    except requests.RequestException:
        return None
    if r.status_code == 200 and r.content[:5] == b"%PDF-":
        return r.content
    return None


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    XML_DIR.mkdir(parents=True, exist_ok=True)
    with open(ARTICLES, newline="") as f:
        dois = sorted({r["DOI"].lower() for r in csv.DictReader(f) if r["DOI"]})
    sources = load_sources()
    todo = [d for d in dois if not has_file(d)]
    print(f"{len(dois)} DOIs; {len(dois) - len(todo)} already have a file")

    links = free_pdf_links(todo)
    tried = got = 0
    for doi in todo:
        found, pmcid = links.get(doi, ([], None))
        if not found and not pmcid:
            continue
        tried += 1
        for name, url in found:
            pdf = download(url)
            time.sleep(PAUSE)
            if pdf:
                (PDF_DIR / file_name(doi)).write_bytes(pdf)
                sources[doi] = record(doi, f"open access: {name}", url, pdf)
                got += 1
                break
        if not has_file(doi) and pmcid:
            xml = europe_pmc_xml(pmcid)
            time.sleep(PAUSE)
            if xml:
                (XML_DIR / file_name(doi, "xml")).write_bytes(xml)
                url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
                sources[doi] = record(doi, "open access: Europe PMC (XML)", url, xml)
                got += 1
        if tried % 25 == 0:
            save_sources(sources)
            print(f"  tried {tried}, downloaded {got}")
    save_sources(sources)
    have = sum(has_file(d) for d in dois)
    print(f"Free copies listed for {tried}; downloaded {got}. "
          f"Files now: {have} of {len(dois)}; missing {len(dois) - have}.")


if __name__ == "__main__":
    main()
