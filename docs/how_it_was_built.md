# How the dataset was built

This page is for anyone who wants to check or rerun the work. The short version is in the [README](../README.md).

## How the folder is organized

Numbers are the same everywhere: anything that starts with `01` belongs to step 1. Letters give the order within a step. Step 0 is the preparation: the rules and the list of prizes. Work with the data starts at step 1.

```
README.md          start here
requirements.txt   Python packages needed
data/              the two main tables, plus one numbered folder per step
code/build/        the scripts that build the dataset, numbered by step, and run_all.py, which runs them in order
docs/              sample rules, gender coding, data dictionary, this page
```

## The steps

Each step reads the files of the step before and writes its own, so every step can be checked separately. The last step, 8j, writes `data/articles.csv`.

| Step | What happens | Where | Status |
|---|---|---|---|
| 0a. Define the rules | Decide what counts as a winner | [`docs/00_sample_rules.md`](00_sample_rules.md) | Done |
| 0b. Choose the prizes | List the prizes and record why any are excluded | `data/awards.csv`, `data/00_prizes/`, `docs/00_sample_rules.md` | Done |
| 1. Collect the winners | Save dated copies of the prize pages and read the winners from them | `code/build/01a` to `01d`; `data/01_winner_pages/` | Done |
| 2. Apply the rules | Keep the entries that meet the rules, plus the decisions in the decision log | `code/build/02a`; `data/02_apply_rules/` | Done |
| 3. Add the metadata | Find each article's DOI, journal and year in Crossref and OpenAlex, then build the table | `code/build/03a`, `03b`; `data/03_metadata/` | Done. 5 articles have no DOI |
| 4. Clean names, titles and journals | Same style rules for every row, and one spelling per person | `code/build/04a`; `data/04_clean/` | Done |
| 5. Code gender | Run genderize.io on every first name, then look up uncertain names by hand | `code/build/05a`, `05b`; `data/05_gender/`; [`docs/05_gender_coding.md`](05_gender_coding.md) | Done: 1,675 authors coded |
| 5c. Look up institutions | Look up each article in OpenAlex by its DOI and match its authors by name | `code/build/05c`; `data/05_institutions/` | Done December 28, 2026, after the freeze: found for 2,023 of 2,142 authors |
| 5d. Fill in institutions | A language model (Gemma 4 31B) reads the articles of the others, and a script checks that each quote is in the article | `code/build/05d`; `code/promptbook/institutions_v2.md`; `data/05_institutions/` | Done December 28, 2026: 107 authors with one or more institutions and 5 independent authors; 11 entered by hand (4 of them after check 6c); none missing |
| 5e. Add prestige | Mark the articles with authors in the US, at Ivy League universities, at the 25 US universities ranked highest in sociology, and at these, the 9 non-US universities in the global top 25, or MIT (elite) | `code/build/05e`; `data/05_institutions/` | Done December 28, 2026 |
| 6. Random check | Draw 160 of the 14,587 cells that can be checked, with a fixed seed, and check each one by hand. 0 or 1 wrong cells means, with 95% confidence, that fewer than 3% of all cells are wrong | `code/build/06a`, `06b` (run on their own, after `run_all.py`); `data/06_random_check/` | Done: 0 of 160 cells wrong, so with 95% confidence fewer than 1.9% of all cells are wrong |
| 6c. Check the institutions | Draw 30 of the author institutions at random, plus 20 of those found by the model, and check each by hand | `code/build/06c` (run on its own); `data/06_random_check/` | Done December 29, 2026: 1 of the 30 random ones was wrong (with 95% confidence, fewer than 14.9% are), and 1 of the 20 from the model. Both listed one institution too many; corrected in `manual_institutions.csv` |
| 7. Freeze the dataset | Save a final version that no longer changes | git tags `v1.0` and `v1.1`; `data/SHA256SUMS.txt` | Done: version 1.0, December 21, 2026; version 1.1, December 29, 2026 |
| 8. Code the methods | A language model (Gemma 4 31B) reads each article three times and lists its methods; a method is kept if at least two of the three runs list it | `code/build/08a` to `08p`; `code/promptbook/`; `data/08_methods/` | Done December 28, 2026: all 1,208 articles. 28 of 30 random articles judged acceptable |

Still to come: 9, descriptive results.

## Running it

`python3 code/build/run_all.py` runs steps 1c to 5e and 8j in order and writes `data/articles.csv`. It needs no internet and no genderize.io key, because it starts from the prize pages saved on December 19, 2026 and uses the answers of Crossref, OpenAlex and genderize.io saved in the repository (`data/03_metadata/publisher_answers.jsonl.gz`, `data/05_gender/genderize_answers_2026-12-20.json` and `data/05_institutions/openalex_answers_2026-12-28.jsonl.gz`), and the answers of the language model (`data/05_institutions/model_answers_v2.jsonl` and `data/08_methods/llm/`). Running it again gives the same files.

What each step should report:

