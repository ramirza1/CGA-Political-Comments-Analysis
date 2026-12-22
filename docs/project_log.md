# Project log

Short dated entries: what was run or decided, what it found, and where the output is. Newest first. Add an entry whenever something is run, decided or dropped, so earlier work is easy to find again.

## 22 Dec 2026

- **Hand checks of keyword topics v0** (`docs/keywords_wave_1_review.md`), on the r/CMV samples from 9a and 9b.
  - **Precision:** 71.9% over 260 tagged comments (10 per topic). This is a harsh standard: the matched topic had to be the comment's *focal* topic. Eleven topics are at 70% or below: lgbtq, islam, economy (70%); nations, policing, entertainment (60%); extremism, health (50%); climate (30%); education (20%); transport (10%). Most errors are topics invoked as a frame or mentioned in passing, which keywords cannot separate from focal ones.
  - **Recall:** of 100 random comments, 84 fit an existing topic, 14 have no issue content and 2 are "other". Possible new topics: local politics; other policy and regulation (e.g. gambling). Possible keywords: circumcision, profiling.
  - **Rule 2 notices:** of 100, 23 point to comments whose text is gone. Of the 77 that can be judged, I agree with 51 removals (66%) and disagree with 26. Civility ratings: civil 8, borderline civil 18, borderline uncivil 32, uncivil 19.
- **Decided:** Israel-Palestine becomes its own topic. Speech that relates to it counts under both topics. Extremism that relates to it counts only under Israel-Palestine, except domestic extremism (e.g. Palestine Action, January 6). Later recall checks sample only texts with no issue topic. Later notice samples leave out usernames and [removed] comments.
- **Keyword topics v1** (`docs/keyword_topics_v1.md`, `config/topics/topic_keywords_v1.csv`): 29 topics. Term fixes, insult-like terms (incel, rapist, pedophile, mentally ill, autistic) to weak, Israel-Palestine split from other conflicts, local politics and other policy and regulation added (the latter on trial), circumcision under religion and health. Tagged on CGA for the before/after counts in the doc; the r/CMV run is pending, so `descriptive_results/moderation_by_topic/` still holds v0 results.
- **Check samples in 9b, wave 2:** precision limited to 15 topics (70% or below in wave 1, or new) and coded focal / invoked / passing / wrong sense; the recall check draws only untagged comments of 20+ words. New files (`*_wave_2.csv`), so wave 1 codes are kept.
- **Notice sample in 9a, wave 2:** drawn only from removals with readable text, usernames replaced by [user], with columns for should-be-removed and the 4-point civility rating.
- **Next step agreed:** an incivility measure checked on CGA before any test. 200 comments rated blind (`8c`), then Detoxify, GoEmotions and DEBATE on the laptop, the same 200 through CoPE on Zentropi's site, and a first pass at Tests 0 and 1 with Detoxify. See the triangulation entry for how to read them. The wave 2 Rule 2 notices are on hold.
- **DEBATE hypotheses v1** (`config/benchmarks/debate_hypotheses_v1.csv`): overtly political and politicized, after the AI papers, plus international and partisan cue.
- **Plan changes:** comment length is a control from the first model; GoEmotions is provisional; the preregistration of Study 3 must disclose that removal rates by topic have been seen.
- **Noisy incivility control:** a classifier with purely random error still leaves some rudeness uncontrolled, which can look like moderator bias. Sources and an illustration: `docs/literature_notes.md`.
- **Decided: triangulation, no gold standard** (plan §3a). Hand ratings, Detoxify and CoPE each stand for a different standard of incivility; Tests 1 and 2 are run against each and all are reported. Disagreement between a classifier and the hand ratings is a difference between standards, not a classifier error to correct. The DSL correction is not the main approach, since it treats expert labels as the truth.
- **Study 1 limitation:** it did not ask how uncivil a comment is separately from whether to remove it, so none of the studies can tell *seeing* political comments as ruder from *tolerating* less rudeness in them. Report as a limitation; ask both in any future replication.
- **Second rater:** later, once as much as possible is done without one. They rate blind.
- **First real run of 8b:** Detoxify, GoEmotions and DEBATE on the 200 validation comments (laptop CPU: 3, 2 and 33 minutes). Scores stay unread until both rating passes are done; `8d_compare_measures.py` then compares them. For the full run, texts are now sorted by length and `--roles final` scores the final comments first (Test 1).
- **Measurement-error robustness check** added to the plan (§3a) before any result is seen: how large a political gap could noise alone produce, and what would it take to explain the observed one? Based on the author's worked derivation (22 Dec). A methods appendix follows once the derivations are finished.
- **Decided before any test result: type of politicization is the main predictor** (plan §2), with non-political as the reference. "Overtly political" is split into partisan, elections and institutions, and international. Partisan vs non-political, and the direction of partisan comments (anti-/pro-Democrat, anti-/pro-Republican), are for Study 3; CGA is exploratory.
- **Test scripts written before any result:** `10a` (types) and `10b` (Tests 0-2), checked against statsmodels, on planted effects and on scrambled data. Results stay closed until both rating passes are done.
- **Two limits found while testing:** only 571 CGA final comments are clearly non-political, so comparisons with them have little power; and the 200 rated comments come from different pairs, so they cannot enter the within-pair tests. A larger hand-coded sample should use whole pairs.
- **Results are now versioned** (`scripts/results_io.py`; README, "Results folders"): `latest/` holds the newest run and `runs/` every run. The keyword v0 (18 Dec) and v1 (22 Dec) results are both kept under `moderation_by_topic/runs/`; 9a's monthly counts moved to `descriptive_results/cmv_removals/`.
- **Measurement-error check built** (`10c`, `docs/measurement_error_check.md`): false gap, tipping point and plausible reliability for each standard and type. Formula checked against simulated pairs. Closed until the ratings are done.
- **Study 3 sample script built** (`11a`, `docs/study3_sample.md`): all removals, thread controls, and 4,000 not-removed comments per type as a baseline. Tested on a synthetic archive; not yet run. Scores must not be joined to its key before preregistration.
- **Partisan direction drafted** (`12a`, `docs/partisan_direction/`): codebook v0, prompt, schema and script. The codebook has five choices for the author to confirm before any coding. Tested against a stand-in for the API; no comment has been coded.
- **CoPE run prepared** (`scripts/cloud/run_cope.sh`, `docs/cope_gpu_run.md`): pilot and full run on a rented GPU, about $5-15. Prompt structure checked against the model card; wording still to compare by eye. Not run.
- **Figures and tables built** (`10d`) and a guide to the whole pipeline (`docs/pipeline_guide.md`): start there when coming back. In a planted test (partisan comments ruder but not over-removed; identity comments over-removed), the tests showed a false partisan gap that the correction shrank, and the identity gap survived.
- **For the classification stage:** consider coding topics as focal, invoked (frame or example) or mentioned in passing, with several focal topics allowed; use the submission's topic as context when a comment's own topic is unclear.
- **For the write-up:** the paper studies *perceptions* of hostility, by moderators and by human or LLM raters, not whether removals are right. Insults aimed at third parties appear to fall outside Rule 2 (to review).
- **Next:** rerun `9a`, `9b` and `9c` with v1, then the second hand check.

