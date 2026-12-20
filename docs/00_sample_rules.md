# Sample Rules

Decisions about single winners are in `data/02_apply_rules/decisions.csv`.

Approved by Lydia Camp on December 19, 2026.

## Rule

Prize-winning journal articles published in English, for prizes announced by December 31, 2026.

- **Included:** winners, plus honorable mentions and runners-up, which are flagged in `Prize_Rank`.
- **Excluded:** student-only and early-career-only prizes, books, chapters, reports and unpublished papers.
- **Source required:** an article is kept only if a saved page or a decision in the log names it as a prize winner (decision R13).
- **Shortlists and nominees** do not count as prizes.
- **Why English only:** the dataset compares prizes within English-language sociology. Claims should be limited to that.

## European prizes included

| Prize | Award_ID |
|---|---|
| SAGE Prize for Innovation/Excellence, one for each of the four British Sociological Association (BSA) journals | `bsa_sage_sociology`, `bsa_sage_cultural`, `bsa_sage_wes`, `bsa_sage_sro` |
| European Sociological Review Best Article of the Year | `esr_best_article` |
| Socio-Economic Review Best Article Prize | `sase_ser_best_article` |
| British Journal of Sociology (BJS) Prize | `bjs_prize` |
| BSA Climate Change Study Group Article Prize (2012-2018) | `bsa_climate_article` |
| European Academy of Sociology (EAS) Distinguished Publication Prize, articles only | `eas_publication_prize` |

The American Sociological Association (ASA) prizes are listed in `data/awards.csv`.

## Prizes considered and excluded

| Prize | Reason |
|---|---|
| Fritz Thyssen Prize for social science articles | Mainly German-language articles |
| REIS best article prize (Spain) | Not an English-language prize; only the 2009 and 2010 editions were found |
| Acta Sociologica Best Paper Award | No public list of winners found |
| Current Sociology and International Sociology best paper prizes | Run by the International Sociological Association; neither ASA nor European |
| BJS Early Career Prize; Sociology of Health & Illness New Writer's Prize | Early-career only |
| BSA Race & Ethnicity Study Group Paper Prize | Unpublished papers |
| BSA Philip Abrams Memorial Prize; Foundation for the Sociology of Health and Illness Book Prize | Books |
| BSA Phil Strong Memorial Prize | Research funding, not an article prize |
| ASA Ida B. Wells-Troy Duster Award | Early-career only |
| ASA Hacker-Mullins Student Paper Award | Graduate students only |
| ASA Robert K. Merton Award | Books |
| ASA Junior Theorist Award | Excluded by Lydia Camp, December 19, 2026 |

## Notes

- **Two ASA prizes added under the rule, confirmed by Lydia Camp:** the Star-Nelkin Paper Award (`skat_star_nelkin`) and the Indigenous Peoples and Native Nations Best Publication Award (`indigenous_best_publication`, article years only).
- **EAS Distinguished Publication Prize:** added on December 20, 2026 and approved by Lydia Camp. It can go to a book or an article, and only the articles are included. Authors must work at a European institution or study European societies; EAS Fellows and earlier winners are not eligible.