| Step | Command | Expected |
|---|---|---|
| 1c | `python3 code/build/01c_extract_asa_winners.py 2026-12-19` | 1,552 entries read from the ASA pages |
| 1d | `python3 code/build/01d_extract_european_winners.py 2026-12-19` | 173 entries read from the European pages |
| 2a | `python3 code/build/02a_build_winner_list.py` | 1,727 entries (2 of them added by a decision) become **1,400 winning entries**; 327 are left out, with the reason, in `left_out.csv` |
| 3a | `python3 code/build/03a_find_dois.py` | every one of the 1,228 titles settled; 7 by a row of `doi_decisions.csv`. Some articles appear under two spellings, so 1,228 titles are 1,208 articles |
| 3b | `python3 code/build/03b_build_table.py` | 1,400 rows, 1,208 different articles |
| 4a | `python3 code/build/04a_clean_table.py` | 1,683 author names, 193 journals |
| 5a | `python3 code/build/05a_genderize_names.py` | 947 first names, 0 to send |
| 5b | `python3 code/build/05b_apply_hand_codes.py` | every author has a code; writes `data/05_institutions/articles_without_methods.csv` |
| 5c | `python3 code/build/05c_openalex_institutions.py` | 1,203 DOIs, 0 to look up; 119 of 2,142 authors to fill in |
| 5d | `python3 code/build/05d_fill_institutions.py` | 2,019 from OpenAlex, 107 from the model, 5 independent, 11 by hand, 0 missing; adds the institutions |
| 5e | `python3 code/build/05e_add_prestige.py` | 175 articles with an Ivy League author, 507 with a top 25 author, 571 with an elite author |
| 8j | `python3 code/build/08j_merge_methods.py --prompt v6 --model gemma --run majority` | 1,400 rows, 1,208 articles; writes `data/articles.csv` |

**Collect everything again.** Use a new date, so the old copies are kept, and then work through the steps one at a time:

| Step | Command | What to do afterwards |
|---|---|---|
| 1a | `python3 code/build/01a_fetch_asa_pages.py 2027-01-15` | Check that no page failed |
| 1b | `python3 code/build/01b_fetch_european_pages.py 2027-01-15` | Same. Two pages are fixed Internet Archive copies, so check the live sites for newer winners |
| 1c | `python3 code/build/01c_extract_asa_winners.py 2027-01-15` | If it reports a new heading, add it to `data/00_prizes/asa_page_headings.csv` and rerun |
| 1d | `python3 code/build/01d_extract_european_winners.py 2027-01-15` | If it stops, a page has changed and its reading rule needs updating |
| 2a | `python3 code/build/02a_build_winner_list.py` | **By hand:** read `left_out.csv`; an entry the rules get wrong becomes a row in `data/02_apply_rules/decisions.csv`, then rerun. It stops if a decision no longer fits the pages |
| 3a | `python3 code/build/03a_find_dois.py` | About 30 minutes for new titles. **By hand:** settle each title marked `review` or `none` in `winner_matches.csv` with a row in `data/03_metadata/doi_decisions.csv`, then rerun |
| 3b | `python3 code/build/03b_build_table.py` | Nothing to do |
| 4a | `python3 code/build/04a_clean_table.py` | **By hand:** read `author_name_pairs.csv`; anything the rules get wrong becomes a row in `data/04_clean/corrections.csv`, then rerun |
| 5a | `python3 code/build/05a_genderize_names.py` | Sends each first name without a saved answer to genderize.io. Needs a key in `GENDERIZE_API_KEY` (to paste it without showing it: `read -rs "GENDERIZE_API_KEY?Key: "; export GENDERIZE_API_KEY`) |
| 5b | `python3 code/build/05b_apply_hand_codes.py` | **By hand:** look up each author marked `look up` in `uncertain_names.csv`, add a row to `data/05_gender/hand_codes.csv` with the link, and rerun until it says that every author has a code |
| 5c | `python3 code/build/05c_openalex_institutions.py` | Looks up new DOIs in OpenAlex; no key needed |
| 5d | `python3 code/build/05d_fill_institutions.py --ask` | Asks the model about the authors OpenAlex does not have. Needs the texts of step 8c and an OpenRouter key; all 90 articles cost $0.10. **By hand:** an author still missing can be added to `manual_institutions.csv` |
| 5e | `python3 code/build/05e_add_prestige.py` | **By hand:** add the name of any new ranked university to `Institution` in `sociology_ranking.csv` |

Then change `PAGE_DATE` in `code/build/run_all.py` to the new date, so the one command uses the new pages. To ask Crossref and OpenAlex again instead of using the saved answers, delete `publisher_answers.jsonl.gz` first; the databases change over time, so the result may differ slightly.

## What was done by hand

The scripts apply the same rules to every row. What the rules cannot settle is written in six files, each row with the reason, who decided and when:

| File | Step | What it holds | Rows |
|---|---|---|---|
| [`data/02_apply_rules/decisions.csv`](../data/02_apply_rules/decisions.csv) | 2 | The decision log: the sample rules, the prizes kept or left out, and winners added, excluded or corrected by hand | 59 |
| [`data/03_metadata/doi_decisions.csv`](../data/03_metadata/doi_decisions.csv) | 3 | DOIs the searches cannot find, and articles that have none | 7 |
| [`data/04_clean/corrections.csv`](../data/04_clean/corrections.csv) | 4 | Titles and names the rules cannot know, such as a title the prize page cuts short, or the same person under two surnames | 7 |
| [`data/05_gender/hand_codes.csv`](../data/05_gender/hand_codes.csv) | 5 | Authors whose gender was looked up by hand, applied after genderize.io | 229 |
| [`data/05_institutions/manual_institutions.csv`](../data/05_institutions/manual_institutions.csv) | 5d | Authors whose institution was entered by hand | 11 |
| [`data/05_institutions/elite_additions.csv`](../data/05_institutions/elite_additions.csv) | 5e | Institutions counted as elite although the US ranking does not cover them | 11 |

