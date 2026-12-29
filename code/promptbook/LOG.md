# What happened, step by step

"Agreement" is how often the model (Gemma 4 31B) gave the same answer as my hand codes at that moment.
These 10 articles are used to improve the prompt, so they do not measure the final accuracy. The 60 held-out articles will.

- [x] 1. Wrote promptbook v1 (2026-12-27)
- [x] 2. Drew the samples: 60 held-out articles (plus 90 in reserve) and 150 for improving the prompt (2026-12-27)
- [x] 3. Hand-coded the 10 pilot articles, before seeing any model answer (2026-12-27)
- [x] 4. Wrote my notes for v2, before running the model (2026-12-27)
- [x] 5. Ran v1 on the 10 pilot articles and compared it with my codes (2026-12-27)
      Agreement: all methods 4 of 10, causal claim 5 of 10, type of paper 8 of 9
- [x] 6. Wrote v2 (stricter causal rule, two new labels) and updated my codes to its new definitions (2026-12-27)
- [x] 7. Ran v2 on the same 10 articles (2026-12-27)
      Agreement: all methods 4 of 10, causal claim 9 of 10, type of paper 10 of 10
- [x] 8. Looked at each disagreement, and corrected my own codes where I had made a mistake (2026-12-27)
- [x] 9. Wrote v3 (one label for archival and content analysis, clearer rules on background quotes, simulation and t-tests) (2026-12-27)
- [x] 10. Ran v3 on the same 10 articles, as a check (2026-12-27)
      Agreement: all methods 7 of 10, causal claim 10 of 10, type of paper 10 of 10
      Some of my codes were corrected after seeing v2's answers, so this looks better than it would on new articles
- [x] 11. Round 1: ran the other 140 articles five times (three temperatures, three wordings) and chose 10 to code:
      8 where the answers disagreed the most and 2 at random (2026-12-27)
      7 of the 700 answers got stuck and were sent again
- [x] 11b. Hand-coded the 10 round 1 articles, before seeing any model answer for them (2026-12-27)
- [x] 11c. Compared v3 with my codes (2026-12-27)
      Agreement: all methods 4 of 10, causal claim 6 of 10, type of paper 7 of 10
      8 of the 10 were chosen because they are hard, so this looks worse than it would on ordinary articles
- [x] 11d. Went through the disagreements and corrected 4 of my codes where the article showed I was wrong (2026-12-27)
      Simon 2002 (no panel fixed effects), Brands 2016 (an experiment; factor analysis only checks scales),
      Watts 1999 (simulation and network analysis, not theory), Kozlowski 2019 (no network analysis)
      My first codes are in round_1_codes.csv, the corrected ones in round_1_v4_codes.csv
- [x] 11e. Wrote a draft of v4 (no causal claim, an only_theory answer, simpler rule on where a method is described) (2026-12-27)
- [x] 11f. Read, approved and froze v4 (2026-12-27)
- [x] 11g. Ran v4 on the same 10 articles, as a check (2026-12-27)
      Agreement with my corrected codes: all methods 9 of 10, type of paper 9 of 10, only theory 9 of 10
      v3 agrees with the same corrected codes on 7 of 10. v4 was written from these articles, so this is not its accuracy
      The one difference: Mauldin 2021, a literature review that the model did not see as only theory
- [x] 11h. Ran v4 on the 10 pilot articles, to check that the new rules broke nothing (2026-12-27)
      Agreement: all methods 9 of 10, type of paper 9 of 10, only theory 10 of 10
      Before the run, one of my codes was changed to follow v4: Johnson 2024, factor analysis only checks a scale
- [x] 11i. Drafted two rewordings of v4 for round 2 (2026-12-27)
- [x] 11j. Wrote and froze v5: v4 plus one sentence, so that the counts of a content analysis are not left out (2026-12-27)
- [x] 11k. Ran v4 and v5 twice each on the 20 coded articles, with the same settings (2026-12-27)
      Agreement on all methods: v4 18 and 16 of 20, v5 17 and 18 of 20
      The new sentence worked (Lei 2016, both times). Two identical runs gave different methods for 2 (v4) and 3 (v5) of the
      20 articles, so a difference of 1 or 2 articles between versions means little
