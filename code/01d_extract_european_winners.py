"""Step 1d. Extract every listed winner from the saved European prize pages.

Usage, from the project root:  python3 code/01d_extract_european_winners.py YYYY-MM-DD
Reads data/01_winner_pages/european/<date>/*.html. Never reads data/articles.csv.
Writes extracted_winners.csv in the same folder, with the same columns as the
ASA file from step 1c.

Each prize has its own page layout, so each has its own function below. A
winner that is only named in a news story is read with a pattern in NEWS. The
script stops if a page or pattern yields nothing, because that means a page
has changed.
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup

FIELDS = ["Award_ID", "Page_Heading", "Year_Won", "Rank", "Type", "Authors", "Author_Count",
          "Title", "Citation", "Journal", "Year_Published", "Flags", "File", "Raw_Text"]
YEAR = r"(?:19|20)\d\d"
BSA = {"cultural sociology": ("bsa_sage_cultural", "Cultural Sociology"),
       "sociological research online": ("bsa_sage_sro", "Sociological Research Online"),
       "sociology": ("bsa_sage_sociology", "Sociology"),
       "work employment and society": ("bsa_sage_wes", "Work, Employment and Society")}
# Volume, issue and pages printed straight after a title, e.g. ", 49.3: 407" or ", Vol 15, Issue 2"
TAIL = re.compile(r",? (?:\d+ ?[.:(] ?\d+\)?(?:[:,] ?\d+)*|Vol\.? \d+.*)$")
# (file, award, year, rank, pattern). Patterns run on the page text with spaces collapsed.
NEWS = [
    ("news_esr_2026.html", "esr_best_article", "2026", "Winner",
     r"was presented to (?P<a>.+?) for (?:her|his|their) paper “ ?(?P<t>.+?)”"),
    ("news_esr_2026.html", "esr_best_article", "2026", "Runner-up",
     r"alphabetical order\): (?P<a>.+?) for “ ?(?P<t>.+?)”"),
    ("news_esr_2026.html", "esr_best_article", "2026", "Runner-up",
     r"alphabetical order\): .+?” ?(?P<a>.+?) for “ ?(?P<t>.+?)”"),
    ("news_esr_2018.html", "esr_best_article", "2018", "Runner-up",
     r"(?P<a>Jon Rogstad has together with .+?) won second place .+? online: ?(?P<t>.+?minorities)"),
    ("bjs_news.html", "bjs_prize", "2018", "Winner",
     r"This year’s prize goes to (?P<a>.+?), Professor .+? June 2018, \" ?(?P<t>.+?) ?\""),
    ("news_bjs_2020.html", "bjs_prize", "2020", "Winner",
     r"Sociology Dr (?P<a>.+?) from the University .+?The paper, ‘ ?(?P<t>.+?) ?’"),
]


def clean(s):
    return re.sub(r"\s+", " ", s.replace("\u200b", "").replace("\u2010", "-")).strip()


def read_names(text):
    """Return names as 'First Last'. Turns 'Horn, Alexander' and 'Voss, D.' round."""
    text = re.sub(r"\([^)]*\)", "", text)
    text = re.sub(r"\bet al\b\.?", "", text)
    text = re.sub(r"\bhas together with\b", ",", text)
    bits = re.split(r"(,|;|&|\band\b)", text)
    initials = re.compile(r"^(?:[A-Z]\.? ?-?)+$")
    parts = []  # (name, separator after it)
    for bit, sep in zip(bits[::2], bits[1::2] + [""]):
        bit = re.sub(r"^Dr ", "", clean(bit).strip(" :-"))
        if not re.search(r"\b[A-Z]\.$", bit):
            bit = bit.strip(" .:-")
        if bit:
            parts.append((bit, sep))
        elif parts and sep:
            parts[-1] = (parts[-1][0], sep)
    names, i = [], 0
    while i < len(parts):
        name, sep = parts[i]
        nxt = parts[i + 1][0] if i + 1 < len(parts) else ""
        if nxt and sep == "," and (initials.match(nxt) or " " not in name):
            names.append(f"{nxt} {name}")
            i += 2
        else:
            names.append(name)
            i += 1
    return names


def row(award, heading, year, rank, authors, title, citation, journal, file, raw, flags=()):
    flags = list(flags)
    names = read_names(authors)
    if re.search(r"\bet al\b", authors):
        flags.append("author list shortened on page")
    if not names:
        flags.append("no author read")
    if any(" " not in n for n in names):
        flags.append("author name incomplete on page")
    published = re.findall(rf"\(({YEAR})\)|\b({YEAR}) article|\. ({YEAR})\.", authors + " " + citation)
    return dict(zip(FIELDS, [award, heading, year, rank, "article", "; ".join(names), len(names),
                             clean(title).strip(" ,.*"), clean(citation).strip(" ,.;"), journal,
                             "".join(published[0]) if published else "", "; ".join(flags), file, clean(raw)]))


def load(path):
    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()
    return soup


def leaves(soup):
    return [e for e in soup.find_all(["h1", "h2", "h3", "h4", "h5", "p", "li", "td"])
            if not e.find(["p", "li", "td"])]


def bsa(soup, file):
    year, prize, heading = "", None, ""
    for el in leaves(soup):
        raw = clean(el.get_text(" "))
        m = re.fullmatch(rf"(?:The )?({YEAR}) (Winners|Prize|Nominees)", raw)
        if m:
            year, prize, heading = (m[1] if m[2] != "Nominees" else ""), None, raw
            continue
        if year == "2009":  # laid out differently: see bsa_2009
            yield from bsa_2009(soup, file)
            return
        if not year or not raw or raw.startswith("*"):
            continue
        # The journal is named on its own line, or in bold at the start of the entry.
        bold = el.find("strong")
        first = clean(bold.get_text()) if bold else raw
        key = re.sub(r"^For |\(.*?\)|-? ?joint winners", "", first, flags=re.I).replace("&", "and")
        key = clean(re.sub(r"[^a-z ]", "", key.lower()))
        if key in BSA:
            prize = BSA[key]
            if len(raw) < len(first) + 20:
                continue
            for b in el.find_all("strong"):  # the journal name can be split over two tags
                if clean(b.get_text()) and clean(b.get_text()) in first + " - JOINT WINNERS":
                    b.decompose()
        elif re.fullmatch(r"joint winners:?", raw, re.I):
            continue
        links = [x for x in el.find_all("a") if len(clean(x.get_text())) > 12]
        # The title is the link; a few early years use bold instead.
        mark = links[0] if links else el.find("strong")
        if not mark or not prize:
            raise SystemExit(f"{file}: cannot read {year} entry: {raw[:100]}")
        title = mark.get_text()
        before, after = el.get_text().split(title, 1)
        if not clean(before):
            inner = mark.find("span")
            if inner:  # authors inside the link
                before, title = inner.get_text(), title.replace(inner.get_text(), "", 1)
            else:
                raise SystemExit(f"{file}: cannot read {year} entry: {raw[:150]}")
        tail = TAIL.search(clean(title))
        if tail:
            title, after = clean(title)[:tail.start()], tail[0] + after
        yield row(prize[0], heading, year, "Winner", re.sub(rf"\({YEAR}\)", "", before), title,
                  " ".join(re.findall(rf"\({YEAR}\)", before)) + " " + after, prize[1], file, raw)


def bsa_2009(soup, file):
    """Title in italics, then 'by Author, Journal, Volume ...'."""
    text = clean(soup.get_text(" ").split("The 2009 Prize")[1])
    for em in soup.find_all("em"):
        title = clean(em.get_text(" "))
        m = re.match(r" ?by (.+?)(?:, University.+?)? (Sociological Research Online|Cultural Sociology|Sociology|"
                     r"Work Employment and Society), (Volume \d+, No\. \d+(?:, pp\. [\d-]+)?)",
                     text.split(title, 1)[1]) if len(title) > 12 and title in text else None
        if m:
            award, journal = BSA[m[2].lower()]
            yield row(award, "The 2009 Prize", "2009", "Winner", m[1], title, m[3], journal, file, title + m[0])


def esr(soup, file):
    journal, heading = "European Sociological Review", "Winners of ESR Best Article of the Year Prize"
    year, rank = "", "Winner"
    for el in leaves(soup):
        raw = clean(el.get_text(" "))
        if re.fullmatch(YEAR, raw):
            year, rank = raw, "Winner"
        elif not year:
            continue
        elif raw.startswith("RUNNER-UP"):
            rank = "Runner-up"
        elif el.name == "td":
            for br in el.find_all("br"):
                br.replace_with("\n")
            rank, authors = "Winner", ""
            # Winner: names on one line, title on the next. Runners-up: both on one line.
            for line in filter(None, map(clean, el.get_text().split("\n"))):
                if line.startswith("WINNER"):
                    line = clean(line[7:])
                    if not line:
                        continue
                if line.startswith("RUNNER"):
                    rank = "Runner-up"
                elif rank == "Winner" and not authors:
                    authors = line
                elif rank == "Winner":
                    names, _, rest = re.sub(r",? for (his|her|their)", "|", authors).partition("|")
                    yield row("esr_best_article", heading, year, rank, names, line, rest, journal, file,
                              f"{authors} {line}")
                else:
                    title = next(clean(e.get_text()) for e in el.find_all(["em", "a"])
                                 if len(clean(e.get_text())) > 12 and clean(e.get_text()).strip(" .") in line)
                    yield row("esr_best_article", heading, year, rank, line.split(title)[0], title, "",
                              journal, file, line)
            year = ""
        else:
            m = re.match(r"(.+?) ?[“](.+?)[”“]$", raw)
            if m:
                yield row("esr_best_article", heading, year, rank, m[1], m[2], "", journal, file, raw)


def sase(soup, file):
    year, heading, rank = "", "", "Winner"
    for el in leaves(soup):
        raw = clean(el.get_text())
        m = re.match(rf"({YEAR}) Winner", raw)
        if m:
            year, heading = m[1], raw
        elif not year or not raw:
            continue
        elif re.match(r"(Co-)?Winners?:", raw):
            rank = "Winner"
        elif raw.startswith("Honorable Mention"):
            rank = "Honorable Mention"
        else:
            for pattern in (r"“ ?(?P<t>.+?) ?” ?\((?P<c>.+?\): ?[\d–-]+)\), by (?P<a>.+)",
                            rf"(?P<a>.+?)\. (?P<y>{YEAR})\. “(?P<t>.+?)” ?(?P<c>.+)",
                            rf"(?P<a>.+?) \((?P<y>{YEAR})\)\. (?P<t>.+?)\. (?P<c>Socio-Economic Review.+)"):
                m = re.match(pattern, raw)
                if m:
                    published = m.groupdict().get("y")
                    yield row("sase_ser_best_article", heading, year, rank, m["a"], m["t"],
                              (f"({published}) " if published else "") + m["c"], "Socio-Economic Review", file, raw)
                    break


def bjs(soup, file):
    """The page lists the BJS Prize first, newest to oldest, then the Early
    Career Prize. The years going up again marks the start of the second list."""
    last, seen = 9999, ""
    for el in leaves(soup):
        raw = clean(el.get_text())
        if re.fullmatch(YEAR, raw):
            seen = raw
            continue
        m = re.match(rf"(?:({YEAR}): A|.*\ba)warded to (.+?) for (?:their|his|her) paper \"(.+)\"\.", raw)
        if not m:
            continue
        year = m[1] or seen
        if int(year) > last:
            return
        last = int(year)
        yield row("bjs_prize", "BJS Prize", year, "Winner", m[2], m[3], "", "British Journal of Sociology", file, raw)


def climate(soup, file):
    """Numbered lists under '<year> Prize Winners'. The journal is in italics;
    the title sits between the authors (or the year) and the journal."""
    year, heading, rank = "", "", "Winner"
    for el in leaves(soup):
        raw = clean(el.get_text(" ")).split("View from the judges")[0]
        m = re.fullmatch(rf"({YEAR}) Prize winners", raw, re.I)
        if m:
            year, heading, rank = m[1], raw, "Winner"
        elif "for commendation" in raw:
            rank = "Honorable Mention"
        elif raw.startswith("Special Recognition"):
            m = re.match(r"Special Recognition is given to (.+?)'s paper in (.+?) entitled '(.+?)' with", raw)
            yield row("bsa_climate_article", heading, year, "Honorable Mention", m[1], m[3], "", m[2], file, m[0])
        elif year and el.name == "li" and el.find("em"):
            mark = el.find("em")
            journal = clean(mark.get_text(" "))
            mark.replace_with("\n@@\n")  # split here: a title can contain the journal's name
            before, after = clean(el.get_text(" ")).split("View from the judges")[0].split("@@", 1)
            m = (re.match(rf"(.+?) ?\(?({YEAR})\)?[.,]? (.+)", before) or re.match(r"(.+?) ?()('.+)", before))
            if not m:
                raise SystemExit(f"{file}: cannot read {year} entry: {raw[:100]}")
            authors = re.sub(r" for( her article)?,?$", "", m[1].strip())
            title = re.sub(r"published in$", "", m[3].strip()).strip(" ,.")
            title = re.sub(r"^['\"](.+)['’\"]$", r"\1", title)
            yield row("bsa_climate_article", heading, year, rank, re.sub(r"\bet$", "et al", authors), title,
                      (f"({m[2]}) " if m[2] else "") + after, journal.strip(" ,"), file, raw)


def eas(soup, file):
    """Each winner is a year (h1), the authors (h3) and the citation (p). The prize
    can go to a book: an entry without a volume number is marked as one."""
    year, authors = "", ""
    for el in leaves(soup):
        raw = clean(el.get_text())
        if el.name == "h1":
            year = raw if re.fullmatch(YEAR, raw) else ""
        elif year and el.name == "h3":
            authors = raw
        elif year and authors and el.name == "p" and raw:
            m = re.match(rf"[\"“](?P<t>.+)[\"”]\.? (?P<j>.+?),? (?P<y>{YEAR})\b[.,]* ?(?P<c>.*)", raw)
            if not m:
                raise SystemExit(f"{file}: cannot read {year} entry: {raw[:100]}")
            book = "Vol." not in m["c"]
            yield row("eas_publication_prize", year, year, "Winner", authors, m["t"], f"({m['y']}) {m['c']}",
                      "" if book else m["j"], file, f"{authors} {raw}") | {"Type": "book" if book else "article"}
            authors = ""


def main():
    folder = Path("data/01_winner_pages/european") / sys.argv[1]
    rows = []
    for file, read in [("bsa_sage_current.html", bsa), ("bsa_sage_archive.html", bsa),
                       ("esr_best_article.html", esr), ("sase_ser_best_article.html", sase),
                       ("bjs_prize.html", bjs), ("bsa_climate_article.html", climate),
                       ("eas_publication_prize.html", eas)]:
        found = list(read(load(folder / file), file))
        if not found:
            raise SystemExit(f"{file}: no winners read; the page layout has changed")
        rows += found
    for file, award, year, rank, pattern in NEWS:
        m = re.search(pattern, clean(load(folder / file).get_text(" ")))
        if not m:
            raise SystemExit(f"{file}: {year} {rank} not found; the page text has changed")
        journal = "European Sociological Review" if award.startswith("esr") else "British Journal of Sociology"
        rows.append(row(award, "News story", year, rank, m["a"], m["t"], "", journal, file, m[0]))

    with open(folder / "extracted_winners.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "entries:", dict(Counter(r["Award_ID"] for r in rows)))
    for r in rows:
        if r["Flags"]:
            print("CHECK", r["Award_ID"], r["Year_Won"], r["Flags"], "|", r["Raw_Text"][:100])


if __name__ == "__main__":
    main()
