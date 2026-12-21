"""Step 4a. Clean the titles, author names and journals, so that each has one spelling.

Usage, from the project root, after step 3b:  python3 code/build/04a_clean_table.py
Does not read or change data/articles.csv. The rules, in order:

Titles
  1. Straight quotation marks, plain hyphens for every short dash, no footnote marks
     or chapter numbers, no space beside a hyphen inside a word or a range ("DSM-5",
     "1958-1990"), and no award text run into the end of the title.
  2. Headline capitals: every word starts with a capital, except articles, short
     conjunctions and prepositions in the middle of the title. A word that already has a
     capital inside it (US, ImPACT) is left as it is.
Journals
  3. Straight marks, and only the English name if the journal has two.
Author names
  4. Capitals only at the start of a name, a full stop after each initial and after a
     two-consonant short form ("Ch."), and a lower-case "y" joining two surnames.
  5. One spelling per person. Two names are compared when the letters are the same, when
     the surname is the same and the first name is the same, starts the other one or is
     nearly the same, when the first name is the same and one name contains the surname of
     the other (Cassi Pittman, Cassi Pittman Claytor), or when the full names are nearly
     the same. One article of each is
     looked up in OpenAlex (answers are saved), to compare the author ID and the ORCID,
     the personal number that researchers register:
       same person        an ID is shared, or the letters are the same and an ID is missing
       different people   both have an ID and they differ
       not enough known   an ID is missing and the letters differ; both names are kept
     The spelling kept is one with a full first name, then the one on the OpenAlex
     profile, then the longest. A suffix (Jr., III) that any of the spellings has is
     kept.
Corrections
  6. data/04_clean/corrections.csv holds what the rules cannot know, such as a typing
     fault in the publisher record, with the reason and who decided. It is applied before
     rule 5. A correction that fits nothing stops the script.
Notes
  7. Each correction and each spelling replaced in rule 5 adds a short note to the row,
     after the notes written in step 3b.

Writes
  data/04_clean/articles_clean.csv      the clean table, with gender still blank
  data/04_clean/author_name_pairs.csv   every pair compared, with the IDs and the verdict
  data/04_clean/author_names.csv        each spelling replaced, the one used, and why
"""
import csv
import difflib
import importlib
import itertools
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
match = importlib.import_module("03a_find_dois")
build = importlib.import_module("03b_build_table")
OUT, SLOTS = match.ROOT / "data" / "04_clean", build.SLOTS
SMALL = set("""a an the and but or nor as at by for from in into of on onto per to via vs with
    about across after against among around before behind beneath beside between beyond during
    over since through throughout toward towards under until upon versus within without""".split())
SUFFIX = re.compile(r" (Jr\.|Sr\.|II|III|IV)$")
MARKS = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2212": "-", "\u2019": "'",
                       "\u2018": "'", "\x92": "'", "\u201c": '"', "\u201d": '"', "\xa0": " ", "\u2730": ""})


def plain(text):
    return " ".join(text.translate(MARKS).split())


def clean_title(title):
    title = re.sub(r"(?<=[a-z])Honou?rable Mention\b.*", "", plain(title))  # award text run into the title
    title = re.sub(r"(?<=\d)- (?=\d)|(?<=\w) -(?=\w)", "-", title)          # "1958- 1990", "DSM -5"
    title = re.sub(r"\s+:", ":", title).rstrip("*, ")
    title = re.sub(r"(?<![.\s]\w)\.$|^\d\. |(?<=[a-z])\d$", "", title)
    if build.in_capitals(title):  # only the parts in capitals are changed
        title = ":".join(part.lower() if part.isupper() else part for part in title.split(":"))
    words = title.split(" ")
    out = []
    for i, word in enumerate(words):
        start = i == 0 or re.search(r"[:?!]$|\w{3}\.$", words[i - 1]) \
            or words[i - 1] in ("-", "\u2014") or word[:1] in "\"'"
        pieces = re.split(r"([-/\u2014])", word)
        for j, piece in enumerate(pieces):
            letters = re.sub(r"[^\w]", "", piece)
            if not letters or any(c.isupper() for c in letters[1:]) or letters[0].isdigit():
                continue
            small = letters.lower() in SMALL and not (j == 0 and (start or i == len(words) - 1 or word[-1:] == ":" or len(pieces) > 1 and words[i - 1] == "U.S.")
                                                            or j and pieces[j - 1] == "\u2014")
            at = piece.index(letters[0])
            pieces[j] = piece[:at] + (piece[at].lower() if small else piece[at].upper()) + piece[at + 1:]
        out.append("".join(pieces))
    return " ".join(out)


