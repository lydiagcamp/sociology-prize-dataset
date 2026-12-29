"""Step 8c: turn the downloaded articles into plain text, one file per article, and check each one.

    data/08_methods/pdf/*.pdf    -> data/08_methods/text/*.txt   (PyMuPDF, block by block)
    data/08_methods/xml/*.xml    -> data/08_methods/text/*.txt   (title, abstract and body of the JATS file)
    data/08_methods/html/*.html  -> data/08_methods/text/*.txt   (web copies)

A file is named after the article's DOI (10.1086/123 -> 10.1086_123), or nodoi_<surname>_<year>
for the few articles without a DOI. The texts are copyrighted and git-ignored.

Light cleaning, nothing else is removed (the reference list is kept):
    - the JSTOR cover page
    - download stamps ("This content downloaded from ...", "Downloaded from ...")
    - running headers and footers: short blocks that repeat on at least a quarter of the pages
      (digits ignored, so "217 American Journal of Sociology" and "219 ..." count as the same)
    - plot markers read as letters: a block that is one letter ("G", "G G G"), when the article has 50 or more
      such blocks of that letter (the dots of a scatterplot)
    - page numbers standing alone, and blocks with no letters or digits (dotted rules, stray punctuation)
    - words hyphenated across a line break are rejoined ("organiza- tion" -> "organization"),
      but the hyphen is kept when the hyphenated form is the one used elsewhere in all the texts
      ("self-esteem")
Each removed block is written to data/08_methods/text_removed/<file>.txt so the cleaning can be checked.

Each text's fingerprint (SHA-256) goes in the repo: data/08_methods/text_SHA256SUMS.txt. The texts can't be
shared, but anyone who makes their own can compare: run "shasum -a 256 -c text_SHA256SUMS.txt" in data/08_methods/.

Checks, one row per article, go in the repo: data/08_methods/text_check.csv
    Key, DOI, File, Extractor, Pages, Words, Title_Found, Agreement, Removed_Share, Garbled_Share, Empty_Pages, Status
    Extractor       pymupdf; ocr for scans and broken fonts (Tesseract); pdftotext for PDFs stored one
                    word fragment at a time; or xml / html
    Title_Found     share of the title's words found in the first 3,000 words
    Agreement       share of the letters that a second program (pdftotext) also finds in the PDF
                    (letters, not words, because the two programs space words differently)
    Removed_Share   share of the words removed by the cleaning, download stamps not counted
    Garbled_Share   share of characters that are not letters, digits, spaces or ordinary punctuation
    Empty_Pages     pages with no text (figures, tables as images, or a scan)
    Status          "ok", or what looks wrong:
        "few words"        under 2,000 words: a scan, or a short piece
        "title not found"  under 60% of the title's words: maybe a different paper
        "low agreement"    under 90% agreement: text missing or scrambled
        "much removed"     over 15% of the words removed: the cleaning may have cut real text
        "garbled"          over 2% odd characters: broken fonts
        "stamp left"       a download stamp is still in the text

Usage: python3 code/build/08c_convert_to_text.py
       (needs PyMuPDF, pdftotext and Tesseract: brew install poppler tesseract)
Every text is made again on each run.
"""

import csv
import hashlib
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from html import unescape
from pathlib import Path

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[2]
ARTICLES = ROOT / "data/05_institutions/articles_without_methods.csv"
OUT = ROOT / "data/08_methods"
TEXT_DIR, REMOVED_DIR = OUT / "text", OUT / "text_removed"
CHECK = OUT / "text_check.csv"
FINGERPRINTS = OUT / "text_SHA256SUMS.txt"

MIN_WORDS, MIN_TITLE, MIN_AGREEMENT, MAX_REMOVED, MAX_GARBLED = 2000, 0.6, 0.9, 0.15, 0.02
REPEAT_SHARE, REPEAT_MAX_CHARS = 0.25, 250
MIN_PLOT_MARKERS = 50
MIN_LETTERS_PER_PAGE = 500

STAMPS = re.compile(
    r"this content downloaded from|all use subject to https?://about\.jstor\.org"
    r"|content downloaded on .* use subject to|\bdownloaded from https?://|\bdownloaded from [a-z0-9.-]+\.(com|org|edu)"
    r"|\bdownloaded by \[|see the terms and conditions \(https://onlinelibrary\.wiley\.com",
    re.I)
JSTOR_COVER = re.compile(r"JSTOR is a not-for-profit|Your use of the JSTOR archive|Accessibility support: This file", re.I)
PAGE_NUMBER = re.compile(r"^\W*(page\s*)?\d{1,4}\W*$", re.I)
ODD_CHARS = re.compile(r"[^\w\s.,;:!?'\"()\[\]{}%&$#@*/+=<>|\\~^`_\-–—‘’“”…·•§°±×÷€£¥©®™−′″˜]")
INVISIBLE = re.compile("[\u00ad\u200b\u200c\u200d\ufeff]")  # soft hyphens and zero-width spaces


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def file_key(r):
    if r["DOI"]:
        return r["DOI"].lower().replace("/", "_").replace(":", "_")
    return f"nodoi_{r['Author_1'].split()[-1].lower()}_{r['Year_Published']}"


