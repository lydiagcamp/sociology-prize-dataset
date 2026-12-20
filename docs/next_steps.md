# Next Steps

Updated December 20, 2026. Step numbers match the README.

## Step 2: winners

- **Confirm one correction:** `C04` in `decisions.csv` adds danah boyd as second author of *The Resource Bind*.
- **No published version found:** Collom/Aronson (`polsoc_distinguished` 1997); left out of the list.

## Step 3: metadata

- **Confirm the DOIs chosen by Claude:** rows in `doi_decisions.csv` marked "not yet confirmed".
- **Mueller, *Producing Colorblindness*:** check whether it appeared online in 2016; `Year_Published` is 2017.
- **Partly verified citations:** Silver (*Review* 1995) and Facio (*Global Development Studies* 1998), see `Notes`.
- **Step 3b** still needs to be adapted to the new files, then run.

## Step 4: gender

- **Look up 25 authors:** they are marked `look up` in `data/04_gender/rerun_2026-12-20/uncertain_names.csv`. Add them to `hand_codes.csv` with a link, then rerun `04c`.
- **Add the missing links:** 188 of the 196 rows in `hand_codes.csv` have no source recorded.

## Steps 5 and 6

- Draw and check a random 10%, then save the frozen version.

## After the dataset is frozen

- **Step 7, `Primary_Method`:** code with a language model on full texts, and check a sample.
- **Step 8, descriptive results and paper:** update the article count in the abstract; rerun the gender report, because the copy in `archive/` uses old numbers.
- **Books dropped:** the percentage can be estimated from `extracted_winners.csv`, which lists books on the ASA pages.
