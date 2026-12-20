# Next Steps

Updated December 19, 2026. Step numbers match the README.

## Step 2: prizes

- **BSA Climate Change Study Group Article Prize (2012-2018):** approved December 19, 2026. Add it to `awards.csv` and collect its winners (19 winners, 3 special mentions).
- **European Academy of Sociology Prize for Best Article:** get the full list of winners; the site blocks scripts.
- **ASA sections not in `awards.csv`:** the Science, Knowledge and Technology (Star-Nelkin) and Indigenous Peoples sections have award pages. Check them against the rule.

## Step 4: winners

- **Confirm the decisions proposed by Claude:** rows in `decisions.csv` whose `Decided_By` starts with "proposed by Claude".
- **Add the 101 winners on hold:** 89 in `asa_winners_on_hold.csv` (rows marked `add`) and 12 in `european_winners_on_hold.csv`. Each needs steps 5 and 6.
- **Winner or honorable mention?** Robbins (`altruism_outstanding` 2018) and Goldstein (`marxist_outstanding` 2015) are honorable mentions in the data but winners on the ASA page. Acosta/Braun is also unsettled.
- **Not confirmed on a saved page:** Bygren, "Do Employers Prefer Fathers?" (`esr_best_article`, runner-up 2018).
- **No published version found:** Collom/Aronson (`polsoc_distinguished` 1997).

## Step 5: metadata

- **Start from the new winner list:** `05a_match_articles.py` still reads `articles.csv`. It should read `winner_list.csv`, so that the whole dataset can be rebuilt from the beginning. Step 6 needs the same change.
- **Mueller, *Producing Colorblindness*:** check whether it appeared online in 2016; `Year_Published` is 2017.
- **Partly verified citations:** Silver (*Review* 1995) and Facio (*Global Development Studies* 1998), see `Notes`.
- **Run `05b_pull_openalex.py`** once the winners on hold are in.

## Steps 7 and 8

- Draw and check a random 10%, then save the frozen version.

## After the dataset is frozen

- **`Primary_Method`:** code with a language model on full texts, and check a sample.
- **Books dropped:** the percentage can be estimated from `extracted_winners.csv`, which lists books on the ASA pages.
- **Gender report:** needs a full rerun. The copy in `archive/` uses old numbers.
