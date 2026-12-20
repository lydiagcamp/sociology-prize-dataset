"""Step 1c. Extract every listed winner from the saved ASA award pages.

Usage, from the project root:  python3 code/01c_extract_asa_winners.py YYYY-MM-DD
Reads data/01_winner_pages/asa/<date>/*.html and data/00_prizes/asa_page_headings.csv, the list of
prize headings on those pages. A heading with an Award_ID is extracted; the
others are skipped. Never reads data/articles.csv, so the result can be
compared with it.

Writes data/01_winner_pages/asa/<date>/extracted_winners.csv, one row per listed work,
with the text exactly as printed on the page (Raw_Text) and the parts read
from it. Type is a guess from the citation's wording:
  article      quoted title followed by a journal
  chapter      quoted title followed by "in <book>" or a publisher
  article_unquoted  no quotation marks, but a journal volume such as 92(4);
                    authors and title stay together in Citation
  book         no quoted title, but a publisher
  title_only   quoted title, nothing after it
  no_title     only names are listed
  no_award     the page says no award was given
Flags lists anything that had to be repaired or could not be read.
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup

HEADINGS = Path("data/00_prizes/asa_page_headings.csv")
FIELDS = ["Award_ID", "Page_Heading", "Year_Won", "Rank", "Type", "Authors", "Author_Count",
          "Title", "Citation", "Journal", "Year_Published", "Flags", "File", "Raw_Text"]

YEAR = r"(?:19|20)\d\d"
QUOTES = "“”„\""
PUBLISHER = re.compile(r"\b(Press|Routledge|Publish\w*|Books|Wiley|Blackwell|Polity|Springer|Palgrave|"
                       r"Praeger|Ashgate|Earthscan|Sage Publications|Macmillan|Emerald|Zubaan|Norton|"
                       r"Penguin|Basic|Rowman|Erlbaum|Academic|Brill|Verso|Elsevier)\b", re.I)
VOLUME = re.compile(r"\d+ ?\(\d+([-–/]\d+)?\)")
RANK = re.compile(r"^\W*(Honorable Men?tions?|Runners?[- ]up|Co-?winners?|Winners?)\b\W*", re.I)
NO_AWARD = re.compile(r"\b(no award|not (given|awarded|presented)|no (winner|recipient))", re.I)
INSTITUTION = re.compile(r"\b(Universi\w*|Univ\w*|College|Institut\w*|School|Sciences?|Cent(er|re)|Centro|"
                         r"Academy|Academia Sinica|Foundation|Bureau|Department|Council|Laborator\w*|Hospital|Polytechnic\w*|"
                         r"Corporation|Research|MIT|UCLA|CUNY|SUNY|NYU|RAND|INSEAD|CNRS|HEC|ETH|KU|EHESS|"
                         r"Business|Economics|Technology|Technion|Observatoire|Program|Graduate|State|"
                         r"Emeritus|Professor|Microsoft|Google|Caltech|Virginia Tech|Georgia Tech)\b")
PLACE = re.compile(r"^(the )?(Los Angeles|San Diego|San Francisco|Santa (Barbara|Cruz)|Santa Cruz|New York|"
                   r"New Jersey|New Brunswick|New Mexico|North Carolina|South Carolina|Chapel Hill|Ann Arbor|"
                   r"Las Vegas|Hong Kong|Twin Cities|College Park|College Station|Stony Brook|St\.? Louis|"
                   r"Baton Rouge|United (States|Kingdom)|(The )?Netherlands|Urbana[- –]Champaign|"
                   r"West Lafayette|Santa Clara|South Korea|New Zealand|New Haven|District of Columbia|"
                   r"Kansas City|El Paso|Colorado Springs|Boulder Colorado)\W*$", re.I)


def clean(s):
    return re.sub(r"\s+", " ", s.replace("\u200b", "")).strip()


def blocks(path):
    """Yield (heading, line) for each text line under a prize heading."""
    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    heading = None
    for el in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li"]):
        if el.name == "h1":  # the page title, not a prize
            heading = None
        elif re.fullmatch(r"h[1-6]", el.name):
            heading = clean(el.get_text(" "))
            yield heading, None
        elif heading and not el.find(["p", "li"]):
            for line in el.get_text("").split("\n"):
                # Menus are lists too; only list items that start with a year are winners.
                if clean(line) and (el.name == "p" or re.match(YEAR, clean(line))):
                    yield heading, clean(line)


def split_title(text):
    """Return (authors, title, citation); title is '' if nothing is quoted."""
    marks = [i for i, c in enumerate(text) if c in QUOTES]
    if len(marks) < 2:
        return text, "", ""
    # The last mark closes the title, so quotes nested inside it are kept.
    a, b = marks[0], marks[-1]
    return text[:a], text[a + 1:b], text[b + 1:]


def read_authors(text):
    """Separate names from affiliations in 'Name, University, and Name, University'."""
    text = re.sub(r"\([^)]*\)", "", text)
    text = re.sub(rf"\W*{YEAR}\W*$", "", text)
    text = re.sub(r"\s+(of|at) (the )?(University|College)\b", r", \3", text)
    first = re.match(r"^\s*([\w’'-]+), ([A-Z][\w’'-]+(?: [A-Z]\.)?)[.,]?\s*(?=$|and |[A-Z])", text)
    if first and not INSTITUTION.search(first.group(0)):  # "Hwang, Jackelyn."
        text = f"{first.group(2)} {first.group(1)}, {text[first.end():]}"
    names = []
    for part in re.split(r"[,;]", text):
        for bit in re.split(r"\band\b|&(?! ?M\b)", part):
            bit = re.sub(r"^\W+|[\s:–—-]+$", "", bit)
            bit = re.sub(r"^(with|for)\b.*", "", bit)
            if re.fullmatch(r"(Jr|Sr|II|III|IV)\.?", bit) and names:
                names[-1] += " " + bit
            elif len(bit.split()) >= 2 and (bit[0].isupper() or not names) and not INSTITUTION.search(bit) \
                    and not PLACE.match(bit):
                names.append(bit.rstrip(".") if not re.search(r"\b\w\.$", bit) else bit)
    return names


def read_citation(text):
    """Return (journal, year published) from what follows the title."""
    text = clean(text).strip(" ,.;")
    years = re.findall(rf"(?<![\d:–-]){YEAR}(?!\d)", text)
    journal = re.split(r"[,(:;]|\s\d|\.(?=\s*\d|\s*$)|\bVol", text)[0]
    return clean(journal).strip(" ,.;"), years[-1] if years else ""


def make_row(award_id, heading, file, raw, year, body, flags):
    row = dict.fromkeys(FIELDS, "")
    row.update(Award_ID=award_id, Page_Heading=heading, File=file, Raw_Text=raw, Year_Won=year, Rank="Winner")
    m = RANK.match(body)
    if m:
        word = m.group(1).lower()
        row["Rank"] = "Honorable Mention" if word.startswith(("hon", "run")) else "Winner"
        body = body[m.end():]
    body = body.lstrip(" :.-–—")
    authors, title, citation = split_title(body)
    row["Title"] = clean(title).strip(" ,.")
    row["Citation"] = clean(citation).strip(" ,.")
    if title:
        names = read_authors(authors)
        row["Journal"], row["Year_Published"] = read_citation(citation)
        if not row["Citation"]:
            row["Type"] = "title_only"
        elif re.match(r"^\W*(in|pp?\.?)\b", citation, re.I) or PUBLISHER.search(citation):
            row["Type"] = "chapter"
            row["Journal"] = ""
        else:
            row["Type"] = "article"
        if sum(c in QUOTES for c in body) > 2:
            flags.append("more than one pair of quotation marks")
        if not names:
            flags.append("no author read")
        if re.search(r"et al", authors):
            flags.append("author list shortened on page")
        row["Authors"], row["Author_Count"] = "; ".join(names), len(names) or ""
    else:
        row["Citation"] = body
        if NO_AWARD.search(body):
            row["Type"] = "no_award"
        elif VOLUME.search(body):
            row["Type"] = "article_unquoted"
            row["Year_Published"] = read_citation(body)[1]
            flags.append("title not in quotation marks; authors and title not separated")
        elif PUBLISHER.search(body) or re.search(rf"\. {YEAR}\W*$", body):
            row["Type"] = "book"
        else:
            row["Type"] = "no_title"
    row["Flags"] = "; ".join(flags)
    return row


def main():
    folder = Path("data/01_winner_pages/asa") / sys.argv[1]
    with open(HEADINGS, encoding="utf-8") as f:
        wanted = {(r["File"], r["Page_Heading"]): r["Award_ID"] for r in csv.DictReader(f)}
    seen, rows, notes = set(), [], []
    for path in sorted(folder.glob("*.html")):
        year = ""
        for heading, line in blocks(path):
            place = (path.name, heading)
            if line is None:
                year = ""
                seen.add(place)
                continue
            award_id = wanted.get(place)
            if not award_id:
                continue
            flags = []
            m = re.match(rf"({YEAR})\b\s*(.*)", line, re.S)
            typo = re.match(r"(\d{4})\s*:\s*(.*)", line)
            if m:
                year, body = m.groups()
            elif typo:
                # e.g. "2108:" for 2018; left blank for a person to fill in
                body, flags = typo.group(2), [f"impossible year {typo.group(1)} on page"]
                rows.append(make_row(award_id, heading, path.name, line, "", body, flags))
                continue
            elif year and line[0] in QUOTES:
                # A further work by the authors of the entry above
                first = rows[-1]
                if first["Type"] == "no_title":  # the line above only names the authors
                    names = read_authors(first["Citation"])
                    first.update(Authors="; ".join(names), Author_Count=len(names))
                    rows.pop()
                new = make_row(award_id, heading, path.name, line, year, line, [])
                new.update(Rank=first["Rank"], Authors=first["Authors"], Author_Count=first["Author_Count"],
                           Flags="authors and year taken from entry above")
                rows.append(new)
                continue
            elif year and any(c in QUOTES for c in line):
                body, flags = line, ["no year on line; taken from entry above"]
            else:
                notes.append((path.name, line))
                continue
            rows.append(make_row(award_id, heading, path.name, line, year, body, flags))

    with open(folder / "extracted_winners.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)

    print(f"{len(rows)} entries from {len({r['Award_ID'] for r in rows})} awards:", dict(Counter(r["Type"] for r in rows)))
    for place in wanted.keys() - seen:
        print("HEADING GONE:", *place)
    for place in sorted(seen - wanted.keys()):
        print("NEW HEADING, not in asa_page_headings.csv:", *place)
    for name, line in notes:
        print("skipped line:", name[:30], "|", line[:110])


if __name__ == "__main__":
    main()
