# Next Steps

Updated December 19, 2026. Step numbers match the README.

## Step 2: prizes

- **European Academy of Sociology Prize for Best Article:** get the full list of winners; the site blocks scripts.
- **Confirm two ASA prizes** added under the rule: Star-Nelkin and Indigenous Peoples Best Publication.

## Step 4: winners

- **Confirm the decisions proposed by Claude:** rows in `decisions.csv` whose `Decided_By` starts with "proposed by Claude".
- **147 winners are in the new list but not in `articles.csv`:** see `list_vs_articles.csv` (rows marked `only in new list`). Each needs steps 5 and 6.
- **Winner or honorable mention?** Robbins (`altruism_outstanding` 2018) and Goldstein (`marxist_outstanding` 2015) are honorable mentions in the data but winners on the ASA page. Acosta/Braun is also unsettled.
- **Not confirmed on a saved page:** Bygren, "Do Employers Prefer Fathers?" (`esr_best_article`, runner-up 2018).
- **No published version found:** Collom/Aronson (`polsoc_distinguished` 1997).

## Step 5: metadata

- **Switch `articles.csv` to the new winner list:** step 5a now starts from `winner_list.csv`. Steps 5b and 6a still read the current `articles.csv`, which is only replaced once Lydia Camp approves.
- **Mueller, *Producing Colorblindness*:** check whether it appeared online in 2016; `Year_Published` is 2017.
- **Confirm the DOIs chosen by Claude:** rows in `doi_decisions.csv` marked "not yet confirmed".
- **Wrong DOI in `articles.csv`:** Rivera and Tilcsik, *Scaling Down Inequality*, has the DOI of a preprint (10.31235/osf.io/j2tw9). The article is 10.1177/0003122419833601.
- **Two valid DOIs:** five older articles have one DOI in `articles.csv` and another in Crossref (see `metadata_vs_articles.csv`). Choose which to keep.
- **Publication year:** five articles are one year earlier in `articles.csv` than in the publisher record (see `metadata_vs_articles.csv`).
- **Published in French:** Fantasia (*Actes de la Recherche en Sciences Sociales* 2001) may not fit the English-only rule.
- **Partly verified citations:** Silver (*Review* 1995) and Facio (*Global Development Studies* 1998), see `Notes`.
- **Run `05b_pull_openalex.py`** once the winners on hold are in.

## Steps 7 and 8

- Draw and check a random 10%, then save the frozen version.

## After the dataset is frozen

- **`Primary_Method`:** code with a language model on full texts, and check a sample.
- **Books dropped:** the percentage can be estimated from `extracted_winners.csv`, which lists books on the ASA pages.
- **Gender report:** needs a full rerun. The copy in `archive/` uses old numbers.
