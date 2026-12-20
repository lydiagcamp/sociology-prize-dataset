"""Step 2b. Compare the saved European prize pages with data/articles.csv. Changes no data.

Usage, from the project root:  python3 code/02b_compare_european_winners.py YYYY-MM-DD
Writes data/02_apply_rules/comparison_<date>/european_comparison.csv: every European article in the data, with the
prize year and text found on the page. Then prints page lines that match no
article, so that missing winners can be spotted by eye.
"""
import csv
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from bs4 import BeautifulSoup

folder = Path("data/01_winner_pages/european") / sys.argv[1]
out = Path("data/02_apply_rules") / f"comparison_{sys.argv[1]}"
out.mkdir(parents=True, exist_ok=True)
FILES = {"bsa_sage": ["bsa_sage_current.html", "bsa_sage_archive.html"], "esr_best": ["esr_best_article.html", "news_esr_2026.html", "news_esr_2018.html"],
         "sase_ser": ["sase_ser_best_article.html"], "bjs_prize": ["bjs_prize.html", "bjs_news.html", "news_bjs_2020.html"],
         "eas_publication": ["eas_publication_prize.html"]}
HEADING = re.compile(r"^(?:The )?(20\d\d)(?: (?:Winners?|Co-Winners?|Prize|Nominees).*)?$", re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def lines(name):
    """Yield [year, text] for each line, stopping a year at its list of nominees."""
    soup = BeautifulSoup((folder / name).read_bytes(), "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()
    if name.startswith("eas_"):  # this site splits words and years over several tags
        for tag in soup(["span", "a"]):
            tag.unwrap()
        soup.smooth()
    # News pages cover one prize year, given in the file name.
    year = name[-9:-5] if name.startswith("news_") else ""
    for text in soup.get_text("\n").split("\n"):
        text = " ".join(text.split())
        if not text:
            continue
        m = None if name.startswith("news_") else HEADING.match(text)
        if m:
            year = "" if "nominee" in text.lower() else m[1]
        elif year:
            yield [year, text]


def score(title, text):
    a, b = norm(title), norm(text)
    if not b or len(b) < 10:
        return 0
    if a in b or (len(b) > 25 and b in a):
        return 1
    return SequenceMatcher(None, a, b).ratio()


with open("data/articles.csv", encoding="utf-8-sig") as f:
    articles = [r for r in csv.DictReader(f) if r["ASA"] == "0"]
result = []
for prefix, names in FILES.items():
    page = [x for n in names for x in lines(n)]
    used = set()
    for r in (a for a in articles if a["Award_ID"].startswith(prefix)):
        # A title can be split over two or three lines of the page.
        best = max(((score(r["Title"], " ".join(t for _, t in page[i:i + n])), -n, i)
                    for i in range(len(page)) for n in (1, 2, 3)), default=(0, 0, 0))
        s, n, i = best
        ok = s >= 0.8
        if ok:
            used.update(range(i, i - n))
        result.append({"Award_ID": r["Award_ID"], "Title": r["Title"], "Year_Won": r["Year_Won"],
                       "On_Page": "yes" if ok else "NO", "Page_Year": page[i][0] if ok else "",
                       "Score": f"{s:.2f}", "Page_Text": " ".join(t for _, t in page[i:i - n])})
    print(f"\n== {prefix}: page lines that match no article")
    for i, (y, t) in enumerate(page):
        if i not in used and len(t) > 30:
            print(y, "|", t[:170])

with open(out / "european_comparison.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(result[0]))
    w.writeheader()
    w.writerows(result)
print("\nArticles in data:", len(result), "| found on page:", sum(r["On_Page"] == "yes" for r in result))
for r in result:
    if r["On_Page"] == "NO" or (r["Page_Year"] != r["Year_Won"]):
        print("CHECK", r["Award_ID"], r["Year_Won"], "page", r["Page_Year"] or "-", r["Score"], "|", r["Title"][:90], "|", r["Page_Text"][:80])
