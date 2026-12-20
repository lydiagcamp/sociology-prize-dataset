# Data Dictionary

## `data/articles.csv` (1,400 rows — one per article-prize pair; 1,208 unique articles)

| Column | Description |
|---|---|
| `Award_ID` | Slug identifying the award; joins to `awards.csv` |
| `Award_Name` | Full name of the award/prize |
| `Subfield` | ASA section or subfield the award belongs to |
| `Title` | Article title |
| `Author_1`...`Author_9` | Author names in order; blank if the article has fewer authors |
| `Author_1_Gender`...`Author_9_Gender` | Gender code for the corresponding author: `male`, `female`, `nonbinary`, `unknown` (researched but undeterminable), or blank (no such author, or an author of the 85-author article, which is left out of the gender analysis) |
| `Year_Won` | Year the prize was awarded |
| `Year_Published` | Year the article was first published, online or in print (the earlier of the publisher's dates) |
| `Journal` | Journal of publication, with one spelling per journal (193 distinct journals) |
| `DOI` | Digital Object Identifier, where available (1,204 of 1,208 articles). Mostly matched automatically through Crossref and OpenAlex; not checked one by one by hand |
| `Prize_Type` | `Winner`, `Honorable Mention` or `Runner-up`, as read from the prize page by step 1 |
| `Prize_Rank` | Same as `Prize_Type`; kept so that earlier code still works |
| `Author_Count` | Number of authors on the article. One article has 85 authors; only the first nine are listed, and it is left out of the gender analysis only (decision R12) |
| `Primary_Method` | Primary methodological approach (not yet coded; currently blank for all rows) |
| `Source_Award_Page` | URL or citation for the source used to identify the winner |
| `Notes` | Short notes written by the scripts: the decisions a row uses (with their ID in `decisions.csv`), a DOI chosen by hand, a publisher record accepted although one detail differs, a journal or year taken from the publisher record, corrections, and author spellings made one |
| `ASA` | `1` if an ASA section award, `0` otherwise (European/other) |

## `data/awards.csv` (66 rows — one per award/prize)

| Column | Description |
|---|---|
| `Award_ID` | Slug identifying the award; primary key |
| `Award_Name` | Full name of the award/prize |
| `Sponsoring_Body` | Organization that sponsors the award |
| `Subfield` | ASA section or subfield the award belongs to |
| `Level` | Award level/scope (e.g. section-level, association-level) |
| `First_Year_Given` | First year the award was given |
| `Frequency` | How often the award is given (e.g. annual, biennial) |
| `Source_URL` | URL for the award's official page |
| `Selection_Criteria_Text` | Free text describing selection criteria, where available |
| `Notes` | Free-text notes |
| `ASA` | `1` if an ASA section award, `0` otherwise (European/other) |

## `data/00_prizes/` (step 0)

| File | Description |
|---|---|
| `asa_page_headings.csv` | One row per heading on the ASA pages (273). Links each heading (`File`, `Page_Heading`) to its `Award_ID`; headings with a blank `Award_ID` are skipped in step 1c |
| `dropped_awards.csv` | Prizes removed from the sample (1, the Reinhard Bendix Prize). Same columns as `awards.csv`, plus `Drop_Reason` and `Drop_Date` |

## `data/01_winner_pages/` (step 1)

| File | Description |
|---|---|
| `asa/<date>/`, `european/<date>/` | Dated copies of the prize pages. `manifest.csv` gives each page's address, download time (`Fetched_UTC`), HTTP `Status` and checksum (`SHA256`) |
| `extracted_asa.csv`, `extracted_european.csv` | Every entry read from the pages (1,552 and 173), with the original wording in `Raw_Text`. The columns are explained at the top of `code/01c_extract_asa_winners.py` |

## `data/02_apply_rules/` (step 2)

| File | Description |
|---|---|
| `decisions.csv` | The decision log, explained below |
| `winner_list.csv` | The 1,400 winning entries kept: award, year, rank, authors, title, journal and year as printed, the `Decision_IDs` used, and the page they come from |
| `left_out.csv` | The 327 page entries not kept, with the `Reason`: a book (225), no article title on the page (56), no award that year (16), a book chapter (9), or a decision in the log |

## `data/02_apply_rules/decisions.csv` (59 rows — one per decision)

| Column | Description |
|---|---|
| `Decision_ID` | `R` rule, `P` prize, `E` exclusion, `A` addition, `C` correction |
| `Action` | `exclude`, `add` and `correct` are applied by step 2a; the others are for the record |
| `Award_ID` | The award concerned, if any |
| `Entry_Text` | Words that identify the entry on the page; blank if the page has no such entry |
| `Year_Won`, `Rank`, `Authors`, `Title` | For `add` and `correct`, the values to use; for `exclude`, for information only |
| `Decision`, `Reason`, `Evidence` | What was decided, why, and the source |
| `Decided_By`, `Decision_Date` | Who decided and when; "not recorded" or blank if it was not written down at the time |

## `data/03_metadata/` (step 3)

| File | Description |
|---|---|
| `winner_matches.csv` | Written by step 3a: the publisher record found for each different title in the winner list (1,228 titles), explained below |
| `doi_decisions.csv` | DOIs chosen by hand (7 rows): `Title_Key`, `DOI` (`none` if the article has no DOI), `Reason`, `Decided_By`, `Decision_Date` |
| `articles_built.csv` | Written by step 3b from the winner list, `awards.csv` and `winner_matches.csv`. Same columns as `articles.csv`; titles and names are not yet cleaned and gender is blank |
| `publisher_answers.jsonl.gz` | The Crossref and OpenAlex answers used by steps 3a and 4a, one per line, with only the fields the scripts use. With this file the steps run without the internet and give the same result. (`cache/`, the full answers, stays on the computer and is not on GitHub) |

Columns of `winner_matches.csv`:

| Column | Description |
|---|---|
| `Title_Key` | The title in lower case without punctuation; links this file to `doi_decisions.csv` |
| `Title`, `Authors`, `Year_Published`, `Journal` | As printed on the prize page |
| `N_Prize_Rows`, `Award_IDs` | How many times the article is in the winner list, and for which prizes |
| `Match_Status` | `auto` (safe match), `review` (a person should look) or `none` |
| `Match_Source` | `decision`, `doi_on_page`, `crossref_search` or `openalex_search` |
| `Why` | What differs, if anything; a record is accepted when the other three of title, author, year and journal agree |
| `Title_Sim`, `Year_Diff`, `Author_Match`, `Journal_Sim` | How well the page and the publisher record agree |
| `DOI`, `OpenAlex_ID` | Identifiers of the matched record |
| `Pub_Type`, `Pub_Title`, `Pub_Authors`, `Pub_Journal` | From the publisher record |
| `Pub_Year` | The earliest date in the publisher record, online or in print |

## `data/04_clean/` (step 4)

| File | Description |
|---|---|
| `articles_clean.csv` | The table after cleaning, written by step 4a from `articles_built.csv`. Same columns as `articles.csv`, without gender |
| `corrections.csv` | Titles and names the rules cannot know (7 rows). `Article` is a DOI or a title key, or blank for every article; `Field`, `From`, `To`, then `Reason`, `Decided_By` and `Decision_Date` |
| `author_name_pairs.csv` | Pairs of similar names, with OpenAlex IDs, ORCIDs, workplaces and the verdict: same person, different people, or not enough known |
| `author_names.csv` | Each spelling that was replaced (`Listed_As`), the spelling used (`Use`), the reason and the evidence |

Title style: words are capitalised except small words (a, of, the…) that are not at the start of a phrase; a full stop at the end is removed; parts written all in capitals are put in normal case. A suffix (Jr., III) on a prize page is kept. Journals have one spelling each. The full list of rules is at the top of `code/04a_clean_table.py`.

## `data/05_gender/` (step 5)

Gender codes (`male`/`female`/`nonbinary`/`unknown`) come from genderize.io and a hand review. See [`05_gender_coding.md`](05_gender_coding.md) for the method and its limitations.

| File | Description |
|---|---|
| `genderize_answers_2026-12-20.json` | Every genderize.io answer, saved so the names need not be sent again |
| `scores.csv` | Written by step 5a, one row per first name: `First_Name`, `Gender`, `Probability`, `Count`, and `Needs_Review` (`True` if the probability is below 0.90, the count below 20, or there is no answer) |
| `hand_codes.csv` | Authors looked up by hand (224): `Gender`, when it was checked, the `Source` (a link, or `not recorded`), and a `Note` that quotes the pronoun found or says who checked the page |
| `gender_codes.csv` | Written by step 5b, one row per author: the genderize.io answer, the hand code, the code used (`Gender`) and where it comes from (`Code_From`) |
| `uncertain_names.csv` | Written by step 5b: the authors whose first name is uncertain. `To_Do` is `look up` for those that still need a hand code |

## Known limitations

- `Primary_Method` is not yet populated.
- Book prizes and student-paper awards (e.g. ASA Ronald Burt Outstanding Student Paper Award) are intentionally excluded; article prizes are otherwise not restricted by career stage. Where a single prize alternated between honoring a book and an article across different years, only article years were retained.
- The sample covers journal articles only. Books, book chapters (including chapters in recurring book series) and reports listed on the pages are in `left_out.csv`, with the reason.
- The Reinhard Bendix Prize was removed as a graduate student paper award. Eligibility rules for the other prizes have not all been checked, and `Selection_Criteria_Text` is blank in `awards.csv`.
- The 1,683 author names approximate people: a name change with no similar spelling would not have been detected, and two people sharing one exact name would be counted once.
- A few journal names are short forms of the official title (e.g. Socius, Labor).
- Names and titles follow the publisher record where the prize page is shorter, so two authors (ChangHwan Kim, Andréa Becker) are spelled as their publishers spell them (Chang Hwan Kim, Andrea Becker), and an author who changed surname appears under the name printed on the article when only one article is in the table (Cassi Pittman, Jessica A. Kelley-Moore).
