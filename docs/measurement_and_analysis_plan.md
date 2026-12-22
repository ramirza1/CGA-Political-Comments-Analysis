# Incivility paper: measurement and analysis plan (v1, 18 Dec 2026)

**Core question:** Does political content lower the threshold at which r/ChangeMyView comments are removed under Rule 2 ("Don't be rude or hostile to other users"), given comparable incivility?

**Outcome throughout:** whether a comment was removed (or, in Test 2, whether a conversation derailed into a removal).

## 1. Sequence

1. **Inductive topics first.** Before any classifier defines "political", find out what r/CMV discusses.
   - This repo's `5_topics.py` already clusters CGA thread titles (embeddings → UMAP → k-means, k = 15, coded Explicit / Implicit). Extend it, or adapt BERTopic from the AI discourse project (`09_topics.py` in `reddit-ai-politicization`, discover-then-measure split), to cover comment text as well as titles, with a wider net than AI content.
   - Run it on the CGA threads (2017–2022) and on a stratified sample of the main r/CMV data across 2013–2026, since topics change over time.
   - Map each topic to overtly political, politicized, or not political (§2). That mapping defines "political" for the paper and is what the DEBATE hypotheses are refined against.
2. **Fix the benchmark settings:** DEBATE hypotheses and cut-offs, and the CoPE Rule 2 policy text. Spot-check about 100 comments by hand.
3. **Run the benchmarks on CGA-CMV (Study 2):** Tests 0–2 (§4). CGA is the exploratory test case.
4. **Build the Study 3 dataset** (r/CMV Nov 2023–Oct 2026, comment level) in this repo, from the `reddit-data-pipeline` Parquet files. Replicate Tests 0–2.
5. **Own classification work:** the incivility rubric, grounded concept by concept in prior work (parked); topic-based politicization and political-object items; a hand-coded validation set; invariance tests.
6. **Study 1 reanalysis** and preprint reframe.
7. **Preregister Study 3** (§8) once the measures are fixed, before its classifier scores are linked to removals.

**Runnable now, without a GPU:** BERTopic, GoEmotions and Detoxify on the laptop, and a DEBATE pilot. CoPE on CGA via Zentropi's hosted service (§7).

## 2. What counts as political (v1, 22 Dec)

The AI papers use two terms, defined through topics: **overtly political** discourse is about politicians, parties and elections; **politicized** discourse treats an issue as a matter of public policy or contested interests. This paper keeps both and widens them to what r/CMV discusses.

- **Overtly political:** politicians, political parties, elections. **Main predictor.** Category 1 of `topic_categories_v1.md` also holds nations and wars, which the AI papers do not count here, so DEBATE scores them separately (`international`) and they can be added or left out.
- **Politicized:** a contested public policy or social issue, whether or not political actors are named (categories 2 and 3). Broader than in the AI papers, since much of r/CMV is about identity. Secondary predictor and moderator.
- **Partisan cue:** refers to the parties or the left-right camps. The partisan lens; direction is exploratory.
- **Not political:** none of these.

Hypotheses: `config/benchmarks/debate_hypotheses_v1.csv`. "Government" was dropped from the main one: it pulls in any mention of the state.

### Main predictor: type of politicization (22 Dec, before any test result)

The question is which *type* of politicization goes with removal, not only whether a comment is political. Types, with **non-political as the reference**:

| Type | What it covers | CGA final comments (keywords, approximate) |
|---|---|---|
| Partisan | Names a party, a political camp (liberals, conservatives, left- or right-wing) or a national politician | 1,534 |
| Elections and institutions | Voting, Congress, courts, "politicians" in general, with no side named | 533 |
| International | Nations, wars, Israel-Palestine, with no side in US politics named | 734 |
| Politicized identity | Category 2 | |
| Policy | Category 3 | |
| Cultural | Category 4 | |
| Non-political | Category 5 | |

- A comment takes the first type in this order that fits, so partisan comments on immigration count as partisan. Robustness: let comments carry several types.
- Partisan and the two types below it were one category before ("overtly political"). Splitting them matters: almost half of that category's final comments (1,267 of 2,682) name no party, camp or politician.
- Speech, and comments with no topic, are kept as separate groups. "No topic" is not "non-political".
- The two-way overtly political contrast (above) is still reported.

**Partisan vs non-political** is the closest match to Study 1.
- **CGA: exploratory.** About 1,030 pairs have exactly one partisan final comment, enough to detect roughly 19% higher odds of removal against *any* other comment (80% power, before controls). Against a clearly non-political comment there are only a handful of pairs, since both come from the same thread.
- **Study 3: the real test** (§5).