def clean_journal(journal):
    return plain(journal).split(" / ")[0]


def clean_author(name):
    name = plain(name).rstrip(",; ").replace(", Jr", " Jr")
    if name.isupper():
        name = name.title()
    name = re.sub(r"\b([A-Z])\.(?=[A-Z]\w*)", r"\1. ", name)      # "S.H. Au" -> "S. H. Au"
    name = re.sub(r"(?<![\w'-])([A-Z])(?= )", r"\1.", name)       # "Linda L Price" -> "Linda L. Price"
    name = re.sub(r"(?<![\w'-])([B-DF-HJ-NP-TV-Z][b-df-hj-np-tv-z])(?= )", r"\1.", name)  # "Jan Ch Karlsson" -> "Jan Ch. Karlsson"
    name = name.replace("-Y-", "-y-")                                      # "Pérez-y-Pérez"
    return re.sub(r"\b(Jr|Sr)$", r"\1.", name)


def letters(name):
    return "".join(c for c in match.ascii_lower(name.replace("\u0131", "i").replace("\u00f8", "o")) if c.isalpha())


def alike(a, b, share):
    return difflib.SequenceMatcher(None, a, b).ratio() > share


def why_listed(a, b):
    if letters(a) == letters(b):
        return "same letters"
    (fa, la), (fb, lb) = [(letters(n.split()[0]), letters(match.surname(n))) for n in (a, b)]
    if la == lb and fa == fb:
        return "same first name and surname"
    if la == lb and (fa.startswith(fb) or fb.startswith(fa) or alike(fa, fb, 0.8)):
        return "same surname, similar first name"
    inside = [set(re.split(r"[ -]", match.ascii_lower(n))[1:]) for n in (a, b)]
    if fa == fb and (la in inside[1] or lb in inside[0]):
        return "same first name, one surname inside the other name"
    if alike(letters(a), letters(b), 0.92):
        return "similar full name"
    return ""


def ids(name, dois):
    """OpenAlex ID, ORCID, workplace and profile name of this author on the first article that has them."""
    last, first = letters(match.surname(name)), letters(name)[:1]
    for doi in dois:
        work = match.get_json(f"https://api.openalex.org/works/doi:{doi}", "openalex") or {}
        fits = []
        for a in work.get("authorships", []):
            person = a["author"]
            listed = a.get("raw_author_name") or person["display_name"]
            if person.get("id") and letters(person["display_name"])[-4:] == last[-4:] and letters(listed)[:1] == first:
                fits.append((letters(listed) == letters(name), a, person))
        if any(exact for exact, _, _ in fits):
            fits = [f for f in fits if f[0]]
        if fits:
            _, a, person = fits[0]
            return (person["id"].split("/")[-1], (person.get("orcid") or "").split("/")[-1],
                    "; ".join(i["display_name"] for i in a["institutions"][:1]), plain(person["display_name"]))
    return "", "", "", ""


def add_note(row, note):
    row["Notes"] = " ".join(filter(None, [row["Notes"], note.rstrip(".") + "."]))


def apply_corrections(rows):
    """Each correction names the article (DOI, or title without punctuation; blank for every
    article), the field, the cleaned value it replaces and the right one."""
    for c in build.read(OUT / "corrections.csv"):
        fields = [f"Author_{n}" for n in SLOTS] if c["Field"] == "Author" else [c["Field"]]
        used = 0
        for row in rows:
            if c["Article"] and c["Article"] not in (row["DOI"], match.title_key(row["Title"])):
                continue
            for field in fields:
                if row[field] == c["From"]:
                    row[field], used = c["To"], used + 1
                    add_note(row, f"{field} corrected from {c['From']!r}: {c['Reason']}")
        if not used:
            raise SystemExit(f"corrections.csv: nothing to correct for {c['Field']} {c['From']!r}")


