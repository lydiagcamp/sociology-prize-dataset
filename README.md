# Sociology Prize Dataset

The sociology articles that won a prize, and the prizes they won. Built to study what the discipline recognizes as innovative work.

| File | What it holds |
|---|---|
| [`data/articles.csv`](data/articles.csv) | One row per article and prize: 1,400 rows, 1,208 articles |
| [`data/awards.csv`](data/awards.csv) | One row per prize: 66 prizes, 57 from the American Sociological Association and 9 European |

**Sample:** journal articles in English that won a sociology article prize announced by December 31, 2026, from 1980 on. Student-only and early-career-only prizes are left out. Honorable mentions and runners-up are included and flagged.

**Version:** 1.0, frozen on December 21, 2026 (git tag `v1.0`). A random check of 160 cells found no errors. The fingerprints of both files are in [`data/SHA256SUMS.txt`](data/SHA256SUMS.txt); `shasum -a 256 -c SHA256SUMS.txt`, run in `data/`, confirms you have the current files. On December 27, 2026 the empty column `Primary_Method` was removed from `articles.csv`, because the methods are now coded in step 8; nothing else changed. On December 28, 2026 the columns `Author_1_Institution` to `Author_9_Institution` and eight columns on the prestige of the institutions were added (steps 5c to 5e); the random check did not cover them. The tag `v1.0` holds the file as it was before.

## Rebuild it

With Python 3, from this folder:

```
pip install -r requirements.txt
python3 code/build/run_all.py
```

This rebuilds `data/articles.csv` from the saved prize pages and the saved answers of Crossref, OpenAlex, genderize.io and a language model. It needs no internet and gives the same table every time.

## Learn more

- [Data dictionary](docs/data_dictionary.md): every column and file
- [Sample rules](docs/00_sample_rules.md): what counts as a winner
- [Gender coding](docs/05_gender_coding.md): how author gender was coded, and its limits
- [How the dataset was built](docs/how_it_was_built.md): each step, what it should report, and what was decided by hand

## Citation

If you use this dataset, please cite it as an in-progress research project by [Lydia Camp](https://lydiagcamp.github.io) (2026).