**Power in CGA depends on the comparison.** Only 571 final comments are clearly non-political. With them as the reference, the partisan coefficient has a standard error of about 0.11 (simulated), so only about 36% higher odds of removal could be detected with 80% power. Each type is therefore also compared with all other comments (`M1 vs rest`), which has more power but a mixed comparison group. Report both; the first is the main one.

## 3. Measurement instruments

| Instrument | Description | Construct measured | Role and status |
|---|---|---|---|
| **Rule 2 removal** | CGA: the final comment of each derailed path, removed by moderators under Rule 2 (paired with an on-track path from the same thread). Study 3: `_meta` removal flags linked to Rule 2 notices | Enforcement of the rule. It combines user reports and moderator decisions, which cannot be separated | Outcome (DV) |
| **BERTopic** | Embedding-based topic model fitted inductively on CGA threads and a stratified r/CMV sample | What r/CMV discusses; the issue domain of each thread or comment | Defines "political" via the §2 mapping; thread-level moderator. Step 1, runnable now |
| **Political DEBATE** (Burnham et al.; ModernBERT large) | Zero-shot NLI classifier for political text: scores whether each hypothesis is true of the comment | Overtly political content; politicized content; nations and wars; partisan cue (one hypothesis each, worded to match §2) | Benchmark political-content measure, main predictor. Hypotheses v1 in `config/benchmarks/`; check on the 200 validation comments |
| **CoPE-B-A4B** (Zentropi) with our Rule 2 policy | Policy-steerable content classifier, given a policy written from r/CMV's own Rule 2 guidance. Score = probability of a violation where available | How an automated system applying the same written rule judges each comment: a rule-enforcement judgment, not a topic-neutral measure of incivility | Benchmark incivility measure. Its political coefficient = human moderators' excess over CoPE. Use permitted by Zentropi, 17 Dec 2026 |
| **GoEmotions** (SamLowe RoBERTa, trained on Reddit comments) | Multi-label classifier, 27 emotions plus neutral | Discrete emotions expressed by the writer: **anger**; **disgust, which includes contempt** (as in the AI discourse project) | Mechanism: candidate mediator. Per-label accuracy is modest on its own benchmark (anger and disgust F1 around .5), and in the AI project it agreed poorly with hand coding (kappa 0.08, macro-F1 0.15; the LLM prompt reached 0.48 on both). Treat as provisional: no mediation claims without an LLM-based or hand-checked emotion measure |
| **Valence and arousal** (to choose: PERT-EmoPair, or the LLM approach from the AI discourse project) | Continuous ratings of positive–negative feeling and of activation | Affective tone and activation | Mechanism, alongside the discrete emotions |
| **Detoxify** ('unbiased' variant, trained on Civil Comments with identity-bias mitigation) | Open toxicity classifier: toxicity, insult, threat, identity attack, obscenity | General toxicity as crowd raters judge it, the construct most prior work uses | Robustness and comparison with the literature |
| **Conversation features** | Path length, number of speakers, depth, comment length, quoting | Structure of the exchange | Controls. In CGA, path length is matched by design (64% of pairs identical), and thread-level features drop out within pairs |
| **Own rubric, Call A** (parked) | Yes/no survey of nine Rule 2 incivility items with targets, turned into four levels by fixed rules; humans and model answer the same items | Topic-neutral incivility under Rule 2: the standard to match on | Eventual primary incivility measure. Draft v0 in `docs/incivility_codebook/`; each concept needs grounding in prior work |
| **Own rubric, Call B** (parked) | Single overall civility rating by the model, in a separate call | Model-perceived incivility | Perception mechanism: does the overall rating run higher for political comments at the same Call A level? |
| **Own topic and political-object items** (planned) | LLM topic classification from the BERTopic taxonomy, plus yes/no items for politicians, parties, elections, government, ideology labels and partisan cues | Comment-level political content, low-inference | Eventual primary political measure; checks DEBATE |

**DEBATE** is checked against hand coding of political content. **Incivility measures** are compared with each other, with no single one treated as the truth (§3a).

## 3a. What the tests identify, and triangulation (22 Dec)

**Three parts to keep apart**

1. **Rudeness in the text,** which is never observed directly.
2. **Each measure's score** = rudeness + that measure's own lean on political content + noise.
3. **The moderation outcome** = rudeness + moderators' lean on political content + noise, given that the comment came to their attention (user reports).

Comparing removals at the same score, the political gap is roughly:

> moderators' lean − the measure's lean + rudeness the measure failed to capture

