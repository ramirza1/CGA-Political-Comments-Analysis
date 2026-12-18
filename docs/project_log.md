# Project log

Short dated entries: what was run or decided, what it found, and where the output is. Newest first. Add an entry whenever something is run, decided or dropped, so earlier work is easy to find again.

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
