# Literature notes

What a source supports in this paper, and what it does not. Full references: `Reddit_CMV_Analysis.bib`.

## Controlling for incivility with a noisy measure

**The problem.** The tests compare removals of political and non-political comments at the same classifier score. If political comments really are ruder and the classifier is noisy, some of that rudeness is left over after the control and looks like moderator bias, even when the classifier's errors have nothing to do with politics.

**Illustration (made-up numbers).** 60 of 100 political comments and 30 of 100 non-political ones are rude; moderators remove half of the rude ones and nothing else, so the true gap at equal rudeness is zero.

| Control | Political minus non-political removal rate |
|---|---|
| None | 15 points |
| Classifier that is right 80% of the time for both groups | 10 points |
| Perfect classifier | 0 |

**Ogburn & VanderWeele (2012)**, *Epidemiology* (`ogburnNondifferentialMisclassificationBinary2012`; a correction was published in 2013, 24(2):339)
- **Cite for:** controlling for a noisily measured confounder removes only part of the confounding. They prove that when a two-category confounder is misclassified at the same rate in both groups, the adjusted estimate falls between the unadjusted and the true one.
- **Conditions:** exposure, outcome and confounder all have two categories, and the confounder's effect on the outcome runs in the same direction in both groups (here: rudeness raises removal for political and non-political comments alike).
- **Does not cover:** graded scores such as Detoxify's or CoPE's probabilities, or false-positive rates. If the classifier errs differently on political comments, the result does not apply.

**Westfall & Yarkoni (2016)**, *PLOS ONE* (`westfallStatisticallyControllingConfounding2016`)
- **Cite for:** the same problem in regression with continuous measures. An effect that survives a control can be spurious when the control is measured unreliably, and false positives get *more* likely as samples grow. That matters for Study 3.
- **Remedy they review:** structural equation models that account for the measure's reliability.

**Rister Portinari Maranca et al. (2025)**, *Sociological Methods & Research* (`risterportinarimarancaCorrectingMeasurementErrors2025`, already in the library)
- **Cite for:** a remedy. Design-based supervised learning combines classifier labels with a small set of expert annotations to correct downstream estimates.
- **Link to our design:** it needs hand-coded texts drawn with known probabilities, which `8c` records as `weight`. 200 ratings may be too few for a precise correction.
- **Why it is not our main approach:** the expert label is the reference, so any mismatch counts as the classifier's error. A rater who reads political comments as ruder would pass that lean on to the corrected estimate.

**Egami et al. (2023)**, *NeurIPS* (`egamiUsingImperfectSurrogates2023`)
- **Cite for:** the original DSL method for text labelled by language models. Set up for a yes/no outcome, with extensions to other kinds announced in the paper (section not yet read).

**Egami & Shin (2026)**, preprint (`egamiDebiasedInferenceAIGenerated2026`)
- **Cite for:** triangulation. Downstream regressions can be estimated from at least three imperfect measures, with no gold standard; human ratings can be one of them even when less accurate than the models.
- **Key assumption:** once the model's variables are taken into account, the measures' errors are unrelated. This cannot be checked directly without true labels. Error rates may differ with those variables, which would include political content.
- **Does not cover:** an error-prone control variable (our case), or several error-prone variables at once. It treats one, as the outcome or the main predictor.
- Preprint: check for a published version before citing. Read in part only.
