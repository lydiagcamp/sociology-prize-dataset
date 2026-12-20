# Sociology Prize Dataset

A dataset of sociology article prizes and the articles that won them, built to study what the discipline recognizes as innovative work.

**Sample:** prize-winning journal articles published in English, excluding student-only and early-career-only prizes, for prizes announced by December 31, 2026. Honorable mentions and runners-up are included and flagged.

**Status:** in progress. `data/articles.csv` now holds every winner found, with a gender code for every author in the gender analysis. The final random check has not been done.

## The dataset

| File | What it holds | Size now |
|---|---|---|
| [`data/articles.csv`](data/articles.csv) | One row per article and prize | 1,400 rows, 1,208 different articles |
| [`data/awards.csv`](data/awards.csv) | One row per prize | 66 prizes |

Of the 1,400 rows, 1,233 are American Sociological Association (ASA) prizes and 167 are European. Prize years run from 1980 to 2026. Every column is explained in the [data dictionary](docs/data_dictionary.md).

## How the folder is organized

Numbers are the same everywhere: anything that starts with `01` belongs to step 1. Letters give the order within a step. Step 0 is the preparation: the rules and the list of prizes. Work with the data starts at step 1.

```
README.md          start here
requirements.txt   Python packages needed
data/              the two main tables, plus one numbered folder per step
code/              the scripts, numbered by step
docs/              sample rules, gender coding, data dictionary, next steps
archive/           files no longer used
```

## The steps

Each step reads the files of the step before and writes its own, so every step can be checked separately. `data/articles.csv` is the main table. It changes only after a person has read and approved the list of changes.

| Step | What happens | Where | Status |
|---|---|---|---|
| 0a. Define the rules | Decide what counts as a winner | [`docs/00_sample_rules.md`](docs/00_sample_rules.md) | Done |
| 0b. Choose the prizes | List the prizes and record why any are excluded | `data/awards.csv`, `data/00_prizes/`, `docs/00_sample_rules.md` | Done |
| 1. Collect the winners | Save dated copies of the prize pages and read the winners from them | `code/01a` to `01d`; `data/01_winner_pages/` | Done |
| 2. Apply the rules | Build the winner list from the pages and the decision log, then compare it with the dataset | `code/02a`, `02b`, `02c`; `data/02_apply_rules/` | Done |
| 3. Add the metadata | Find DOI, journal and year in Crossref and OpenAlex, fix gaps and errors, then update `articles.csv` | `code/03a` to `03d`; `data/03_metadata/` | Done; `articles.csv` updated on December 20, 2026. 4 articles have no DOI |
| 4. Code gender | Give each author one spelling, run genderize.io, then look up uncertain names by hand | `code/04a`, `04b`, `04c`; `data/04_gender/`; [`docs/04_gender_coding.md`](docs/04_gender_coding.md) | Done: 1,675 authors coded |
| 5. Random check | Check about 10% of the final dataset by hand | no files yet | Not started |
| 6. Freeze the dataset | Save a final version that no longer changes | no files yet | Not started |

## How to run it

You need Python 3 (tested with 3.13). Run everything from the main project folder.

```
pip install -r requirements.txt
```

**Rebuild the winner list from the saved pages.** This needs no internet and does not change the two main tables:

```
python3 code/01c_extract_asa_winners.py 2026-12-19
python3 code/01d_extract_european_winners.py 2026-12-19
python3 code/02a_compare_asa_winners.py 2026-12-19
python3 code/02b_compare_european_winners.py 2026-12-19
python3 code/02c_build_winner_list.py 2026-12-19
```

Expected: 1,552 entries read from the ASA pages and 173 from the European pages, plus 2 added from the decision log. These 1,727 entries become a list of **1,400 winning entries** (1,208 different articles) in `data/02_apply_rules/comparison_2026-12-19/winner_list.csv`. All 1,400 are in `articles.csv` with the same award, year and rank. An article with no saved page or logged decision behind it is not kept.

**Rebuild the DOI matches.** This needs the internet, takes about 30 minutes, and does not change the two main tables:

```
python3 code/03a_match_articles.py 2026-12-19
python3 code/03c_compare_metadata.py 2026-12-19
python3 code/03d_build_articles.py 2026-12-19
```

Expected: every article is settled, 35 of the 1,231 titles by a decision in `data/03_metadata/doi_decisions.csv`. (Some articles appear under two spellings of their title, so 1,231 titles are 1,208 articles.) All DOIs agree with `articles.csv`. Crossref and OpenAlex change over time, so a later run may differ slightly. The last command writes the proposed new table, `data/03_metadata/articles_proposed.csv`, and a list of every change. Because the table was updated on December 20, 2026, the proposed table is now identical to `articles.csv`. The changes made that day are in `data/03_metadata/articles_changes_2026-12-20.csv`, `articles_changes_2026-12-20_eas.csv` (European Academy of Sociology prize added) and `articles_changes_2026-12-20_r13.csv` (one article without a source removed).