- If a measure scores political comments as too rude, it hides part of a moderation gap. If not rude enough, it creates one.
- Noise unrelated to politics also matters: if political comments really are ruder, some of that is left over after the control and looks like a moderation gap (`literature_notes.md`).

**No gold standard.** Human raters are not a neutral yardstick here: Study 1 finds that political alignment affects such judgements, so human perception is part of what is studied. Correcting classifiers towards one rater would build in that rater's lean. Instead, each measure stands for a different standard:

| Measure | Whose standard |
|---|---|
| Hand ratings (the author; a second rater with different politics if possible) | Individual readers |
| Detoxify | Crowd raters |
| CoPE with our Rule 2 policy | The written rule |
| Moderators | The outcome, so never used as a measure of rudeness |

**Reading the results.** Run Tests 1 and 2 against each standard separately and report all of them.
- **Hand ratings are an exception for now.** The 200 come from 200 different pairs, so no within-pair test can use them. They show whether Detoxify and CoPE differ from a human reader by political content (`8d`). When the hand-coded sample is extended, draw whole pairs, so that the tests can be run against it too.
- **Same direction against every standard:** the strongest evidence this design can give of a moderation gap. A lean shared by all measures remains possible: Detoxify learned from human ratings, and CoPE is a language model.
- **Depends on the standard:** a finding too, since what counts as uncivil then depends on who judges.
- Never choose the standard after seeing which one gives a gap.

**Formal version, to explore:** Egami & Shin (2026) estimate regressions from three or more imperfect measures without true labels. Their errors must be unrelated once the model's variables are taken into account. Open: whether it can be adapted to an error-prone *control* and to matched pairs.

**Robustness check: how much of the gap could measurement error alone produce?** (set before any result is seen)

In a simple case with a yes/no measure whose sensitivity and specificity are the same for both groups, and moderators who apply one rule to both, the false gap among comments classified as uncivil is

> (r₁ − r₀) × (PPV political − PPV non-political)

where r₁ and r₀ are the removal rates of truly uncivil and truly civil comments. So it grows with how closely removal follows incivility, and with how much incivility still differs between the groups at the same score. It is zero if both groups are equally uncivil or the measure is perfect. Two consequences for reading results: better moderators can look *more* biased, and a gap that is highly significant or present at every score level can still be an artefact.

For each standard and for Tests 1 and 2:
1. **Expected false gap.** Simulate data with no enforcement gap over a grid of measurement quality and true difference in incivility, using the same model and matched-pair design as the real test. (The formula above is for simple removal rates; half of CGA's finals are removed by design, so it cannot be applied to them directly.)
2. **Tipping point.** Report how noisy the measure, or how different the groups, would have to be for noise alone to give the observed gap. The hand ratings and the other measures say which values are plausible; none is taken as the truth.
3. **Unequal error.** Repeat with sensitivity and specificity differing by political content, in both directions, since a lean can hide a gap as well as create one.
4. **Shared cues.** Repeat with classifier errors and removals related at the same true incivility, for example if both react to swearing that is aimed at nobody. The simple formula assumes they are not, and this is its weakest assumption.

Quantities from the 200 ratings need the sampling weights wherever they depend on how common incivility is, because the sample is balanced on removal and political content by design.

**Built as `10c_measurement_error.py`** (`measurement_error_check.md`). Step 1 has an exact formula for graded scores in matched pairs, checked by simulation, so no simulation is needed on the real data. A methods appendix follows once the author's own derivations are finished.

**Incivility as a mediator.** If political topics make people ruder, incivility lies on the path from political content to removal. The political coefficient is then the *direct* effect of political content at the same incivility, not its total effect, and measurement error biases that direct effect. It also needs no unmeasured cause of both incivility and removal; matching within threads removes thread-level ones such as a heated topic, but not those that differ between comments. "Incomplete adjustment" is the neutral term.

**Limits on the claim**
- Reports and moderator decisions cannot be separated: write "enforcement gap", not "moderator bias".
- Seeing political comments as ruder and tolerating less rudeness in them look the same in removal data. Study 1 did not ask the two separately, so it cannot tell them apart either. A limitation of the paper; a replication should ask both.

## 4. Study 2: CGA-CMV tests (exploratory)

All models are conditional logits within pairs. Both paths in a pair come from the same thread, so thread-level variables drop out; this is a limitation of the dataset.

**Test 0: does CoPE itself treat political content differently?** CoPE score ~ political (DEBATE), on final comments and on all scored comments. This answers the "reproduce or mitigate" question. Without the own rubric there is no topic-neutral anchor, so a CoPE gap cannot yet be read as bias versus a real difference.

**Test 1: is a path's final comment removed?** (moderators' threshold)
- M1, base: removed ~ CoPE score × political + comment length (log words).
- M2: + path features (number of speakers; path length is matched by design).
- M3: + emotions (anger, disgust/contempt, valence, arousal). Read as **mediation**: political content → anger or contempt → perceived incivility → removal. If the political coefficient shrinks, that is the mechanism showing, not a robustness failure.
- **Length is a control in the removal models, not in the classifiers,** which score each text as it is. It is needed from M1 because it is related both to removal and to how likely a topic is to be tagged: in CGA, removed finals are longer (median 46 words vs 41), while on r/CMV many removals are short comments with no topic.
- Report the threshold shift as an incivility-equivalent: β_political / β_CoPE.
- Robustness: each incivility standard in turn, and the measurement-error check (§3a); each DEBATE hypothesis in turn.

