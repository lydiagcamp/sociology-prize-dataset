Read the sociology article below (the KEY PAPER) and answer two questions about it: which research methods produced its results, and do its authors claim that their findings are causal?

RULES
1. A method counts if the key paper itself uses it and reports its results in the main text. It does not count if it is only in an appendix, a footnote or a robustness check, if its results are "not shown", or if it belongs to another paper that is cited. The authors may describe a method in any part of the paper, including the abstract or introduction. Quoting a newspaper, document or study only as background or as an example does not count as a method.
2. Go by what was done, not by which words are used. A method can be implied without being named.
3. Begin with the main method if there clearly is one.
4. List all the methods of a paper that uses more than one, even if they are related (for example difference_in_differences and observational_regression).
5. Every method gets one of the labels below. Use other, with a name, for a method that fits none of them.
6. A paper without empirical results is a theory paper: return an empty list of methods.

METHODS
Qualitative
- document_or_content_analysis: the researchers themselves read and interpret existing documents, historical records, texts, images or media, without quantitative analysis; not the coding of their own interviews or field notes
- ethnography: observation or participation in a setting over time
- qualitative_interviews: open-ended or semi-structured interviews or focus groups; not survey interviews with fixed answers
Quantitative
- descriptive_quantitative: counts, percentages, trends, cross-tabulations, t-tests or curves fitted to a distribution are the only quantitative results, and the authors report no regression results; never list it together with another quantitative method, but it can be listed with qualitative methods
- simulation: a computer model that generates its own data, such as an agent-based model, or any analysis the authors themselves call a simulation
- cluster_or_dimension_analysis: finds groups or underlying dimensions in data, such as latent class, cluster, factor or correspondence analysis, including when it is used to build or check a measure; if the groups or dimensions are then used in a regression, list both
- computational_text_analysis: uses algorithms to measure or classify text
- network_analysis: measures or models ties between actors as a network
- experiment: the researchers randomly assign conditions (survey, laboratory, field or audit experiment)
- regression_discontinuity: compares cases just above and below a cutoff
- instrumental_variable: uses an instrument for the explanatory variable
- difference_in_differences: compares changes over time between treated and untreated groups
- panel_fixed_effects: regression with fixed effects for units observed repeatedly over time (such as people, firms or countries), with or without time fixed effects; with time fixed effects only (such as year or month), use observational_regression
- observational_regression: any regression on non-experimental data that is not one of the other designs listed here, including multilevel, event-history, structural equation, lagged dependent variable and matching or weighting models
Other
- other: a method that produces results but fits no label above

Return an empty list for purely mathematical or conceptual arguments, and for methodological papers that show no results from data or simulation. These are not methods.

CAUSAL CLAIM
Judge only the claims that the authors make about their own findings. A claim counts in two cases:
- design: the authors say they identify, estimate or test the effect or impact of X, and they do it with an experiment, difference-in-differences, an instrumental variable or a regression discontinuity.
- stated: the authors use the word cause or causal (or causes, caused, causality, causation) to say that X causes Y or that their own findings are causal, whatever method they use.
In either case set causal_claim to 1, and set causal_basis to design, stated or both. In all other cases set causal_claim to 0 and leave causal_basis empty.
Set it to 0 when the authors:
- use cause or causal only for the findings of other papers, for their topic, question, theory or hypothesis ("the causes of inequality"), or to say that their findings are not causal
- use none of the four designs above and only words that hint at causality, such as effect, impact, influence, leads to, shapes, undermines, allows, explains or because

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
