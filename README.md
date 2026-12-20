# Sociology Prize Dataset

A dataset of sociology article prizes and the articles that won them, built to study what the discipline recognizes as innovative work.

**Sample:** prize-winning journal articles published in English, excluding student-only and early-career-only prizes, for prizes announced by December 31, 2026. Honorable mentions and runners-up are included and flagged.

**Status:** in progress. `data/articles.csv` is built from zero by the scripts in `code/`, from the saved prize pages, the decision log and the publisher records; one command runs them all. Every author in the gender analysis has a gender code. The final random check has not been done.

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
code/              the scripts, numbered by step, and run_all.py, which runs them in order
docs/              sample rules, gender coding, data dictionary, next steps
```

## The steps

Each step reads the files of the step before and writes its own, so every step can be checked separately. The last step writes `data/articles.csv`.

| Step | What happens | Where | Status |
|---|---|---|---|
| 0a. Define the rules | Decide what counts as a winner | [`docs/00_sample_rules.md`](docs/00_sample_rules.md) | Done |
| 0b. Choose the prizes | List the prizes and record why any are excluded | `data/awards.csv`, `data/00_prizes/`, `docs/00_sample_rules.md` | Done |
| 1. Collect the winners | Save dated copies of the prize pages and read the winners from them | `code/01a` to `01d`; `data/01_winner_pages/` | Done |
| 2. Apply the rules | Keep the entries that meet the rules, plus the decisions in the decision log | `code/02a`; `data/02_apply_rules/` | Done |
| 3. Add the metadata | Find each article's DOI, journal and year in Crossref and OpenAlex, then build the table | `code/03a`, `03b`; `data/03_metadata/` | Done. 4 articles have no DOI |
| 4. Clean names, titles and journals | Same style rules for every row, and one spelling per person | `code/04a`; `data/04_clean/` | Done |
| 5. Code gender | Run genderize.io on every first name, then look up uncertain names by hand; write `data/articles.csv` | `code/05a`, `05b`; `data/05_gender/`; [`docs/05_gender_coding.md`](docs/05_gender_coding.md) | Done: 1,675 authors coded |
| 6. Random check | Check about 10% of the final dataset by hand | no files yet | Not started |
| 7. Freeze the dataset | Save a final version that no longer changes | no files yet | Not started |

After the freeze: 8, code the methods of each article; 9, descriptive results.

## How to run it

You need Python 3 (tested with 3.13). Run everything from the main project folder.

```
pip install -r requirements.txt
python3 code/run_all.py
```

This runs steps 1c to 5b in order and writes `data/articles.csv`. It needs no internet and no genderize.io key, because it starts from the prize pages saved on December 19, 2026 and uses the answers of Crossref, OpenAlex and genderize.io saved in the repository (`data/03_metadata/publisher_answers.jsonl.gz` and `data/05_gender/genderize_answers_2026-12-20.json`). Running it again gives the same files.

What each step should report:

| Step | Command | Expected |
|---|---|---|
| 1c | `python3 code/01c_extract_asa_winners.py 2026-12-19` | 1,552 entries read from the ASA pages |
| 1d | `python3 code/01d_extract_european_winners.py 2026-12-19` | 173 entries read from the European pages |
| 2a | `python3 code/02a_build_winner_list.py` | 1,727 entries (2 of them added by a decision) become **1,400 winning entries**; 327 are left out, with the reason, in `left_out.csv` |
| 3a | `python3 code/03a_find_dois.py` | every one of the 1,228 titles settled; 7 by a row of `doi_decisions.csv`. Some articles appear under two spellings, so 1,228 titles are 1,208 articles |
| 3b | `python3 code/03b_build_table.py` | 1,400 rows, 1,208 different articles |
| 4a | `python3 code/04a_clean_table.py` | 1,683 author names, 193 journals |
| 5a | `python3 code/05a_genderize_names.py` | 947 first names, 0 to send |
| 5b | `python3 code/05b_apply_hand_codes.py` | every author has a code; writes `data/articles.csv` |

**Collect everything again.** Use a new date, so the old copies are kept, and then work through the steps one at a time:

| Step | Command | What to do afterwards |
|---|---|---|
| 1a | `python3 code/01a_fetch_asa_pages.py 2027-01-15` | Check that no page failed |
| 1b | `python3 code/01b_fetch_european_pages.py 2027-01-15` | Same. Two pages are fixed Internet Archive copies, so check the live sites for newer winners |
| 1c | `python3 code/01c_extract_asa_winners.py 2027-01-15` | If it reports a new heading, add it to `data/00_prizes/asa_page_headings.csv` and rerun |
| 1d | `python3 code/01d_extract_european_winners.py 2027-01-15` | If it stops, a page has changed and its reading rule needs updating |
| 2a | `python3 code/02a_build_winner_list.py` | **By hand:** read `left_out.csv`; an entry the rules get wrong becomes a row in `data/02_apply_rules/decisions.csv`, then rerun. It stops if a decision no longer fits the pages |
| 3a | `python3 code/03a_find_dois.py` | About 30 minutes for new titles. **By hand:** settle each title marked `review` or `none` in `winner_matches.csv` with a row in `data/03_metadata/doi_decisions.csv`, then rerun |
| 3b | `python3 code/03b_build_table.py` | Nothing to do |
| 4a | `python3 code/04a_clean_table.py` | **By hand:** read `author_name_pairs.csv`; anything the rules get wrong becomes a row in `data/04_clean/corrections.csv`, then rerun |
| 5a | `python3 code/05a_genderize_names.py` | Sends each first name without a saved answer to genderize.io. Needs a key in `GENDERIZE_API_KEY` (to paste it without showing it: `read -rs "GENDERIZE_API_KEY?Key: "; export GENDERIZE_API_KEY`) |
| 5b | `python3 code/05b_apply_hand_codes.py` | **By hand:** look up each author marked `look up` in `uncertain_names.csv`, add a row to `data/05_gender/hand_codes.csv` with the link, and rerun until it says that every author has a code |

Then change `PAGE_DATE` in `code/run_all.py` to the new date, so the one command uses the new pages. To ask Crossref and OpenAlex again instead of using the saved answers, delete `publisher_answers.jsonl.gz` first; the databases change over time, so the result may differ slightly.

## What was done by hand

The scripts apply the same rules to every row. What the rules cannot settle is written in four files, one per step, each row with the reason, who decided and when:

| File | Step | What it holds | Rows |
|---|---|---|---|
| [`data/02_apply_rules/decisions.csv`](data/02_apply_rules/decisions.csv) | 2 | The decision log: the sample rules, the prizes kept or left out, and winners added, excluded or corrected by hand | 59 |
| [`data/03_metadata/doi_decisions.csv`](data/03_metadata/doi_decisions.csv) | 3 | DOIs the searches cannot find, and articles that have none | 7 |
| [`data/04_clean/corrections.csv`](data/04_clean/corrections.csv) | 4 | Titles and names the rules cannot know, such as a title the prize page cuts short, or the same person under two surnames | 7 |
| [`data/05_gender/hand_codes.csv`](data/05_gender/hand_codes.csv) | 5 | Authors whose gender was looked up by hand, applied after genderize.io | 224 |

The decision log was put together on December 19, 2026 from earlier notes, so where the person or date had not been written down, it says so or is blank. Of the 224 hand codes, 36 have a link to the source so far; the others date from the original review, where the source was not recorded. The `Notes` column of `articles.csv` is written by the scripts: it says which of these decisions a row uses, and where the journal or year comes from the publisher record instead of the prize page.

Websites change. Pages fetched on another day can differ, which is why dated copies are kept, with the address and time of each in `manifest.csv`.

Open tasks are in [`docs/next_steps.md`](docs/next_steps.md).

## Citation

If you use this dataset, please cite it as an in-progress research project by [Lydia Camp](https://lydiagcamp.github.io) (2026).
