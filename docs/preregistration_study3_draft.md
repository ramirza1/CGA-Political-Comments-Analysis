# Study 3 preregistration: draft v0 (22 Dec 2026)

**Status: draft, not registered.** Follows the 25 questions of the secondary-data template by van den Akker et al. (doi.org/10.15626/MP.2020.2625). OSF's own "Secondary Data Preregistration" form covers the same ground but may order or word its questions differently: check when pasting.

**Gaps are marked:**
- **[AFTER CGA]**: fix once Study 2's results are in.
- **[AUTHOR]**: your decision or details.

**Do not register before every gap is closed, and do not join any score to `study3_key.parquet` before registering.**

---

## Study information

### 1. Title
Type of politicization and the enforcement of civility rules on r/ChangeMyView: a secondary data analysis (Study 3 of "Motivated Moderation") **[AUTHOR: confirm]**

### 2. Authors
**[AUTHOR: names, affiliations, ORCID iDs]**

### 3. Research questions
1. At the same measured incivility, are comments of some types of politicization more likely to be removed under Rule 2 ("Don't be rude or hostile to other users") than clearly non-political comments?
2. Is any such gap larger where incivility is low or borderline?
3. (Exploratory) Among partisan comments, does removal at the same incivility depend on which side is criticized?

### 4. Hypotheses
All tests are frequentist and two-sided. The directions below are predictions.

- **H1, partisan gap.** At the same incivility and length, partisan comments are more likely to be removed than non-political comments.
- **H2, identity gap.** At the same incivility and length, comments on politicized identity are more likely to be removed than non-political comments.
- **H3, concentration.** The gaps in H1 and H2 are larger at lower incivility: the type × incivility interaction is negative on the log-odds scale.

**Rationale.** Study 1, a survey experiment, found that political content was flagged at a lower level of incivility than non-political content. Partisan content is closest to what it tested. Identity topics are where personal stakes, and so perceived hostility, should be highest.

**[AFTER CGA]** H1 to H3 are proposals. Study 2 is exploratory and may change which types are confirmatory here. Keep the list short, say what changed and why, and move the rest to exploratory (question 25).

**Term:** we test for an *enforcement gap*. Removals combine user reports and moderators' decisions, so the data cannot show bias in moderators themselves.

## Data description

### 5. Dataset
Comments on r/ChangeMyView, November 2023 to October 2026, from the Arctic Shift archive of Reddit, processed by the author's `reddit-data-pipeline`. March 2024 is left out (gap in the archive). About 6.9 million comments by people, of which about 75,700 have a Rule 2 removal notice from moderators and about 52,000 of those have readable text.

### 6. Openness
The archive is publicly distributed by third parties, but Reddit's terms do not allow us to share comment text. We will share code, dictionaries, prompts, aggregate tables and **[AUTHOR: check terms]** comment IDs with scores.

### 7. Access
Arctic Shift (github.com/ArthurHeitmann/arctic_shift). Code: github.com/ramirza1/CGA-Political-Comments-Analysis.

### 8. Dates of access
Downloaded in November 2026 **[AUTHOR: exact dates, for each author]**.

### 9. Data collection
The archive copies public Reddit content continuously. It is a near-complete record of one forum, not a sample of Reddit users or of the public. r/ChangeMyView has unusually strict civility rules and active moderators, so results may not carry over to other communities.

### 10. Codebook
`docs/keyword_topics_v1.md` (topics), `docs/measurement_and_analysis_plan.md` §2 (types), `docs/study3_sample.md` (sample).

## Variables

### 11. Manipulated variables
None. This is observational.

### 12. Measured variables

**Outcome.** Removed under Rule 2: a moderator's reply to the comment mentions Rule 2 (yes / no).

**Predictor: type of politicization**, from keywords in the comment. Each comment takes the first that fits:

