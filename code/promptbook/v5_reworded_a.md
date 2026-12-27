Your task is to record which research methods were used in a single sociology article, called the KEY PAPER. Its complete text appears below.

RULES
1. Record each method that the authors use to obtain the results of the key paper. It does not matter where the method is described: the abstract, a footnote and an appendix all count. Leave out methods that serve only as robustness checks, results said to be "not shown", and methods that belong to other papers it cites. A newspaper, document or study that is quoted only for background or as an example is not a method.
2. Base your decision on what the authors actually did, not on the words that appear. Some methods are named and others are only implied.
3. When one method is clearly the most important, put it first.
4. When there are two or more methods, record every one of them, related ones included (for example both difference_in_differences and observational_regression).
5. Choose only from the labels below. When none of them fits a method, use other and give its name.
6. When the paper has no results of its own from data or a simulation, only_theory is 1 and the list of methods is empty. Conceptual or purely mathematical arguments, literature reviews, interpretations of a theorist's writings, and methodological papers without results all belong here. In every other case only_theory is 0: a paper that contributes to theory but also presents results is not only theory.

METHODS
Quantitative
- observational_regression: regression of any kind on data that do not come from an experiment, unless it is one of the designs below; this covers multilevel, event-history, structural equation, lagged dependent variable, matching or weighting models, and decompositions that rest on a regression
- panel_fixed_effects: regression that includes fixed effects for units seen repeatedly over time (for example people, firms or countries), whether or not it also has time fixed effects; if the only fixed effects are for time (for example year or month), use observational_regression
- difference_in_differences: compares how treated and untreated groups change over time
- instrumental_variable: relies on an instrument for the explanatory variable
- regression_discontinuity: compares cases that fall just above and just below a cutoff
- experiment: conditions are randomly assigned by the researchers (in a survey, laboratory, field or audit experiment)
- network_analysis: ties between actors are measured or modeled as a network
- computational_text_analysis: text is measured or classified by algorithms
- cluster_or_dimension_analysis: identifies groups or underlying dimensions in data, for example with latent class, cluster, factor or correspondence analysis, provided that these groups or dimensions are presented as a result or serve as variables in the analysis; when a regression uses them, record both; checking only whether the items of a scale belong together does not count
- simulation: a computer model that produces its own data, for example an agent-based model, or any analysis that the authors themselves call a simulation
- descriptive_quantitative: the paper's only quantitative results are counts, percentages, trends, cross-tabulations, t-tests, decompositions of rates or percentages, or curves fitted to a distribution, and no regression results are reported; it is never recorded together with another quantitative method, but it can be recorded with qualitative ones
Qualitative
- qualitative_interviews: interviews that are open-ended or semi-structured, or focus groups; survey interviews with fixed answers do not count
- ethnography: the researchers observe or take part in a setting over time
- document_or_content_analysis: documents, historical records, texts, images, media or existing recordings are read and interpreted by the researchers themselves, whether or not they also count what they find (when counts or percentages are presented as results, record descriptive_quantitative as well, unless another quantitative method is recorded); this covers conversation analysis (except of the researchers' own interviews) and the content of open-ended written answers to a survey; coding their own interviews or field notes does not count
Other
- other: a method that yields results but matches none of the labels above; this is the label for qualitative comparative analysis (QCA), with qualitative as other_kind

ANSWER
Return only JSON:
{
  "methods": [
    {"label": "one label from the list",
     "other_name": "name of the method if the label is other, otherwise empty",
     "other_kind": "quantitative, qualitative or unsure if the label is other, otherwise empty",
     "quote": "one short sentence copied exactly from the key paper showing its use"}
  ],
  "only_theory": 0 or 1,
  "note": "one short sentence if a decision was difficult, otherwise empty"
}
