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
- **Jacobs & O'Brien:** check whether the article is from 1998 or 1999.

## Step 4: cleaning

- **Two names spelled as the publisher spells them:** ChangHwan Kim (as Chang Hwan Kim) and Andréa Becker (as Andrea Becker). Left as they are for now; to change them, add a row to `data/04_clean/corrections.csv` citing the author's own page.
- **Step 3b** will need the full publisher answers, which the saved copy leaves out.

## Step 5: gender

- **Add the missing links:** 188 of the 224 rows in `hand_codes.csv` have no source recorded. They date from the original review.
- **Michele Vespe** is coded `unknown`: no page with a pronoun was found.

## Steps 6 and 7

- **Step 6:** draw a random 10% of the articles with a fixed seed and check them by hand.
- **Step 7:** save the frozen version.

## After the dataset is frozen

- **Step 8, `Primary_Method`:** code with a language model on full texts, and check a sample.
- **Step 9, descriptive results and paper:** update the article count in the abstract ("more than 1,250" becomes "more than 1,200"); rerun the gender report, because the copy in `archive/` uses old numbers.
- **Books dropped:** the percentage can be estimated from `extracted_winners.csv`, which lists books on the ASA pages.
