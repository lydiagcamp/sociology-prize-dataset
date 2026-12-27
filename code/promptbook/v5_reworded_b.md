Read the sociology article below (the KEY PAPER) and answer two questions about it: which research methods produced its results, and is it only theory, without results of its own?

RULES
1. A method counts if the authors use it to produce the key paper's results, in whatever part of the paper they describe it, be it the abstract, a footnote or an appendix. It does not count if it is used only for a robustness check, if its results are "not shown", or if it belongs to another paper that is cited. Quoting a newspaper, document or study only as background or as an example does not count as a method.
2. Go by what was done, not by which words are used. A method can be implied without being named.
3. Begin with the main method if there clearly is one.
4. List all the methods of a paper that uses more than one, even if they are related (for example difference_in_differences and observational_regression).
5. Every method gets one of the labels below. Use other, with a name, for a method that fits none of them.
6. A paper is only theory if it reports no results of its own from data or a simulation: set only_theory to 1 and return an empty list of methods. Examples are literature reviews, interpretations of a theorist's writings, conceptual or purely mathematical arguments, and methodological papers that show no results. A paper that reports results is not only theory, even if it also makes a theoretical contribution: set only_theory to 0.

METHODS
Qualitative
- document_or_content_analysis: the researchers themselves read and interpret documents, historical records, texts, images, media or existing recordings, even if they also count what they find (if they report counts or percentages as results, list descriptive_quantitative too, unless another quantitative method is listed); includes open-ended written survey answers analyzed for their content, and conversation analysis (unless the conversations are the researchers' own interviews); not the coding of their own interviews or field notes
- ethnography: observation or participation in a setting over time
- qualitative_interviews: open-ended or semi-structured interviews or focus groups; not survey interviews with fixed answers
Quantitative
- descriptive_quantitative: counts, percentages, trends, cross-tabulations, t-tests, decompositions of rates or percentages, or curves fitted to a distribution are the only quantitative results, and the authors report no regression results; never list it together with another quantitative method, but it can be listed with qualitative methods
- simulation: a computer model that generates its own data, such as an agent-based model, or any analysis the authors themselves call a simulation
- cluster_or_dimension_analysis: finds groups or underlying dimensions in data, such as latent class, cluster, factor or correspondence analysis, when the groups or dimensions are reported as a result or used as variables in the analysis; not when it only checks that the items of a scale belong together; if the groups or dimensions are used in a regression, list both
- computational_text_analysis: uses algorithms to measure or classify text
- network_analysis: measures or models ties between actors as a network
- experiment: the researchers randomly assign conditions (survey, laboratory, field or audit experiment)
- regression_discontinuity: compares cases just above and below a cutoff
- instrumental_variable: uses an instrument for the explanatory variable
- difference_in_differences: compares changes over time between treated and untreated groups
- panel_fixed_effects: regression with fixed effects for units observed repeatedly over time (such as people, firms or countries), with or without time fixed effects; with time fixed effects only (such as year or month), use observational_regression
- observational_regression: any regression on non-experimental data that is not one of the other designs listed here, including multilevel, event-history, structural equation, lagged dependent variable, matching or weighting models, and decompositions based on a regression
Other
- other: a method that produces results but fits no label above; qualitative comparative analysis (QCA) is other, with other_kind qualitative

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
