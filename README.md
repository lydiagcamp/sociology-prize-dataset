# Sociology Prize Dataset

A dataset of sociology article prizes and the articles that won them, built to study what the discipline recognizes as innovative work.

**Sample:** prize-winning journal articles published in English, excluding student-only and early-career-only prizes, for prizes announced by December 31, 2026. Honorable mentions and runners-up are included and flagged.

**Status:** in progress. `data/articles.csv` is not final: 101 winners are still to be added (step 4).

## The dataset

| File | What it holds | Size now |
|---|---|---|
| [`data/articles.csv`](data/articles.csv) | One row per article and prize | 1,235 rows, 1,066 different articles |
| [`data/awards.csv`](data/awards.csv) | One row per prize | 62 prizes; 3 have no articles entered yet |

Of the 1,235 rows, 1,121 are American Sociological Association (ASA) prizes and 114 are European. Prize years run from 1980 to 2026. Every column is explained in the [data dictionary](docs/data_dictionary.md).

## How the folder is organized

Numbers are the same everywhere: anything that starts with `03` belongs to step 3. Letters give the order within a step.

```
README.md          start here
requirements.txt   Python packages needed
data/              the two main tables, plus one numbered folder per step
code/              the scripts, numbered by step
docs/              sample rules, gender coding, data dictionary, next steps
archive/           files no longer used
```

## The steps

| Step | What happens | Where | Status |
|---|---|---|---|
| 1. Define the rules | Decide what counts as a winner | [`docs/01_sample_rules.md`](docs/01_sample_rules.md) | Done |
| 2. Choose the prizes | List the prizes and record why any are excluded | `data/awards.csv`, `data/02_prizes/`, `docs/01_sample_rules.md` | Nearly done: a few prizes undecided |
| 3. Collect the winners | Save dated copies of the prize pages and read the winners from them | `code/03a` to `03d`; `data/03_winner_pages/` | Done, except one European prize whose list is missing |
| 4. Apply the rules | Build the winner list from the pages and the decision log, then compare it with the dataset | `code/04a`, `04b`, `04c`; `data/04_apply_rules/` | List built; 101 of its winners still to be added to `articles.csv` |
| 5. Add the metadata | Find DOI, journal and year in Crossref and OpenAlex, then fix gaps and errors | `code/05a`, `05b`; `data/05_metadata/` | Done for current articles except 4 without a DOI; waiting winners not started |
| 6. Code gender | genderize.io, then check uncertain names by hand | `code/06a`, `06b`; `data/06_gender/`; [`docs/06_gender_coding.md`](docs/06_gender_coding.md) | Done for current articles; waiting winners not started |
| 7. Random check | Check about 10% of the final dataset by hand | no files yet | Not started |
| 8. Freeze the dataset | Save a final version that no longer changes | no files yet | Not started |

## How to run it

You need Python 3 (tested with 3.13). Run everything from the main project folder.

```
pip install -r requirements.txt
```

**Rebuild the winner list from the saved pages.** This needs no internet and does not change the two main tables:

```
python3 code/03c_extract_asa_winners.py 2026-12-19
python3 code/03d_extract_european_winners.py 2026-12-19
python3 code/04a_compare_asa_winners.py 2026-12-19
python3 code/04b_compare_european_winners.py 2026-12-19
python3 code/04c_build_winner_list.py 2026-12-19
python3 code/06b_compare_gender_codes.py
```

Expected: 1,527 entries read from the ASA pages and 125 from the European pages, plus 2 added from the decision log. These 1,654 entries become a list of **1,335 prize-winning articles** in `data/04_apply_rules/comparison_2026-12-19/winner_list.csv`. Compared with `articles.csv`, 1,232 rows have the same award, year and rank, 2 differ in rank, 101 are new, and 1 article in the dataset is not on any saved page. Differences in authors, publication year and journal are not counted here; step 5 settles those.

**Collect everything again.** Use a new date, so the old copies are kept:

| Order | Command | What to do afterwards |
|---|---|---|
| 3a | `python3 code/03a_fetch_asa_pages.py 2027-01-15` | Check that no page failed |
| 3b | `python3 code/03b_fetch_european_pages.py 2027-01-15` | Same. Two pages are fixed Internet Archive copies, so check the live sites for newer winners |
| 3c | `python3 code/03c_extract_asa_winners.py 2027-01-15` | If it reports a new heading, add it to `data/02_prizes/asa_page_headings.csv` and rerun |
| 3d | `python3 code/03d_extract_european_winners.py 2027-01-15` | If it stops, a page has changed and its reading rule needs updating |
| 4a, 4b | `python3 code/04a_compare_asa_winners.py 2027-01-15`, then `04b_compare_european_winners.py` with the same date | **By hand:** read the differences, apply the rules, and write each decision as a row in `data/04_apply_rules/decisions.csv` |
| 4c | `python3 code/04c_build_winner_list.py 2027-01-15` | Check `left_out.csv` and `list_vs_articles.csv`. It stops if a decision no longer fits the pages |
| 5a | `python3 code/05a_match_articles.py` | **By hand:** decide the rows marked `review` by filling in `Confirmed_DOI`, then rerun |
| 5b | `python3 code/05b_pull_openalex.py` | **Changes `data/articles.csv`:** fills blank DOIs and adds an `OpenAlex_ID` column. Not yet run on the current data |
| 6a | `python3 code/06a_genderize_names.py` | Needs a genderize.io key in `GENDERIZE_API_KEY`. **By hand:** research the names marked `Needs_Review` and enter the codes |
| 6b | `python3 code/06b_compare_gender_codes.py` | Check the disagreements it prints |

## The decision log

[`data/04_apply_rules/decisions.csv`](data/04_apply_rules/decisions.csv) records the choices a script cannot make: what was decided, why, on what evidence, by whom and when. Rows that add, exclude or correct a winner are applied by step 4c. Rows about rules and prizes are there for the record only. The log was put together on December 19, 2026 from earlier notes, so where the person or date had not been written down, it says so or is blank.

## What was done by hand

The winner list can be rebuilt from the saved pages and the decision log. `articles.csv` itself cannot yet: steps 5 and 6 still start from it. A person replicating the project should know that:

- **The first list of winners** was copied by hand from the prize pages. The step 3 and 4 scripts were written later. They read the winners from the pages without using that list, and then compare the two.
- **Adding and removing articles** is a human decision, recorded in the decision log.
- **DOIs** were mostly matched automatically. The script for the final round was not kept; its results are in `data/05_metadata/doi_review.csv`. Corrections are recorded in the `Notes` column of `articles.csv`.
- **Uncertain genders** were researched person by person. The codes are in `data/06_gender/original_run/`, but the sources consulted were not recorded.
- **Websites change.** Pages fetched on another day can differ, which is why dated copies are kept, with the address and time of each in `manifest.csv`.

Open tasks are in [`docs/next_steps.md`](docs/next_steps.md).

## Citation

If you use this dataset, please cite it as an in-progress research project by [Lydia Camp](https://lydiagcamp.github.io) (2026).
