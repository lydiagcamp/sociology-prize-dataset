# Data Dictionary

## `data/articles.csv` (1,400 rows — one per article-prize pair; 1,208 unique articles)

| Column | Description |
|---|---|
| `Award_ID` | Slug identifying the award; joins to `awards.csv` |
| `Award_Name` | Full name of the award/prize |
| `Subfield` | ASA section or subfield the award belongs to |
| `Title` | Article title |
| `Author_1`...`Author_9` | Author names in order; blank if the article has fewer authors |
| `Author_1_Gender`...`Author_9_Gender` | Gender code for the corresponding author: `male`, `female`, `nonbinary`, `unknown` (researched but undeterminable), or blank (no such author, or an author of the 85-author article, which is left out of the gender analysis) |
| `Year_Won` | Year the prize was awarded |
| `Year_Published` | Year the article was first published, online or in print (the earlier of the publisher's dates) |
| `Journal` | Journal of publication, with one spelling per journal (193 distinct journals) |
| `DOI` | Digital Object Identifier, where available (1,204 of 1,208 articles). Mostly matched automatically through Crossref and OpenAlex; not checked one by one by hand |
| `Prize_Type` | Award category/type as named on the award's own page (e.g. "Winner", "Best Article Award") |
| `Prize_Rank` | `Prize_Type` collapsed into three categories: `Winner`, `Honorable Mention`, `Runner-up` |
| `Author_Count` | Number of authors on the article. One article has 85 authors; only the first nine are listed, and it is left out of the gender analysis only (decision R12) |
| `Primary_Method` | Primary methodological approach (not yet coded; currently blank for all rows) |
| `Source_Award_Page` | URL or citation for the source used to identify the winner |
| `Notes` | Free-text notes, e.g. disambiguation or edge cases |
| `ASA` | `1` if an ASA section award, `0` otherwise (European/other) |

## `data/awards.csv` (66 rows — one per award/prize)

| Column | Description |
|---|---|
| `Award_ID` | Slug identifying the award; primary key |
| `Award_Name` | Full name of the award/prize |
| `Sponsoring_Body` | Organization that sponsors the award |
| `Subfield` | ASA section or subfield the award belongs to |
| `Level` | Award level/scope (e.g. section-level, association-level) |
| `First_Year_Given` | First year the award was given |
| `Frequency` | How often the award is given (e.g. annual, biennial) |
| `Source_URL` | URL for the award's official page |
| `Selection_Criteria_Text` | Free text describing selection criteria, where available |
| `Notes` | Free-text notes |
| `ASA` | `1` if an ASA section award, `0` otherwise (European/other) |

## `data/02_apply_rules/dropped_rows.csv` (37 rows — one per winner removed in data review)

Has the same columns as `articles.csv`, plus:

| Column | Description |
|---|---|
| `Drop_Category` | Why the row is out of scope: `book`, `book_chapter`, `report`, `student_paper_award`, `not_in_english`, or `no_source` (no saved page or decision names it as a winner) |
| `Drop_Reason` | Why the row was removed |
| `Drop_Evidence` | Source used to establish the reason |
| `Drop_Date` | Date the row was removed |

## `data/00_prizes/dropped_awards.csv` (1 row — one per prize removed from the sample)

Has the same columns as `awards.csv`, plus `Drop_Reason` and `Drop_Date`.

## Gender coding

Gender codes (`male`/`female`/`nonbinary`/`unknown`) were assigned via a genderize.io + manual-review process. See [`04_gender_coding.md`](04_gender_coding.md) for the full methodology and its limitations.

## `data/04_gender/`: files used by step 4

| File | Description |
|---|---|
| `author_name_pairs.csv` | Pairs of similar names found in the last run of step 4a, with OpenAlex IDs, ORCIDs and the verdict. Empty but for the pairs kept apart once the names are clean |
| `author_names.csv` | Each spelling that was replaced (`Listed_As`), the spelling used (`Use`), the reason and the evidence |
| `hand_codes.csv` | Authors looked up by hand: `Gender`, when it was checked, and the `Source` (a link, or `not recorded`). It combines the original review list, the corrections of November 2026 and the 25 authors looked up in December 2026, whose `Note` quotes the pronoun found or says who checked the page |
| `earlier_codes.csv` | The gender code of each author before the December 2026 rerun, kept for comparison |
| `articles_changes_2026-12-20_names.csv` | The 15 names changed in `articles.csv` by step 4a, and the 5 gender codes filled in as a result |
| `articles_changes_2026-12-20_gender.csv` | The 228 gender cells changed in `articles.csv` by step 4c: 227 filled in, and 1 blanked because it belongs to the 85-author article |
| `rerun_<date>/` | Results of steps 4b and 4c: `raw_answers.json`, `scores.csv`, `comparison.csv`, `uncertain_names.csv` and `articles_proposed.csv`, explained at the top of each script |

The two files below are from November 2026 and are kept for the record.

## `data/04_gender/genderize_rerun.csv` (852 rows — one per first name)

Scores from the November 2026 genderize.io rerun. `articles.csv` was not changed by it, and the winners added on December 20, 2026 are not in it. Fourteen first names are no longer used in `articles.csv` after later name corrections.

| Column | Description |
|---|---|
| `First_Name` | First word of the author name, letters and hyphens only |
| `Gender` | Gender predicted by genderize.io; blank if no prediction |
| `Probability` | Probability of the prediction |
| `Count` | Number of records supporting the prediction |
| `Needs_Review` | `True` if probability is below 0.90, count is below 20, or there is no prediction |

## `data/04_gender/genderize_comparison.csv` (1,465 rows — one per author name)

Compares the code in `articles.csv` with the rerun and the original run. Made before the winners of December 20, 2026 were added.

| Column | Description |
|---|---|
| `Author` | Author name as written in `articles.csv` |
| `First_Name` | First name submitted to genderize.io |
| `Author_Slots` | Number of times the name appears across rows of `articles.csv` |
| `Main_Code` | Gender code in `articles.csv` |
| `Rerun_Gender`, `Rerun_Probability`, `Rerun_Count`, `Rerun_Needs_Review` | Rerun result for the first name |
| `Original_Gender`, `Original_Probability`, `Original_Count`, `Original_Needs_Review` | Original run's result for the first name; blank if the name was not in that run |
| `Original_Manual_Code` | Code from the original manual review, where the person was reviewed |
| `Corrected_In_Review` | `True` if the code was corrected in the November 2026 data review |
| `Main_Matches_Rerun` | `True` if `Main_Code` equals `Rerun_Gender` |

## `data/03_metadata/doi_review.csv` (1,059 rows — one per unique article at the time)

The DOI proposed for each article in December 2026 and the publisher record it was matched to. `Review_Group` is `strong_match`, `flagged` (a title, author or journal difference; records compared, links not opened), `previously_confirmed`, `already_in_articles`, or `unresolved` (no DOI found). `Flag` gives the reason for a flag. `Approved` is unused.

## `data/00_prizes/asa_page_headings.csv` (273 rows — one per heading on the ASA pages)

Links each heading (`File`, `Page_Heading`) to its `Award_ID`. Headings with a blank `Award_ID` are skipped in step 1c.

## `data/01_winner_pages/` (dated copies of prize pages)

One folder per date under `asa/` and `european/`. `manifest.csv` gives each page's address, download time (`Fetched_UTC`), HTTP `Status` and checksum (`SHA256`). `extracted_winners.csv` in each dated folder lists every entry read from its pages, with the original wording in `Raw_Text`; its columns are explained at the top of `code/01c_extract_asa_winners.py`.

## `data/02_apply_rules/`

| File | Description |
|---|---|
| `comparison_<date>/asa_winner_comparison.csv` | Whether each winner is on the ASA page, in the data, or both |
| `comparison_<date>/asa_field_differences.csv` | Matched winners where the page and the data disagree on a field |
| `comparison_<date>/european_comparison.csv` | Each European article, and whether it was found on a saved page |
| `comparison_<date>/winner_list.csv` | The winner list built by step 2c from the pages and the decision log |
| `comparison_<date>/left_out.csv` | Every page entry that is not in the list, with the reason |
| `comparison_<date>/list_vs_articles.csv` | Each article in the list or in `articles.csv`, and whether the two agree |
| `decisions.csv` | The decision log, explained below |
| `asa_winners_on_hold.csv` | Earlier working list of missing winners, kept for the record: 89 marked `add`, 5 marked `leave out` with the reason |
| `european_winners_on_hold.csv` | Earlier working list of 12 missing European winners, kept for the record; all are now in `articles.csv` |

## `data/02_apply_rules/decisions.csv` (58 rows — one per decision)

| Column | Description |
|---|---|
| `Decision_ID` | `R` rule, `P` prize, `E` exclusion, `A` addition, `C` correction |
| `Action` | `exclude`, `add` and `correct` are applied by step 2c; the others are for the record |
| `Award_ID` | The award concerned, if any |
| `Entry_Text` | Words that identify the entry on the page; blank if the page has no such entry |
| `Year_Won`, `Rank`, `Authors`, `Title` | For `add` and `correct`, the values to use; for `exclude`, for information only |
| `Decision`, `Reason`, `Evidence` | What was decided, why, and the source |
| `Decided_By`, `Decision_Date` | Who decided and when; "not recorded" or blank if it was not written down at the time |

## `data/03_metadata/winner_matches.csv` (1,231 rows — one per different title in the winner list)

Written by step 3a from the winner list, without using `articles.csv`.

| Column | Description |
|---|---|
| `Title_Key` | The title in lower case without punctuation; links this file to `doi_decisions.csv` |
| `Title`, `Authors`, `Year_Published`, `Journal` | As printed on the prize page |
| `N_Prize_Rows`, `Award_IDs` | How many times the article is in the winner list, and for which prizes |
| `Match_Status` | `auto` (safe match), `review` (a person should look) or `none` |
| `Match_Source` | `decision`, `doi_on_page`, `crossref_search` or `openalex_search` |
| `Why` | What is uncertain, if anything |
| `Title_Sim`, `Year_Diff`, `Author_Match`, `Journal_Sim` | How well the page and the publisher record agree |
| `DOI`, `OpenAlex_ID` | Identifiers of the matched record |
| `Pub_Type`, `Pub_Title`, `Pub_Authors`, `Pub_Journal` | From the publisher record |
| `Pub_Year` | The earliest date in the publisher record, online or in print |

## `data/03_metadata/doi_decisions.csv` (35 rows)

DOIs chosen by hand for articles that step 3a could not match safely. `DOI` is `none` if the article has no DOI. `Reason`, `Decided_By` and `Decision_Date` record why, who and when.

## `data/03_metadata/metadata_vs_articles.csv`

Written by step 3c: each field where the publisher record and `articles.csv` differ.

## `data/03_metadata/articles_proposed.csv` (1,400 rows) and `articles_changes.csv`

Written by step 3d. `articles_proposed.csv` has the same columns as `articles.csv` and replaces it once approved. `articles_changes.csv` lists every row `added`, `changed` or `removed`. A row that is not in the winner list is removed (decision R13). Gender is blank for authors not yet coded. Both files are rewritten at every run; `articles_changes_2026-12-20.csv` is the permanent record of the update made that day (147 rows added, 13 corrections, 1 removed), `articles_changes_2026-12-20_eas.csv` of the 20 rows added later that day for the European Academy of Sociology prize, and `articles_changes_2026-12-20_r13.csv` of the one row removed because it had no source.

## `data/03_metadata/article_matches.csv` (1,059 rows)

Best Crossref or OpenAlex match for each article, from an earlier version of step 3a that read `articles.csv`. The seven articles added in December 2026 are not in it. `Match_Status` is `auto`, `review` or `none`; `Confirmed_DOI` is filled in by hand.

## `data/04_gender/original_run/`

The original genderize.io results (`gender_lookup.csv`) and the names researched by hand, with the code chosen in `Confirmed_Gender` (`gender_review_needed.csv`).

## Known limitations

- `Primary_Method` is not yet populated.
- Book prizes and student-paper awards (e.g. ASA Ronald Burt Outstanding Student Paper Award) are intentionally excluded; article prizes are otherwise not restricted by career stage. Where a single prize alternated between honoring a book and an article across different years, only article years were retained.
- The sample covers journal articles only. Books found in review, book chapters (including chapters in recurring book series), and reports are logged in `dropped_rows.csv`.
- Book winners excluded when the dataset was built were not stored as rows; `dropped_rows.csv` holds only the one book found later. A percentage of books dropped has not been computed; it requires counting the books in `extracted_winners.csv`.
- The Reinhard Bendix Prize was removed as a graduate student paper award (24 rows). Eligibility rules for the other prizes have not all been checked, and `Selection_Criteria_Text` is blank in `awards.csv`.
- Author name variants were merged in the November 2026 data review, with each change recorded in `Notes`. Step 4a checked all names again on December 20, 2026 and replaced ten more spellings. The 1,683 names approximate people: a name change with no similar spelling would not have been detected, and two people sharing one exact name would be counted once.
- A few journal names are short forms of the official title (e.g. Socius, Labor), and titles and journal names generally omit commas.