## 18 Dec 2026

- **First real run of 9a-9c and 5d.** r/CMV Nov 2023 to Oct 2026: 6.9M human comments, 75,704 with a Rule 2 notice (68.7% readable); 6.8M readable comments and 52,039 readable Rule 2 removals in the topic tables. Outputs: `descriptive_results/moderation_by_topic/`, `graphical_output/moderation_by_topic/`. Stability (5d): mean ARI 0.71 (k = 20) and 0.73 (k = 15); per-topic bands added to `BERTopic_review.md`.
- **Charts:** footnotes and totals on every chart; new charts for topics per text and the CGA within-pair matrix; the rate chart shows comment-level and thread-level categories side by side; No topic moved out of the share charts into their footnotes.
- **Keyword topics v0** (`docs/keyword_topics_v0.md`, `config/topics/topic_keywords_v0.csv`): 26 topics drawn from the k = 20 BERTopic run, used in place of embedding-based assignment because they are transparent and fast enough to tag every comment. Scripts `9a` (r/CMV removal table), `9b` (keyword tagging, precision and recall checks), `9c` (Rule 2 rates by topic and category) and `5d` (stability with UMAP and sample refits). Tested on CGA and a synthetic archive only; first real run pending.
- **Topic categories v1** agreed: `docs/topic_categories_v1.md`, coding in `docs/codebook_BERTopic_k20_v1_18_12_26.csv`. Master model is the full r/CMV k = 20; k = 15 is a robustness check. Categories are types of politicization, ranked as a hypothesis to validate against DEBATE scores and survey partisan gaps.
- **BERTopic, final runs** (all-mpnet-base-v2, k 15 and 20): `descriptive_results/topics_bertopic/cmv_mpnet/` (full r/CMV, 42,000 texts: 1,500 comments and 1,500 posts per year, 2013–2026) and `cga_mpnet/`. Review: `docs/BERTopic_review.md`. Full r/CMV k sweep: stability 0.93 at k = 15, 0.82 at k = 20; HDBSCAN agrees more with k = 20 (ARI 0.83 vs 0.74 on the 58% of texts it places).
- **BERTopic, MiniLM runs** (k-sweep scouting): `cga_comments/`, `cmv_submissions_comments/` and their `_quick` versions.
- **Repo:** scripts moved to `scripts/` (PR #6); k15 and k20 v0 codebooks (PR #5).
- **Decided:** one topic scheme for Studies 2 and 3 (CGA assigned to the full r/CMV model); the keyword pass comes after the topic runs, with keywords drawn from them; moderation rates by topic and category come before the hypothesis tests.
- **Next:** assign topics to CGA final comments and to r/CMV Rule 2 removals plus a sample of other comments; removal table; removal rates by topic and category; a stronger stability check for k = 20 (varying UMAP and the sample).

## 17 Dec 2026

- **Zentropi** (Samidh Chakrabarti) gave permission to use CoPE for the paper and asked to see it when done.
- **Benchmarks v0** (PR #1): `scripts/8a_export_cga_texts.py` (56,430 CGA texts to score), `scripts/8b_run_benchmarks.py` (DEBATE, GoEmotions, Detoxify, CoPE), Rule 2 policy and DEBATE hypotheses in `config/benchmarks/`. Plan: `docs/measurement_and_analysis_plan.md`.
- **Zentropi pilot sample** (PR #3): `8a --pilot 200` writes 200 final comments, half removed.

## October 2026

- **Thread topics from post titles** (`scripts/5_topics.py`, k = 15, all coded Explicit or Implicit; none non-political): `prepped_data_anonymized/thread_topics.csv`, `descriptive_results/topics/`. Within-pair differences by political coding, and where high-removal users post (`scripts/5b_descriptives_topics.R`). High-removal users were not concentrated in political threads.