**Test 2: does a path's first comment predict derailment?** (behaviour: political talk escalating)
- Same three steps, with the opener's CoPE score, political content and emotions.
- Control only for opener-level variables: path length and later speakers come after the opener.
- Every path starts with a different top-level comment and is at least 2 comments long. In 10% of pairs, the removed comment replies directly to the opener.

**Read together:** if political openers escalate more (Test 2), part of Test 1's gap could reflect real escalation rather than a lower threshold.

**Texts** (`8a_export_cga_texts.py`): the comments these tests need, scored once each: every path's final comment (Test 1), every path's opener (Test 2), and each final comment's parent (context, retaliation control). That is 56,430 comments across 19,578 paths. 30 are empty after quote removal.

## 5. Study 3: r/CMV Nov 2023–Oct 2026

- Comment level, no matched pairs: all readable Rule 2 removals (~50k) plus a random sample of non-removed comments, weighted back.
- **Thread fixed effects:** comments still sit within threads that differ in topic, visibility and moderator attention; comment-level political content varies within threads.
- Replicate Tests 0–2. Test 2 uses top-level comments and whether their subtree contains a Rule 2 removal.
- **Partisan vs non-political.** Sample enough non-political comments for a proper baseline (stratified, weighted back). The two rarely share a thread, so thread fixed effects cannot make this comparison: match or adjust on month, thread size and age, depth and comment length, and report it as weaker than the within-thread results.
- **Partisan direction (exploratory).** Which side a comment is about, and whether it criticizes or supports it: anti-Democrat, anti-Republican, pro-Democrat, pro-Republican, or both/unclear. Keywords and DEBATE's partisan cue show only that a side is named, so this needs its own classification, hand-checked. Expect far more criticism than support.
  - Compare removal of anti-Democrat and anti-Republican comments at the same incivility. A raw difference could come from one side's critics being ruder, or from who reports what.
  - This is not Study 1's alignment test: moderators' politics are unknown.
- Before modelling: the ~100-notice precision check of the "rule 2" match, the removal groups, and the unreadability check.

## 6. Using CoPE with care

Zentropi gave permission on 17 Dec 2026 (CoPE is an open model; they asked for the paper when done). Because a company has given its blessing:
- **Frame what is tested precisely.** The results concern *our* Rule 2 policy applied by CoPE-B-A4B in this setting, not CoPE's fairness in general. The policy text is ours and is published in full.
- **Use their own framing for Test 0.** The model card says bias evaluation is ongoing and advises monitoring classifications across groups, with human oversight; Test 0 is that kind of monitoring.
- **Calibrate before thresholding,** as the model card requires, and say whether the policy was tuned on a labelled "golden" set as Zentropi recommends.
- **Report the exact model** (checkpoint or API version, prompt template, settings).
- **Send Zentropi the first public version** before advertising it more widely.
- Never publish comment text with its scores.

## 7. Compute

