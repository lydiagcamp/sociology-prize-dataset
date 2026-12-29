# Sociology Prize Dataset

The sociology articles that won a prize, and the prizes they won. Built to study what the discipline recognizes as innovative work.

| File | What it holds |
|---|---|
| [`data/articles.csv`](data/articles.csv) | One row per article and prize: 1,400 rows, 1,208 articles. Includes the authors, their gender and institutions, and the methods |
| [`data/awards.csv`](data/awards.csv) | One row per prize: 66 prizes, 57 from the American Sociological Association and 9 European |

**Sample:** journal articles in English that won a sociology article prize announced by December 31, 2026, from 1980 on. Student-only and early-career-only prizes are left out. Honorable mentions and runners-up are included and flagged.

**Version:** 1.1, December 29, 2026 (git tag `v1.1`). It adds the authors' institutions and the research methods of each article, and corrects 12 gender codes. The first version is still available under the tag `v1.0`.

## How each part was coded and checked

| Part | How it was coded | Check |
|---|---|---|
| Prizes, titles, authors, journals | Read from the prize pages, matched with Crossref and OpenAlex | 160 random cells, 0 wrong |
| Gender | genderize.io, and by hand for uncertain names | Included in the 160 cells; later compared with author biographies in the articles, 12 codes corrected |
| Institutions | OpenAlex, and a language model for the gaps | 30 random authors, 1 wrong (corrected) |
| Methods | A language model that read each article three times | 30 random articles, 28 judged acceptable (26 before a second look) |

The full texts of the articles are under copyright and are not included.

## Rebuild it

With Python 3, from this folder:

```
pip install -r requirements.txt
python3 code/build/run_all.py
```

This rebuilds `data/articles.csv` from the saved prize pages and the saved answers of Crossref, OpenAlex, genderize.io and the language model. It needs no internet and gives the same table every time. To check your copy, run `shasum -a 256 -c SHA256SUMS.txt` in `data/`.

## Learn more

- [Data dictionary](docs/data_dictionary.md): every column and file
- [Sample rules](docs/00_sample_rules.md): what counts as a winner
- [Gender coding](docs/05_gender_coding.md): how author gender was coded, and its limits
- [How the dataset was built](docs/how_it_was_built.md): each step, what it should report, and what was decided by hand

## Citation

If you use this dataset, please cite it as an in-progress research project by [Lydia Camp](https://lydiagcamp.github.io) (2026).