| Type | Content |
|---|---|
| Partisan | names a US party, political camp or national politician |
| Elections and institutions | elections, Congress, courts, with no side named |
| International | nations, wars, Israel-Palestine, with no side named |
| Politicized identity | immigration, gender, race, abortion, policing, guns, Islam, extremism |
| Policy | economy, climate, technology, health, drugs, transport, local politics, other regulation |
| Cultural | relationships, mental health, religion, animals |
| **Non-political (reference)** | sport, entertainment, education |
| Speech; no topic | kept as separate groups, never merged with non-political |

**Incivility, two standards, each used in its own models:**
- **Detoxify** (`unbiased`), toxicity: the crowd raters' standard.
- **CoPE-B-A4B** with our Rule 2 policy, probability of a violation: the written rule. **[AUTHOR: only if the IRB protocol and Reddit's terms allow the text to be scored off the laptop, or a university GPU is available.]**

Both enter as standardized log-odds. Model revisions and policy hash: **[AFTER CGA]**.

**Controls.** Log length; top-level comment or reply; log thread size; log thread age when posted; month. Length, thread size and age may matter non-linearly, so each also enters squared.

**Validity evidence.** Agreement with 200 blind human ratings in the CGA corpus, for political and non-political comments apart **[AFTER CGA: insert]**. We treat no measure as the truth.

### 13. Inclusion and exclusion
Included: comments by people (no bots, no moderator-distinguished comments), readable, with text left once quotes are removed. Excluded: March 2024; comments removed for other reasons; comments deleted by their author.

Sample (`scripts/11a_study3_sample.py`, seed 2311):
- **cases:** all readable Rule 2 removals, about 52,000;
- **thread controls:** one comment that was not removed, from the same thread, per case;
- **baseline controls:** 4,000 comments that were not removed per type, spread over quarters.

About 140,000 comments in all. **[Insert exact numbers once drawn; they do not reveal removals by type.]**

### 14. Missing data
- **Unreadable removals.** About 31% of Rule 2 removals have no archived text and cannot be scored. They are probably the quickest removals, and perhaps the clearest violations. We will report their share by the topic of the *thread*, which is known. If it differs by more than 5 percentage points **[AUTHOR: confirm]** between threads on elections and parties, on politicized identity and on non-political topics, we will say that the affected result may reflect which removals were archived.
- **Scores.** A comment without a score is dropped from the models that need it; we expect almost none.

### 15. Outliers
None removed. Scores are clipped at probabilities of 0.00001 and 0.99999 before taking log-odds. Very long texts are cut at each model's limit.

### 16. Sampling weights
- **Baseline models:** weights are required. Controls were drawn in equal numbers per type, so without weights the type coefficients would reflect the sampling. Cases have weight 1; each control stands for (comments in its type and quarter) / (comments drawn).
- **Thread models:** no weights. Controls are a random draw within each thread, and the thread intercept absorbs the sampling rate.

## Knowledge of the data

### 17. Previous work
Study 1 (survey experiment) is a preprint on OSF **[AUTHOR: link]**. No publication uses the present dataset. Study 2 uses a separate corpus, Conversations Gone Awry (r/ChangeMyView 2017 to 2022), which does not overlap in time.

### 18. Prior knowledge
**We have seen, in this dataset:**
- counts of comments, removals and readable removals by month;
- **raw removal rates by keyword topic and category, for comments and threads, and by quarter** (December 2026). In version 1 of the dictionary: overtly political 0.66%, politicized identity 0.68%, policy 0.43%, cultural 0.50%, non-political 0.54%, speech 1.03%, no topic 0.93%. Israel-Palestine comments 0.79%, other international conflicts 0.57%;
- the text of about 460 comments, read to check the keywords and the Rule 2 notices. The author judged 77 of the removed ones for civility;
- a topic model fitted on 42,000 posts and comments from 2013 to 2026, some of them from this period.

**So the direction of the raw gaps is known** and H1 and H2 are not blind to it. The raw rates leave incivility out.

**We have not seen:**
- any incivility score of any comment in this dataset, or its relation to removal;
- removal rates by *type* as defined in question 12 (partisan comments have not been separated);
- anything about partisan direction.

**[AUTHOR: confirm all of this is still true on the day you register, and add anything seen since.]**

**How this could bias us, and what limits it.** The hypotheses may lean towards what the raw rates suggest. The types were fixed on 22 December 2026, before any test in either dataset; the outcome sits in a file apart from the texts to be scored; and the decision rule below is strict. Months after October 2026 have not been looked at: see question 24.

## Analyses

### 19. Statistical models
Each model is run once per incivility standard. S = standardized incivility score. Code: `scripts/11b_tests_study3.py`, written and tested on simulated comments before registration.

**Model A, baseline comparison (main test of H1 and H2).** Cases and baseline controls, weighted logistic regression, standard errors clustered by thread:

> removed ~ type + S + S² + S³ + log length + (log length)² + top-level + thread size + thread age (each with its square) + month

**Model B, within threads.** Cases and thread controls, conditional logistic regression with one stratum per thread, estimated by comparing every case with every control of its thread (pairwise conditional likelihood; each pair weighted by 2 / (cases + controls in the thread)), standard errors clustered by thread:

> removed ~ type + S + S² + S³ + log length + (log length)² + top-level + log minutes since the thread began (straight term)

Model B holds the topic of the thread, its visibility and moderators' attention constant, but few threads contain both a partisan and a non-political comment. It is the second test of H2, and for H1 it is reported as supporting evidence.

**Model C, concentration (H3).** Model A plus type × S.

**Reported from each:** odds ratios with 95% intervals, and the threshold shift: how much more incivility, in SD, has the same effect as the type.

### 20. Effect size of interest
Smallest odds ratio of interest: **1.20 [AUTHOR: confirm]**. At a base rate near 0.8%, that is about 1.6 extra removals per 1,000 comments. **[AFTER CGA: compare with Study 2.]**

### 21. Power
Approximate, 80% power, two-sided 5%:

| Test | Assumption | Detectable odds ratio |
|---|---|---|
| Model A, partisan vs non-political | 4,000 partisan and 1,200 non-political cases, 4,000 controls each; standard error 25% above simple counts for controls, weights and clustering | 1.15 |
| The same, less favourable | 2,000 and 800 cases; 50% above | 1.22 |
| Model B, partisan vs non-political | 40,000 threads or pairs, with types mixed within threads as in Study 2 | 1.16 |

The number of cases per type is assumed, because looking at it would reveal the raw gap. H3 has less power than H1 and H2; a null result there will be reported as inconclusive.

### 22. Inference criteria
Two-sided, α = .05. Holm correction across H1 and H2. H3 is tested only for a type whose gap is supported.

**H1 or H2 is supported only if all three hold:**
1. the type's coefficient in Model A is above zero and significant after correction **with both standards**;
2. it stays above zero (95% interval) after the measurement-error correction at the reliability fixed below;
3. for H2 only: Model B points the same way, with an interval that excludes zero.

- **Reliability for the correction: [AFTER CGA]**, set for each standard at the *lower* end of what Study 2 finds plausible, before any Study 3 score is joined to an outcome.
- **If 1 holds but not 2:** "a gap that measurement error could explain".
- **If 1 and 2 hold but not 3 (H2):** "a gap across threads that is not confirmed within them".
- **If the standards disagree:** "a gap that depends on how incivility is measured". Not support.
- **If the interval lies wholly below 1.20 with both standards:** "no gap of a size we consider meaningful". A significant gap below 1 with both is reported as a gap in the opposite direction.
- **Anything else:** "inconclusive".
- The correction (2) uses Model A with a straight score term, which its formula assumes.

**How the rule behaves in simulation** (about 3,300 cases per run, reliability 0.6 and known; `--check`):

| True situation | Ordinary test significant | Rule says "supported" |
|---|---|---|
| Partisan and identity comments ruder, no enforcement gap | about 60 to 65% of runs | 2 of 120 |
| Identity gap of 0.40 log odds (odds ratio 1.5), identity comments also ruder | | 58 of 60 |

The first row is why the correction is part of the rule. These rates assume that the reliability we set is right; if the true value is lower, the rule is fooled more often.
- **[AUTHOR: if CoPE cannot be run on this data, rule 1 needs another second standard. Decide before registering.]**

### 23. Assumptions and problems
- **Score and removal need not be linear on the log-odds scale:** hence the squared and cubed terms.
- **Separation or failure to converge:** drop the cubed term, then merge quarters instead of months. Report it.
- **The non-political group is small and particular** (sport, entertainment, education). See the reference-group checks below.
- **Threads with no usable control** drop out of Model B; we report how many.

### 24. Sensitivity
1. **Measurement error:** false gap, corrected gap and tipping point over reliability 0.3 to 1, a lean of −0.2 to 0.2 SD, and errors shared with moderators (`docs/measurement_error_check.md`).
2. **Reference group:** cultural comments as the reference; and each type against all others.
3. **Labels:** a comment can carry several types; DEBATE probabilities in place of keywords.
4. **Comments that label another user** as partisan, left out, where these codes exist.
5. **Time:** without 2026, when activity fell; by year.
6. **Outcome:** without the few notices that mention Rule 2 for another reason **[AUTHOR: from the wave 2 notice check, if done]**.
7. **Fresh months:** if the archive goes on being updated, repeat Model A on comments from November 2026 onwards, which nobody has looked at. About 2,100 Rule 2 notices a month; a year would give about 25,000. **[AUTHOR: check that data will be available after Reddit's January 2027 API change.]**

Checks 1 to 3 are always reported beside the main result. None can turn an unsupported hypothesis into a supported one.

### 25. Exploratory
Labelled as such in the paper, without claims of confirmation:
- the other types (elections, international, policy, cultural, speech, no topic) and single topics such as Israel-Palestine;
- **partisan direction:** comments critical of Republicans against comments critical of Democrats, at the same incivility;
- whether political opening comments lead to more removals below them (Study 2's Test 2);
- anger and disgust as possible mechanisms;
- change over time.

## Statement of integrity
**[AUTHOR: read and confirm.]** The form is accurate and complete to the best of our knowledge, and no other preregistration exists for these hypotheses and data. Parts of the text and the code were drafted with an AI assistant (Claude) and checked by the author.

---

# Notes for the author (not part of the registration)

## How it works, step by step
1. Finish the CGA results and close every **[AFTER CGA]** gap.
2. Draw the sample (`11a`). You may also score it, as long as no score meets the key file.
3. On OSF, open the project that holds the Study 1 preprint, start a new registration, and choose the secondary-data template.
4. Paste the answers in and attach the code version (a GitHub release or commit) and the dictionaries.
5. Submit. It is then time-stamped and cannot be edited. You can keep it private for a period (an embargo) or make it public at once. Later changes are fine if you report them openly.
6. Only then join scores to outcomes.

## In the paper
Studies 1 and 2 are reported, Study 3 is the next step, and the link to the registration goes in the text. If Study 3 is finished in time, it becomes the paper's main test.

## Decisions, in the order they matter
1. **Which hypotheses are confirmatory** (question 4). Two or three at most.
2. **Whether both standards must agree** (question 22). Strict, and it depends on CoPE being allowed on this data.
3. **Smallest effect of interest** (question 20).
4. **The reliability value** (question 22). The choice most likely to be questioned, so write down why.

## The analysis code
`scripts/11b_tests_study3.py` runs Models A to C, the correction, the decision rule and the sensitivity checks. It stays locked until `config/study3/registration.json` exists: copy `registration_TEMPLATE.json` after registering and fill in the address, the date and the reliability values. Attach the script to the registration. If you change a decision above, change the template and the code with it.

Not in the script: checks 4 (comments that label another user), 6 (notices for another reason) and 7 (fresh months), and the exploratory analyses other than the remaining types.