def one_spelling_each(rows):
    dois = defaultdict(list)
    for row in rows:
        for n in SLOTS:
            if row[f"Author_{n}"] and row["DOI"] not in dois[row[f"Author_{n}"]]:
                dois[row[f"Author_{n}"]].append(row["DOI"])
    dois = {name: [d for d in found if d] for name, found in dois.items()}

    pairs, group, proof, profile = [], {n: {n} for n in dois}, {}, {}
    for a, b in itertools.combinations(sorted(dois), 2):
        why = why_listed(a, b)
        if not why:
            continue
        x, y = ids(a, dois[a]), ids(b, dois[b])
        profile |= {a: x[3], b: y[3]}
        shared = x[0] and x[0] == y[0] or x[1] and x[1] == y[1]
        if shared or why == "same letters" and not (x[0] and y[0]):
            verdict = "same person"
            evidence = "; ".join(f"{k} {v}" for k, v in (("OpenAlex", x[0] or y[0]), ("ORCID", x[1] or y[1])) if v)
            proof[a] = proof[b] = ("Same author ID" if shared else "Same letters; an author ID is missing", evidence)
            joined = group[a] | group[b]
            for name in joined:
                group[name] = joined
        else:
            verdict = "different people" if x[0] and y[0] else "not enough known"
        pairs.append(dict(zip(PAIR_COLUMNS, [a, b, why, verdict, *x[:3], *y[:3]])))

    use = {}
    for name, people in group.items():
        profiles = {profile.get(p) for p in people}
        keep = max(sorted(people), key=lambda p: (not build.only_initial(p), p in profiles, len(p)))
        suffixes = {m.group(0) for p in people for m in [SUFFIX.search(p)] if m}
        if len(suffixes) == 1 and not SUFFIX.search(keep):
            keep += suffixes.pop()  # a suffix (Jr., III) is part of the name
        if keep != name:
            use[name] = dict(zip(NAME_COLUMNS, [name, keep, *proof[name]]))
    for row in rows:
        for n in SLOTS:
            if row[f"Author_{n}"] in use:
                u = use[row[f"Author_{n}"]]
                row[f"Author_{n}"] = u["Use"]
                add_note(row, f"Author {u['Listed_As']} written as {u['Use']}: {u['Reason'].lower()}")
    return pairs, [use[k] for k in sorted(use)]


PAIR_COLUMNS = ["Name_1", "Name_2", "Why_Listed", "Verdict", "OpenAlex_ID_1", "ORCID_1", "Workplace_1",
                "OpenAlex_ID_2", "ORCID_2", "Workplace_2"]
NAME_COLUMNS = ["Listed_As", "Use", "Reason", "Evidence"]


def main():
    rows = build.read(build.OUT / "articles_built.csv")
    for row in rows:
        row["Title"], row["Journal"] = clean_title(row["Title"]), clean_journal(row["Journal"])
        for n in SLOTS:
            row[f"Author_{n}"] = clean_author(row[f"Author_{n}"])
    apply_corrections(rows)
    pairs, names = one_spelling_each(rows)

    build.write(OUT / "author_name_pairs.csv", PAIR_COLUMNS, pairs)
    build.write(OUT / "author_names.csv", NAME_COLUMNS, names)
    build.write(OUT / "articles_clean.csv", build.COLUMNS, rows)
    match.save_answers()
    people = {row[f"Author_{n}"] for row in rows for n in SLOTS} - {""}
    print(f"{len(rows)} rows, {len(people)} author names, {len({r['Journal'] for r in rows})} journals")
    print("Name pairs:", dict(Counter(p["Verdict"] for p in pairs)), "|", len(names), "spellings replaced")


if __name__ == "__main__":
    main()
