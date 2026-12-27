# Promptbook versions

Each version is a separate file. Once it is listed here it is frozen: changes go in a new version, approved by Lydia Camp.
`SHA256SUMS.txt` holds the fingerprint of each version, and the script that runs the model refuses a version that was changed.

| Version | Date | What changed | Why |
|---|---|---|---|
| v1 | 2026-12-27 | First version | Written from the original outline, before any article was coded by hand or by a model |
| v2 | 2026-12-27 | "Stated" causal claims need the word cause or causal; new labels cluster_or_dimension_analysis and qualitative_content_analysis; descriptive_quantitative only when it is the only quantitative method; stricter simulation and panel_fixed_effects; results "not shown" excluded | Hand-coding the pilot, and its comparison with v1: 5 of 10 causal claims were wrong, all on causal wording (see `notes_for_v2.md`) |
| v3 | 2026-12-27 | One label, document_or_content_analysis, for archival and content analysis; background quotations are not a method; simulation includes what the authors call a simulation; factor analysis counts when it checks a measure; t-tests and fitted curves are descriptive unless regression results are reported | Disagreements between v2 and the pilot codes (see `notes_for_v3.md`) |
| v4 | 2026-12-27 | No causal claim: it will be worked out from the methods; only_theory is an explicit answer; a method counts wherever it is described, but not robustness checks; factor analysis that only checks a scale no longer counts; conversation analysis and open-ended written survey answers are document_or_content_analysis; qualitative comparative analysis is other; decompositions go with regression or description | Disagreements between v3 and the round 1 codes (see `notes_for_v4.md`) |
| v5 | 2026-12-27 | One sentence in document_or_content_analysis: counts or percentages that are reported as results are also descriptive_quantitative, unless another quantitative method is listed | v4's wording made the model leave out the counts of a content analysis (see `notes_for_v5.md`) |
| v6 | 2026-12-27 | A source of data that is mentioned only once counts if the authors say they collected or analyzed it; panel_fixed_effects also covers pairs of twins, siblings or family members | Disagreements between v5 and the round 2 codes (see `notes_for_v6.md`) |