**Collect everything again.** Use a new date, so the old copies are kept:

| Order | Command | What to do afterwards |
|---|---|---|
| 1a | `python3 code/01a_fetch_asa_pages.py 2027-01-15` | Check that no page failed |
| 1b | `python3 code/01b_fetch_european_pages.py 2027-01-15` | Same. Two pages are fixed Internet Archive copies, so check the live sites for newer winners |
| 1c | `python3 code/01c_extract_asa_winners.py 2027-01-15` | If it reports a new heading, add it to `data/00_prizes/asa_page_headings.csv` and rerun |
| 1d | `python3 code/01d_extract_european_winners.py 2027-01-15` | If it stops, a page has changed and its reading rule needs updating |
| 2a, 2b | `python3 code/02a_compare_asa_winners.py 2027-01-15`, then `02b_compare_european_winners.py` with the same date | **By hand:** read the differences, apply the rules, and write each decision as a row in `data/02_apply_rules/decisions.csv` |
| 2c | `python3 code/02c_build_winner_list.py 2027-01-15` | Check `left_out.csv` and `list_vs_articles.csv`. It stops if a decision no longer fits the pages |
| 3a | `python3 code/03a_match_articles.py 2027-01-15` | About 30 minutes the first time. **By hand:** settle each row marked `review` or `none` in `data/03_metadata/winner_matches.csv` by adding a row to `data/03_metadata/doi_decisions.csv`, then rerun |
| 3c | `python3 code/03c_compare_metadata.py 2027-01-15` | Lists where the publisher record and `articles.csv` differ. Changes no data |
| 3d | `python3 code/03d_build_articles.py 2027-01-15` | Writes the proposed new table and its changes. **By hand:** read `articles_changes.csv`. If you approve, save a dated copy of it and replace `articles.csv` with `articles_proposed.csv` |
| 3b | `python3 code/03b_pull_openalex.py` | **Changes `data/articles.csv`:** fills blank DOIs and adds an `OpenAlex_ID` column. Still reads files from an earlier version of step 3a, so do not run it yet |
| 4a | `python3 code/04a_clean_author_names.py` | Run it right after 3d. It gives each author one spelling in `articles_proposed.csv`. Read `data/04_gender/author_name_pairs.csv`, then replace `articles.csv` as in 3d |
| 4b | `python3 code/04b_genderize_names.py 2027-01-15` | Sends each first name to genderize.io. Needs a key in `GENDERIZE_API_KEY`. Answers are saved, so using the same date again costs nothing |
| 4c | `python3 code/04c_apply_hand_codes.py 2027-01-15` | Applies the hand-checked codes. **By hand:** look up each author marked `look up` in `uncertain_names.csv`, add a row to `data/04_gender/hand_codes.csv`, and rerun until it says that every author has a code. Then replace `articles.csv` with the `articles_proposed.csv` in `data/04_gender/rerun_<date>/` |

## The decision log

[`data/02_apply_rules/decisions.csv`](data/02_apply_rules/decisions.csv) records the choices a script cannot make: what was decided, why, on what evidence, by whom and when. Rows that add, exclude or correct a winner are applied by step 2c. Rows about rules and prizes are there for the record only. The log was put together on December 19, 2026 from earlier notes, so where the person or date had not been written down, it says so or is blank.

## What was done by hand

The winner list can be rebuilt from the saved pages and the decision log. `articles.csv` cannot be rebuilt from nothing: step 3d keeps the hand-checked titles, names and gender codes already in it. A person replicating the project should know that:

- **The first list of winners** was copied by hand from the prize pages. The step 1 and 2 scripts were written later. They read the winners from the pages without using that list, and then compare the two.
- **Adding and removing articles** is a human decision, recorded in the decision log.
- **DOIs** were mostly matched automatically. Step 3a finds them from the prize pages alone, and its results are in `data/03_metadata/winner_matches.csv`. An earlier round, whose script was not kept, is in `data/03_metadata/doi_review.csv`. Corrections are recorded in the `Notes` column of `articles.csv`.
- **Uncertain genders** were researched person by person. The codes are in `data/04_gender/hand_codes.csv`. Of its 221 rows, 32 have a link to the source so far.
- **Websites change.** Pages fetched on another day can differ, which is why dated copies are kept, with the address and time of each in `manifest.csv`.

Open tasks are in [`docs/next_steps.md`](docs/next_steps.md).

## Citation

If you use this dataset, please cite it as an in-progress research project by [Lydia Camp](https://lydiagcamp.github.io) (2026).