def norm(block):
    return re.sub(r"\s+", " ", re.sub(r"\d+", "#", block.lower())).strip()


def pdf_blocks(path):
    """The text blocks of each page, each block on one line, with the JSTOR cover page removed.

    A block printed twice at the same place (some JSTOR scans carry their text layer twice) is kept once.
    When a PDF has almost no readable letters (a scan, or a font that comes out as symbols), its pages
    are read with OCR instead.
    When a PDF stores its text one word or fragment at a time (the median block with words in it has a
    single word), its blocks
    are useless as paragraphs, so pdftotext's paragraphs are used instead for that file.
    """
    doc = fitz.open(path)
    pages, sizes = [], []
    for page in doc:
        seen, blocks = set(), []
        for b in page.get_text("blocks"):
            text = " ".join(b[4].split())
            key = (round(b[0]), round(b[1]), text)
            if b[6] == 0 and text and key not in seen:
                seen.add(key)
                blocks.append(text)
                if re.search(r"[A-Za-z]{3}", text):  # chart numbers and labels don't count
                    sizes.append(len(text.split()))
        pages.append(blocks)
    extractor = "pymupdf"
    raw = " ".join(b for p in pages for b in p)
    readable = len(re.findall(r"[A-Za-z]", raw)) - len(ODD_CHARS.findall(raw))
    if readable < MIN_LETTERS_PER_PAGE * len(doc):  # a scan, or a broken font
        extractor = "ocr"
        pages = [paragraphs(ocr_page(page)) for page in doc]
    elif sizes and sorted(sizes)[len(sizes) // 2] < 2:
        extractor = "pdftotext"
        out = subprocess.run(["pdftotext", "-enc", "UTF-8", str(path), "-"], capture_output=True, text=True).stdout
        pages = [paragraphs(page) for page in out.split("\f")[:len(doc)]]
    cover = len(pages) > 1 and bool(JSTOR_COVER.search(" ".join(pages[0])))
    return pages[1:] if cover else pages, len(doc), cover, extractor


def paragraphs(page_text):
    return [" ".join(par.split()) for par in re.split(r"\n\s*\n", page_text) if par.strip()]


def ocr_page(page):
    """Read a page image with Tesseract (brew install tesseract), at 300 dpi."""
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "page.png"
        page.get_pixmap(dpi=300).save(image)
        return subprocess.run(["tesseract", str(image), "-"], capture_output=True, text=True).stdout


def lone_letter(block):
    """The letter of a block that is only one letter, once or repeated ("G", "G G G"); otherwise None."""
    letters_in = set(block.split())
    letter = letters_in.pop() if len(letters_in) == 1 else ""
    return letter if len(letter) == 1 and letter.isalpha() else None


def clean_pages(pages):
    """Drop stamps, repeated headers and footers, plot markers and page numbers. Returns kept and removed blocks."""
    n = len(pages)
    seen = Counter(k for p in pages for k in {norm(b) for b in p if len(b) <= REPEAT_MAX_CHARS})
    repeated = {k for k, c in seen.items() if n >= 4 and c >= 3 and c >= REPEAT_SHARE * n}
    lone = Counter(lone_letter(b) for p in pages for b in p)
    markers = {k for k, c in lone.items() if k and c >= MIN_PLOT_MARKERS}
    kept, removed = [], []
    for p in pages:
        for b in p:
            if STAMPS.search(b) or PAGE_NUMBER.match(b) or norm(b) in repeated \
                    or lone_letter(b) in markers or not re.search(r"\w", b):
                removed.append(b)
            else:
                kept.append(b)
    return kept, removed


def xml_text(path):
    """Title, abstract and body of a JATS article, one paragraph per line."""
    root = ET.parse(path).getroot()
    parts = []
    for tag in ("article-title", "abstract", "body", "back"):
        for node in root.iter(tag):
            for block in node.iter():
                if block.tag in ("article-title", "title", "p", "mixed-citation", "element-citation"):
                    line = " ".join("".join(block.itertext()).split())
                    if line:
                        parts.append(line)
            if tag == "article-title":
                break  # only the article's own title
    return parts


def html_text(path):
    s = Path(path).read_text(encoding="utf-8", errors="replace")
    s = re.sub(r"(?is)<(script|style|title).*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</li>", "\n", s)
    s = unescape(re.sub(r"<[^>]+>", " ", s))
    return [" ".join(line.split()) for line in s.split("\n") if line.strip()]


HYPHEN = re.compile(r"\b([A-Za-z]+)- ([a-z]+)\b")


def dehyphenate(text, vocab):
    def join(m):
        a, b = m.group(1), m.group(2)
        if vocab[f"{a.lower()}-{b}"] > vocab[(a + b).lower()]:
            return f"{a}-{b}"
        return a + b
    return HYPHEN.sub(join, text)


def letters(text):
    """Letters only, ignoring spaces, so that the two programs' different word spacing doesn't matter."""
    return Counter(re.findall(r"[a-z]", text.lower()))


def pdftotext_letters(path):
    out = subprocess.run(["pdftotext", "-enc", "UTF-8", str(path), "-"], capture_output=True, text=True).stdout
    return letters(out)


def main():
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    REMOVED_DIR.mkdir(parents=True, exist_ok=True)
    articles = {}
    with open(ARTICLES, newline="") as f:
        for r in csv.DictReader(f):
            articles.setdefault(file_key(r), r)

    # 1. extract every article
    docs = {}
    for key, r in sorted(articles.items()):
        for folder, ext in (("pdf", "pdf"), ("xml", "xml"), ("html", "html")):
            path = OUT / folder / f"{key}.{ext}"
            if path.exists():
                break
        else:
            docs[key] = {"r": r, "path": None}
            continue
        d = {"r": r, "path": path, "pages": "", "empty": "", "cover": False, "extractor": ext, "removed": []}
        if ext == "pdf":
            pages, d["pages"], d["cover"], d["extractor"] = pdf_blocks(path)
            d["empty"] = sum(1 for p in pages if sum(len(b) for b in p) < 20)
            d["kept"], d["removed"] = clean_pages(pages)
        else:
            d["kept"] = xml_text(path) if ext == "xml" else html_text(path)
        docs[key] = d

    # 2. rejoin hyphenated words, using the vocabulary of all the texts
    vocab = Counter()
    for d in docs.values():
        if d["path"]:
            text = " ".join(d["kept"])
            vocab.update(w.lower() for w in re.findall(r"\b[A-Za-z]+-[a-z]+\b|\b[A-Za-z]+\b", text))

    # 3. write the texts and check them
    rows, fingerprints = [], []
    for key, d in docs.items():
        r = d["r"]
        row = {"Key": key, "DOI": r["DOI"], "File": "", "Extractor": "", "Pages": "", "Words": 0, "Title_Found": "",
               "Agreement": "", "Removed_Share": "", "Garbled_Share": "", "Empty_Pages": ""}
        if not d["path"]:
            rows.append({**row, "Status": "no file"})
            continue
        text = "\n\n".join(dehyphenate(INVISIBLE.sub("", b.replace("\u00ad ", "")), vocab) for b in d["kept"]) + "\n"
        (TEXT_DIR / f"{key}.txt").write_text(text, encoding="utf-8")
        fingerprints.append(f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}  text/{key}.txt\n")
        (REMOVED_DIR / f"{key}.txt").write_text("\n".join(d["removed"]) + "\n", encoding="utf-8")

        w = words(text)
        title = [t for t in words(r["Title"]) if len(t) > 3] or words(r["Title"])
        start = set(w[:3000])
        title_found = sum(t in start for t in title) / len(title)
        removed_words = len(words(" ".join(b for b in d["removed"] if not STAMPS.search(b))))
        removed_share = removed_words / max(len(w) + removed_words, 1)
        chars = re.sub(r"\s", "", text)
        garbled = len(ODD_CHARS.findall(chars)) / max(len(chars), 1)
        agreement = ""
        if d["extractor"] == "pymupdf" and w:
            other = pdftotext_letters(d["path"])
            mine = letters(" ".join(d["kept"] + d["removed"]))
            agreement = sum(min(c, other[t]) for t, c in mine.items()) / max(sum(mine.values()), 1)

        flags = []
        if len(w) < MIN_WORDS:
            flags.append("few words")
        if title_found < MIN_TITLE:
            flags.append("title not found")
        if agreement != "" and agreement < MIN_AGREEMENT:
            flags.append("low agreement")
        if removed_share > MAX_REMOVED:
            flags.append("much removed")
        if garbled > MAX_GARBLED:
            flags.append("garbled")
        if STAMPS.search(text):
            flags.append("stamp left")
        rows.append({**row, "File": f"{d['path'].parent.name}/{d['path'].name}", "Pages": d["pages"],
                     "Extractor": d["extractor"],
                     "Words": len(w), "Title_Found": round(title_found, 2),
                     "Agreement": round(agreement, 3) if agreement != "" else "",
                     "Removed_Share": round(removed_share, 3), "Garbled_Share": round(garbled, 4),
                     "Empty_Pages": d["empty"], "Status": "; ".join(flags) or "ok"})

    with open(CHECK, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    FINGERPRINTS.write_text("".join(fingerprints))
    counts = Counter(s for r in rows for s in r["Status"].split("; "))
    print(f"{len(rows)} articles, {sum(r['Status'] != 'no file' for r in rows)} texts written: {dict(counts)}")


if __name__ == "__main__":
    main()