- [x] 11l. Read, approved and froze the two rewordings of v5 (2026-12-27)
- [x] 12. Round 2: ran the other 130 articles five times with v5 and its rewordings, and chose 10 to code:
      8 where the answers disagreed the most and 2 at random (2026-12-27)
- [x] 12b. Hand-coded the 10 round 2 articles, before seeing any model answer for them (2026-12-27)
- [x] 12c. Compared v5 with my first codes (2026-12-27)
      Agreement: all methods 4 of 10, type of paper 8 of 10, only theory 9 of 10
      8 of the 10 were chosen because they are hard, so this looks worse than it would on ordinary articles
- [x] 12d. Went through the disagreements (2026-12-27)
      Corrected 3 of my codes: Hoffman 2018 (network analysis, no document analysis), McGuffey 2008 (also ethnography and
      document analysis), Karatasli 2017 (no regression). My first codes stay in round_2_codes.csv, the corrected ones
      are in round_2_v6_codes.csv
      The model's 3 clear mistakes appeared in only 1 or 2 of its 5 sets of answers, and the rules already cover them
- [x] 12e. Wrote a draft of v6 (two additions) (2026-12-27)
- [x] 12f. Read, approved and froze v6 (2026-12-27)
- [x] 13. Stopped after two rounds instead of three (2026-12-27): most remaining mistakes break rules that already exist,
      so more rules were unlikely to help
- [x] 14. Compared models on the 30 hand-coded articles, with v6, three runs each (2026-12-27)
      Agreement on all methods: Gemma 22, 19 and 25 of 30 (majority of the three: 22), Luna 19, 18 and 17 (majority: 18)
      The promptbook was written from Gemma's mistakes on these articles, which favors Gemma
- [x] 14b. Chose Gemma, because it matched my codes more often than Luna and its weights are public (2026-12-27)
- [x] 15. Froze the final setup, before any held-out article was coded or scored (2026-12-27)
      Promptbook v6, google/gemma-4-31b-it on Parasail (fp8), temperature 0, seed 1, medium reasoning, one run (run_1)
      The first 40 held-out articles in the random order will be coded by hand, instead of 60, because of the time it takes
      Runs 2 and 3 may be added later. If so, that is decided before scoring, and the majority of the three becomes the result
- [x] 16. Ran all 1,208 articles and merged them with the main dataset (provisional until step 18) (2026-12-27)
      Every article has a valid answer, all from the same settings. Result: data/articles_with_methods.csv
      The 40 held-out articles have no methods in it until they are coded by hand
- [x] 16b. Decided to add runs 2 and 3, before any held-out article was coded or scored (2026-12-27)
      The majority of the three runs becomes the result that is scored
- [x] 16c. Ran run 2 and run 3 on all articles, took the majority and merged again (2026-12-27)
      Outside the held-out sample, all three runs gave the same methods for 947 of 1,168 articles (81%)
      The other 221 have the flag "runs disagree" in data/articles_with_methods.csv
- [x] 16d. Removed the empty column Primary_Method from step 3b on, and rebuilt articles.csv; nothing else changed (2026-12-27)
- [x] 16e. Changed how the 40 held-out articles are used, before seeing any model answer for them (2026-12-28)
      Old plan: code them blind, then compare. New plan: check the model's codes for all 40 against the article and promptbook v6
      Why: it takes less time, many articles have more than one defensible coding, and I sometimes miss methods myself
      The cost: I see the model's codes, so I may lean toward them. This is an expert review by one person,
      not agreement with independent hand codes, and it is reported that way
      Decided in advance: an article is acceptable when no method is wrong and none is missing (borderline is allowed),
      borderline is also reported separately, and promptbook v6 does not change because of these 40 articles
