"""Step 8b: turn the downloaded articles into plain text and check each one.

    data/08_methods/pdf/*.pdf  -> data/08_methods/text/*.txt   (pdftotext, from poppler)
    data/08_methods/xml/*.xml  -> data/08_methods/text/*.txt   (the article body from Europe PMC)

Only files without a text file yet are converted, so it can be run again when
more PDFs arrive. The texts are copyrighted and git-ignored.

Then every text is checked, and the result goes in the repo:
    data/08_methods/text_check.csv
        DOI, File, Words, Title_Words_Found, Status
    Status is "ok", or says what looks wrong:
        "few words"       under 2,000 words: maybe a scan, a cover page or an erratum
        "title not found" under 60% of the title's words in the first 3,000 words:
                          maybe a different paper

Usage: python3 code/build/08b_convert_to_text.py   (needs pdftotext: brew install poppler)
"""

import csv
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTICLES = ROOT / "data/articles.csv"
OUT = ROOT / "data/08_methods"
PDF_DIR, XML_DIR, TEXT_DIR = OUT / "pdf", OUT / "xml", OUT / "text"
CHECK = OUT / "text_check.csv"
MIN_WORDS = 2000
MIN_TITLE_SHARE = 0.6


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def pdf_to_text(path):
    result = subprocess.run(["pdftotext", "-enc", "UTF-8", str(path), "-"],
                            capture_output=True, text=True)
    return result.stdout


def xml_to_text(path):
    """Title, abstract and body of a JATS article, one paragraph per line."""
    root = ET.parse(path).getroot()
    parts = []
    for tag in ("article-title", "abstract", "body"):
        for node in root.iter(tag):
            for block in node.iter():
                if block.tag in ("article-title", "title", "p"):
                    line = " ".join("".join(block.itertext()).split())
                    if line:
                        parts.append(line)
            if tag == "article-title":
                break  # only the article's own title
    return "\n\n".join(parts)


def main():
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    with open(ARTICLES, newline="") as f:
        titles = {}
        for r in csv.DictReader(f):
            if r["DOI"]:
                titles.setdefault(r["DOI"].lower(), r["Title"])

    files = sorted(PDF_DIR.glob("*.pdf")) + sorted(XML_DIR.glob("*.xml"))
    made = 0
    for path in files:
        out = TEXT_DIR / (path.stem + ".txt")
        if out.exists():
            continue
        text = pdf_to_text(path) if path.suffix == ".pdf" else xml_to_text(path)
        out.write_text(text, encoding="utf-8")
        made += 1

    stem_to_doi = {d.replace("/", "_").replace(":", "_"): d for d in titles}
    rows = []
    for path in files:
        doi = stem_to_doi[path.stem]
        text = (TEXT_DIR / (path.stem + ".txt")).read_text(encoding="utf-8")
        all_words = words(text)
        start = set(all_words[:3000])
        title = [w for w in words(titles[doi]) if len(w) > 3] or words(titles[doi])
        share = sum(w in start for w in title) / len(title)
        if len(all_words) < MIN_WORDS:
            status = "few words"
        elif share < MIN_TITLE_SHARE:
            status = "title not found"
        else:
            status = "ok"
        rows.append({"DOI": doi, "File": f"{path.parent.name}/{path.name}",
                     "Words": len(all_words), "Title_Words_Found": round(share, 2),
                     "Status": status})

    with open(CHECK, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["DOI", "File", "Words", "Title_Words_Found", "Status"])
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["DOI"]))
    counts = {}
    for r in rows:
        counts[r["Status"]] = counts.get(r["Status"], 0) + 1
    print(f"Converted {made} new files; {len(rows)} texts in all of {len(titles)} articles: {counts}")


if __name__ == "__main__":
    main()
