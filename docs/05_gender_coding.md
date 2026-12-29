# Gender Coding Methodology

## Steps

1. **Clean the author names** (step 4a, `code/build/04a_clean_table.py`), so that each person has one spelling and is counted once.
2. **Send every different first name to genderize.io** (`code/build/05a_genderize_names.py`). A first name that is only an initial is not sent. A name with accents uses the answer for the same name without accents ("Balázs" uses "Balazs"). The answers are saved in `data/05_gender/genderize_answers_2026-12-20.json`, so a rerun sends nothing.
3. **Flag the uncertain names:** probability below 0.90, count below 20, or no answer.
4. **Look up every flagged author by hand** and record the code and the source in `data/05_gender/hand_codes.csv`. A code is given only where a page uses a pronoun for that person; otherwise the code is `unknown`.
5. **Apply the codes** (`code/build/05b_apply_hand_codes.py`). A hand-checked code always comes before a genderize.io answer. The script reports any author still without a code, and writes the table with gender, `data/05_institutions/articles_without_methods.csv`. `data/05_gender/gender_codes.csv` shows, for each author, whether the code comes from genderize.io or from the hand review.

## How two spellings are matched

Names with exactly the same spelling are treated as one person. Names that are only similar are compared in OpenAlex, using one article of each:

- **Same OpenAlex author ID or ORCID:** one person.
- **Both have an ID and the IDs differ:** two people.
- **An ID is missing:** one person only if the letters are the same, ignoring accents, capitals and full stops. Otherwise the names are left alone.

This assumes that OpenAlex identifies authors correctly. It cannot find a person who changed their surname, or separate two people with exactly the same name.

## History and method

Author gender was coded using a combination of algorithmic prediction and manual verification. Author first names were submitted to the genderize.io API, which returns a predicted gender, a probability, and a supporting count from historical name registries. Out of 1,569 unique authors, there were 862 unique first-name tokens in the dataset. Using these first name tokens, names with probability below 0.90 or count below 20 was flagged for manual review, since low-probability or low-count predictions aren't reliable enough to code automatically. This flagged 197 individuals — 12.6% of the 1,569 unique authors. These counts describe the original coding run, before data review reduced the sample to 1,454 unique author names. Additions since then, and the name cleaning below, bring it to 1,683. The article with 85 authors is left out of the gender analysis (decision R12), which leaves 1,675 authors with 947 different first names.

For each flagged person, gender was determined through manual research rather than the algorithmic guess: searching for personal or faculty websites, Google Scholar profiles, published bios, and authoritative third-party writing (interviews, news coverage, profiles), coding gender based on self-identified pronouns or third-person description by others rather than inferring from the name alone. When multiple pronouns appeared together (e.g., "they/she"), the first-listed pronoun was used to assign gender. When an author's pages used different pronouns, the most recent professional page or biography that used a pronoun for them was followed. Where no reliable identifying information could be found after this search — 5 individuals — gender was coded as unknown rather than guessed. For simplicity's sake, gender was coded as `male`, `female`, `nonbinary`, and `unknown`. Names above both thresholds kept their genderize.io code and were not individually verified, except that in December 2026 the codes were compared with the author biographies printed in some of the articles. This corrected five genderize.io codes. The final codes are 872 `male`, 788 `female`, 10 `nonbinary` and 5 `unknown`. 

This process should be read with some caution. Predicting or coding gender from names risks the imposition of a binary, essentialist category onto individuals whose gender identity may not be legible from public records. Similarly, genderize.io's training data can reproduce cultural and linguistic biases about which names "count" as male or female. Prioritizing third-person description and self-identified pronouns over name-based guessing for uncertain names was an attempt to mitigate this bias, but doesn't eliminate the underlying problem that gender is being inferred by an outside observer rather than reported by the subject.