- [x] 16f. Changed the plan again: code 30 held-out articles blind, and compare three models on them (2026-12-28)
      I had not opened the review sheet or seen any model answer for the held-out articles. The blank sheet was removed
      so that it isn't opened by accident (step 8k can make it again)
      The 30 are numbers 7 to 36 of the random order. Numbers 1 to 6 are left out because a test of the review sheet
      printed the model's methods for them on my computer
      Why: it gives independent agreement, and a fairer comparison of the models than the 30 development articles
      Decided in advance: promptbook v6 does not change, and Gemma (majority of its three runs) stays the source of the dataset
      whatever the result. GPT-5.6 Luna and GPT-5.6 Terra are only a comparison: v6, three runs each, majority, medium
      reasoning, seed 1 (they don't accept a temperature)
- [x] 16g. Calculated prompt stability scores (Krippendorff's alpha, after Barrie et al., arXiv:2407.02039v3), without
      new model calls (step 8m) (2026-12-28)
      Same prompt (v6, three runs, 1,168 articles): type of paper 0.93, exact set of methods 0.86, mean of the 15 methods 0.93
      Reworded prompt (v5 and its two rewordings, 130 development articles): 0.91, 0.80 and 0.89. This is v5, not v6
      With the 40 held-out articles (1,208 articles): 0.926, 0.865 and 0.935; the same methods in all three runs for 980 (81%).
      Only these overall numbers were shown and saved, so the answers for the held-out articles are still unseen
- [x] 16h. Drew the stability scores: docs/figures/prompt_stability.png and .pdf (step 8n) (2026-12-28)
- [x] 16i. Redrew the stability figure with the final prompt only and all 1,208 articles. The number of articles with each
      method is left out, so that it gives no hint about the held-out articles (2026-12-28)
      Drafted a second figure, stability by number of runs, Gemma and Luna on the 30 development articles (step 8o)
      With three runs, type of paper: Gemma 0.93, Luna 0.93; exact set of methods: Gemma 0.74, Luna 0.75
- [x] 16j. Redrew the figure by number of runs with Gemma only and all 1,208 articles, without Luna (2026-12-28)
- [x] 16k. Removed the figure by number of runs (step 8o), because three runs give only two points, and drew the coding
      process: docs/figures/coding_pipeline.tex, .pdf and .png (2026-12-28)
- [x] 17. Hand-coded articles 7 to 36 with promptbook v6, before seeing any model answer (2026-12-28)
      My first codes are in data/08_methods/held_out_30_codes.csv, saved before any comparison
      The only edit to them: article 22 has five methods and the sheet had room for four, so the fifth, typed under
      Other_Name, was moved to a new column Method_5
- [x] 17b. Froze these codes (data/08_methods/hand_codes_SHA256SUMS.txt); step 8e checks them before it runs (2026-12-28)
- [x] 18. Ran GPT-5.6 Luna and Terra three times each on the 30 articles: 180 valid answers, $2.54 (2026-12-28)
- [x] 19. Scored the three models once against my first codes (exact set of methods, majority of three runs) (2026-12-28)
      Gemma 18 of 30 (60%, 95% interval 42% to 75%), Luna 17 (57%, 39% to 73%), Terra 14 (47%, 30% to 64%)
      Type of paper: Gemma 23, Luna 21, Terra 21. Only theory: 28 each
      Same methods in all three runs: Gemma 27, Luna 22, Terra 19
- [x] 20. Blind review of the 18 articles on which the hand codes and the models are not all the same (2026-12-28)
      Frozen before counting: data/08_methods/held_out_30_review.csv (made by step 8k, counted by step 8l)
      Acceptable answers, of 30: Gemma 26 (87%, 95% interval 70% to 95%), Terra 25, Luna 24, my own first codes 23
      An answer was judged as a whole, by promptbook v6, and several could be acceptable. The other 12 articles, on which all
      four agree, were not reviewed and count as acceptable for all
      The sheet did not show whose answer was whose, but I had coded the articles the same day and may have recognized mine.
      It also did not say what the method "other" was
- [x] 20b. Second look, before seeing any count (2026-12-28). Claude (an AI, which had seen my first codes) searched the articles
      and flagged some verdicts; I changed those of 10, 12, 18, 19 and 31, in held_out_30_review_revised.csv
      Gemma 28, Luna 27, Terra 27, my first codes 21. This is the main result: I still had not been told whose answer was whose, or seen any count. The first review (20) is
      reported next to it, because an AI that was not blind prompted the changes. I chose this after seeing both counts;
      the plan before had been to use the first review as the main result
- [x] 21. Added the methods of the 40 held-out articles to data/articles_with_methods.csv (Gemma's majority, like the others) (2026-12-28)
- [x] 22. Renamed data/articles_with_methods.csv to data/articles.csv, the one final table. The table without the methods is now data/05_institutions/articles_without_methods.csv (version 1.1, 2026-12-29)
