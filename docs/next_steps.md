# Next Steps

Updated December 20, 2026. Step numbers match the README.

## Step 0: prizes

- **European Academy of Sociology Prize for Best Article:** get the full list of winners; the site blocks scripts.

## Step 2: winners

- **Not confirmed on a saved page:** Bygren, "Do Employers Prefer Fathers?" (`esr_best_article`, runner-up 2018). Find a source or remove it.
- **Confirm one correction:** `C04` in `decisions.csv` adds danah boyd as second author of *The Resource Bind*.
- **No published version found:** Collom/Aronson (`polsoc_distinguished` 1997); left out of the list.

## Step 3: metadata

- **Confirm the DOIs chosen by Claude:** rows in `doi_decisions.csv` marked "not yet confirmed".
- **Confirm how to treat the article with 85 authors:** `R12` in `decisions.csv`.
- **Check author names added on December 20, 2026** for different spellings of the same person.
- **Mueller, *Producing Colorblindness*:** check whether it appeared online in 2016; `Year_Published` is 2017.
- **Partly verified citations:** Silver (*Review* 1995) and Facio (*Global Development Studies* 1998), see `Notes`.
- **Step 3b** still needs to be adapted to the new files, then run.

## Step 4: gender

- **Code the 202 authors without a gender code:** run `04a_genderize_names.py`, then research the uncertain names by hand.

## Steps 5 and 6

- Draw and check a random 10%, then save the frozen version.

## After the dataset is frozen

- **Step 7, `Primary_Method`:** code with a language model on full texts, and check a sample.
- **Step 8, descriptive results and paper:** update the article count in the abstract; rerun the gender report, because the copy in `archive/` uses old numbers.
- **Books dropped:** the percentage can be estimated from `extracted_winners.csv`, which lists books on the ASA pages.
