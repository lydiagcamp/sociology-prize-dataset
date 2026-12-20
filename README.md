# Sociology Prize Dataset

The sociology articles that won a prize, and the prizes they won. Built to study what the discipline recognizes as innovative work.

| File | What it holds |
|---|---|
| [`data/articles.csv`](data/articles.csv) | One row per article and prize: 1,400 rows, 1,208 articles |
| [`data/awards.csv`](data/awards.csv) | One row per prize: 66 prizes, 57 from the American Sociological Association and 9 European |

**Sample:** journal articles in English that won a sociology article prize announced by December 31, 2026, from 1980 on. Student-only and early-career-only prizes are left out. Honorable mentions and runners-up are included and flagged.

**Status:** in progress. The final random check has not been done yet.

## Rebuild it

With Python 3, from this folder:

```
pip install -r requirements.txt
python3 code/run_all.py
```

This rebuilds `data/articles.csv` from the saved prize pages and the saved answers of Crossref, OpenAlex and genderize.io. It needs no internet and gives the same table every time.

## Learn more

- [Data dictionary](docs/data_dictionary.md): every column and file
- [Sample rules](docs/00_sample_rules.md): what counts as a winner
- [Gender coding](docs/05_gender_coding.md): how author gender was coded, and its limits
- [How the dataset was built](docs/how_it_was_built.md): each step, what it should report, and what was decided by hand

## Citation

If you use this dataset, please cite it as an in-progress research project by [Lydia Camp](https://lydiagcamp.github.io) (2026).