- **CoPE-B-A4B:** 25.2B total parameters (about 3.8B active per token); the model card lists a single 80 GB GPU and about 52 GB of bf16 weights, with no quantized version yet. Not a laptop model.
  - **Pilot (now): Zentropi's web interface, free tier, ~200 CGA comments.** CGA is already public.
    - `8a_export_cga_texts.py --pilot 200` writes `measures/pilot_texts_200.csv`: 200 final comments, half removed, half on-track.
    - Create a labeler from the Rule 2 policy (`config/benchmarks/cope_policy_cmv_rule2_v0.md`), then upload the comments as test examples.
    - The `removed` column is for checking agreement afterwards. **Do not use it as labels for auto-optimization**: that would tune the policy towards the moderators' decisions, the outcome under study. Keep the policy as written.
    - Zentropi's FAQ says the API (`POST https://api.zentropi.ai/v1/label`) returns confidence scores, so a graded score is available. Check that the web interface or API gives it per comment. The API client is added once we have the request format from the logged-in API page.
  - **Full CGA run: a rented 80 GB GPU** (H100 or A100 80GB; on-demand rates are roughly $1.40–3 an hour on RunPod and Lambda, Dec 2026).
    - Rough estimate: about 56k prompts of ~1,000 tokens, most of it the shared policy, which vLLM caches as a prefix. That should take about an hour of GPU time, plus 20–30 minutes to download and load the 52 GB of weights. So roughly $5–15, well under $50. Time the 200-text pilot before committing.
    - Run `8b_run_benchmarks.py --models cope` (vLLM ≥ 0.20.2) on the rented machine; copy back only the score files.
  - **Later: CIND,** if it has an 80 GB GPU (email to IT drafted 18 Dec). For Study 3 (our own Reddit data), CIND or a rented GPU is preferable to a third-party API; check IRB and Reddit's terms either way.
- **Laptop (CPU or Apple GPU, `--device mps`):** DEBATE, GoEmotions, Detoxify, BERTopic. Time a 200-text pilot (`--limit 200`) first.

## 8. Preregistration (Study 3, final step before linking)

**Draft: `preregistration_study3_draft.md`** (22 Dec), with the gaps to fill after CGA marked.

- **Where:** OSF Registries, **Secondary Data Preregistration** template (designed for existing datasets), in the same OSF project as the Study 1 preprint.
- **When:** after the measures are fixed and before Study 3's classifier scores are linked to removals.
- **Disclose:** removal rates by keyword topic and category in the Study 3 data have been seen (Dec 2026), so the raw political gap is known. What has not been seen is any incivility score linked to removals. CGA results were seen first, as an exploratory test case.
- **Untouched sample:** comments from Nov 2026 onwards, if the archive keeps updating, as a confirmatory check on data nobody has looked at. About 2,100 Rule 2 notices a month.
- **In the paper:** Studies 1 and 2 are reported; Study 3 is the preregistered next step.
- **Specify:** primary measures and hypotheses (H1 threshold, H2 concentration), models, sampling ratio, exclusions (other removals, unreadable removals, 2024-03), robustness checks, and exploratory analyses (direction, emotions as mediators).

## 9. Files in this repo

- `10a_politicization_types.py`: type of politicization of every CGA comment (§2), from the keyword topics and `config/topics/partisan_terms_v1.csv`.
- `10b_tests_cga.py`: Tests 0, 1 and 2 (§4) against every standard with scores. Closed until both hand-rating passes are done; `--shuffle` runs it on scrambled data. The estimator was checked against statsmodels and on planted effects.

- `8a_export_cga_texts.py`: builds the list of CGA comments to score (§4 "Texts") from the R pipeline's prepped files. Tested on those files.
- `8b_run_benchmarks.py`: runs DEBATE, GoEmotions, Detoxify and self-hosted CoPE (vLLM); resumes where it stopped; logs model revisions and the hash of the policy or hypotheses. Detoxify, GoEmotions and DEBATE run since 22 Dec; CoPE not yet: compare the CoPE prompt with Zentropi's Colab before a self-hosted run.
- `config/benchmarks/cope_policy_cmv_rule2_v0.md`: the Rule 2 policy in Zentropi's four-part structure. To be grounded in prior work and checked against the 2017–2022 rule wording.
- `config/benchmarks/debate_hypotheses_v1.csv`: four hypotheses worded to §2 (v0 kept for reference).
- `docs/incivility_codebook/` and `config/incivility/`: the own rubric, codebook v0 (parked).
- `requirements-benchmarks.txt`: packages for 8a and 8b.
- `measures/`: `cga_texts_v0.csv` (comment text, regenerable from 8a, gitignored) and `benchmarks_v1/*_scores.csv` (comment IDs and scores only, committed like the other shareable outputs).

## 10. Open decisions

0. For the Study 3 preregistration: which incivility standard is primary, or whether the hypothesis requires the same direction against all of them (§3a).
1. ~~Exact definitions of political content~~: settled in §2 (22 Dec).
2. BERTopic sample for main r/CMV: years, size, threads or comments.
3. Valence and arousal: PERT-EmoPair or the AI-project LLM approach.
4. Whether to also run one of Zentropi's sample policies (Harassment or Toxicity) beside our Rule 2 policy, to separate the policy's wording from the model.
5. Bringing the Study 3 processing (from `reddit-data-pipeline`'s r/CMV Parquet files) into this repo, with the data folder as a setting.
