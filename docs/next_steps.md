# Next Steps

Updated December 19, 2026. Step numbers match the README.

## Step 2: prizes

- **European Academy of Sociology Prize for Best Article:** get the full list of winners; the site blocks scripts.

## Step 4: winners

- **Confirm one correction:** `C04` in `decisions.csv` adds danah boyd as second author of *The Resource Bind*.
- **147 winners are in the new list but not in `articles.csv`:** see `list_vs_articles.csv` (rows marked `only in new list`). Each needs steps 5 and 6.
- **Not confirmed on a saved page:** Bygren, "Do Employers Prefer Fathers?" (`esr_best_article`, runner-up 2018).
- **No published version found:** Collom/Aronson (`polsoc_distinguished` 1997).

## Step 5: metadata

- **Approve the proposed table:** read `data/05_metadata/articles_changes.csv`, then replace `articles.csv` with `articles_proposed.csv`. Move the removed Fantasia row to `dropped_rows.csv` at the same time.
- **Megastudy (Voelkel and others, *Science* 2024) has 85 authors:** the table has room for nine. The proposed row lists the first nine, with `Author_Count` 85.
- **Steps 5b and 6a** still need to be adapted to the new files.
- **Mueller, *Producing Colorblindness*:** check whether it appeared online in 2016; `Year_Published` is 2017.
- **Confirm the DOIs chosen by Claude:** rows in `doi_decisions.csv` marked "not yet confirmed".
- **Partly verified citations:** Silver (*Review* 1995) and Facio (*Global Development Studies* 1998), see `Notes`.
- **Run `05b_pull_openalex.py`** once the winners on hold are in.

## Steps 7 and 8

- Draw and check a random 10%, then save the frozen version.

## After the dataset is frozen

- **`Primary_Method`:** code with a language model on full texts, and check a sample.
- **Books dropped:** the percentage can be estimated from `extracted_winners.csv`, which lists books on the ASA pages.
- **Gender report:** needs a full rerun. The copy in `archive/` uses old numbers.
