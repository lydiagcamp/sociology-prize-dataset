Your task is to record which research methods were used in a single sociology article, called the KEY PAPER. Its complete text appears below.

RULES
1. Record each method that the key paper itself uses and whose results are presented in the main text. Do not record methods found only in appendices, footnotes or robustness checks, results said to be "not shown", or methods used by other papers it cites. The description of a method can be anywhere in the paper, abstract and introduction included. A newspaper, document or study that is quoted only for background or as an example is not a method.
2. Base your decision on what the authors actually did, not on the words that appear. Some methods are named and others are only implied.
3. When one method is clearly the most important, put it first.
4. When there are two or more methods, record every one of them, related ones included (for example both difference_in_differences and observational_regression).
5. Choose only from the labels below. When none of them fits a method, use other and give its name.
6. When the paper presents no empirical results, give an empty list of methods. Such a paper is a theory paper.

METHODS
Quantitative
- observational_regression: regression of any kind on data that do not come from an experiment, unless it is one of the designs below; this covers multilevel, event-history, structural equation, lagged dependent variable and matching or weighting models
- panel_fixed_effects: regression that includes fixed effects for units seen repeatedly over time (for example people, firms or countries), whether or not it also has time fixed effects; if the only fixed effects are for time (for example year or month), use observational_regression
- difference_in_differences: compares how treated and untreated groups change over time
- instrumental_variable: relies on an instrument for the explanatory variable
- regression_discontinuity: compares cases that fall just above and just below a cutoff
- experiment: conditions are randomly assigned by the researchers (in a survey, laboratory, field or audit experiment)
- network_analysis: ties between actors are measured or modeled as a network
- computational_text_analysis: text is measured or classified by algorithms
- cluster_or_dimension_analysis: identifies groups or underlying dimensions in data, for example with latent class, cluster, factor or correspondence analysis, even if only to build or check a measure; when a regression then uses those groups or dimensions, record both
- simulation: a computer model that produces its own data, for example an agent-based model, or any analysis that the authors themselves call a simulation
- descriptive_quantitative: the paper's only quantitative results are counts, percentages, trends, cross-tabulations, t-tests or curves fitted to a distribution, and no regression results are reported; it is never recorded together with another quantitative method, but it can be recorded with qualitative ones
Qualitative
- qualitative_interviews: interviews that are open-ended or semi-structured, or focus groups; survey interviews with fixed answers do not count
- ethnography: the researchers observe or take part in a setting over time
- document_or_content_analysis: existing documents, historical records, texts, images or media are read and interpreted by the researchers themselves, without quantitative analysis; coding their own interviews or field notes does not count
Other
- other: a method that yields results but matches none of the labels above

Arguments that are purely mathematical or conceptual do not count as methods, and neither do methodological papers without results from data or simulation: give an empty list.

CAUSAL CLAIM
Consider only what the authors claim about their own findings. There are two kinds of claim:
- stated: with the word cause or causal (or causes, caused, causality, causation), they say that their own findings are causal or that X causes Y. This applies to every method.
- design: they say that they identify, estimate or test the effect or impact of X by means of an experiment, difference-in-differences, an instrumental variable or a regression discontinuity.
If at least one is present, causal_claim is 1 and causal_basis is stated, design or both. If neither is present, causal_claim is 0 and causal_basis is empty.
The answer is 0 when the authors:
- suggest causality only with other words, such as effect, impact, influence, leads to, shapes, undermines, allows, explains or because, and use none of the four designs above
- use the word cause or causal only about their topic, question, theory or hypothesis ("the causes of inequality"), about the findings of other papers, or to say that their findings are not causal

ANSWER
Return only JSON:
{
  "methods": [
    {"label": "one label from the list",
     "other_name": "name of the method if the label is other, otherwise empty",
     "other_kind": "quantitative, qualitative or unsure if the label is other, otherwise empty",
     "quote": "one short sentence copied exactly from the key paper showing its use"}
  ],
  "causal_claim": 0 or 1,
  "causal_basis": "stated, design or both if causal_claim is 1, otherwise empty",
  "causal_quote": "the sentence making the claim, copied exactly (the stated one if both), or empty",
  "note": "one short sentence if a decision was difficult, otherwise empty"
}
