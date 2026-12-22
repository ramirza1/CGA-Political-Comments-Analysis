# Political incivility and moderator removal on r/ChangeMyView

Observational analysis of the ConvoKit **Conversations Gone Awry – CMV (large)** corpus. The project asks whether moderators on r/ChangeMyView remove political incivility at a lower threshold than non-political incivility, using Rule 2 removals ("Don't be rude or hostile to other users") as the outcome.

It is the observational companion to a survey experiment (N = 254 U.S. partisans). In that experiment, political content was judged a violation far more often than non-political content at the civil and borderline civility levels, but not when content was clearly uncivil. This repo tests whether the same pattern shows up in real moderation decisions.

**Status (October 2026):** descriptive analysis of the corpus is complete (scripts 1–6). The next phase builds comment-level measures of incivility and political content, validated against human coders.

---

## Research questions

| | Question |
|---|---|
| **RQ1** | What topics are discussed on r/CMV? (Maps the topic domains that RQ3 needs.) |
| **RQ2** | What explains which comments are removed? (Factors that vary within a pair: user tenure and reputation, depth, timing, speakers, length, quoting.) |
| **RQ3** | Is political incivility removed at a lower threshold than non-political incivility? |
| **RQ4** | Is removal driven by content, thread dynamics, users or the network? |

RQ3 hypotheses:

- **H3a:** removed comments in political contexts are less uncivil (by a content-based civility measure) than removed comments elsewhere.
- **H3b (within pairs):** the incivility gap between a removed comment and its on-track partner is smaller in explicitly political contexts.
- **H3c:** the political effect is concentrated in civil and borderline comments; clearly uncivil comments are removed regardless of topic.

---

## Data

**Source:** `conversations-gone-awry-cmv-corpus-large` (ConvoKit, Cornell), the corpus used by Tran et al. (2025). It was exported to CSV in a separate extraction repo (`01_export_to_csv.py`).

| | Full corpus | Analysis sample (post ID) |
|---|---|---|
| Period | 2015–2022 | Aug 2017–Dec 2022 |
| Pairs | 9,789 | 8,150 |
| Paths | 19,578 | 16,300 |
| Comments | 116,793 | 96,203 |
| Threads | not identifiable | 6,440 |
| Identifiable users | 24,554 | 20,462 |

**How the corpus is built**

- **Paths.** Each path is a linear chain of comments, starting from a first reply to a post. Paths come in pairs from the same thread:
  - one path is **awry**: its final comment was removed under Rule 2;
  - the other is **on-track**: no comment was removed.
- **Pairing.** The pairing holds the thread (and so its topic) constant. Pairs are also roughly matched on length.
- **The removed comment** is always the final comment of an awry path, and its text is intact.
- **Thread IDs** are recovered from comment permalinks, which only carry them from August 2017. Analyses that group by thread or topic therefore use the post-ID sample. Most scripts default to it.

**Terminology:** thread, first reply, challenger, path, pair, path ending. These are defined at the top of `2_descriptives_conversations.R`. ConvoKit's "utterances" are called "comments" throughout.

---

## Pipeline

All scripts are in `scripts/`. Run them from the project folder (where `CGA_CMV_Pol_Comments.Rproj` is), in this order: in RStudio, open the project and `source("scripts/1_data_prep.R")` and so on; for Python, `python scripts/5c_topics_bertopic.py ...`. Paths inside the scripts are relative to the project folder.

| Script | What it does | Reads | Writes |
|---|---|---|---|
| `1_data_prep.R` | Loads the exported CSVs, fixes types, derives variables (post ID, depth, word counts, sample flags). | `input_data_from_python/*.csv` | `prepped_data/*.rds` |
| `1b_pseudonymize_users.R` | Replaces usernames with ranked IDs (`user_00001` = most active) in every file and in `u/name` mentions in the text. | `input_data_from_python/`, `prepped_data/` | `input_data_anonymized/`, `prepped_data_anonymized/`, private key |
| `2_descriptives_conversations.R` | Structure of threads, pairs and paths; within-pair differences; timing; participation; who writes the final comment. | `prepped_data_anonymized/` | `*/conversations/` |
| `3_descriptives_users.R` | Activity concentration, challengers, removal concentration, removal rates (users with 25+ comments), delta flair, `[deleted]` accounts. Saves the user table. | `prepped_data_anonymized/` | `*/users/`, `input_data_anonymized/user_table_postid.csv` |
| `3b_descriptives_removal_authors.R` | Opportunity-adjusted removal: the removed share of each user's path endings against the 50% expected by design. | `prepped_data_anonymized/` | `*/removal_authors/` |
| `4_descriptives_content.R` | Text cleaning (HTML entities, quoted paragraphs and their sources), length, quoting, deltas in the text. | `prepped_data_anonymized/` | `*/content/`, `prepped_data_anonymized/comments_text_clean.rds` |
| `5_topics.py` | Inductive thread topics: post-title slugs embedded (all-mpnet-base-v2), reduced with UMAP and clustered with k-means. Uses k = 15, chosen from a k = 5–30 sweep by silhouette and stability across seeds. Writes a blank coding sheet. | `input_data_anonymized/` | `prepped_data_anonymized/thread_topics.csv`, `*/topics/` |
| `5b_descriptives_topics.R` | Topic sizes, topics over time, within-pair differences by topic and political coding, and where high-removal users post. | thread topics, filled coding sheet, user table | `*/topics/` |
| `5c_topics_bertopic.py` | Topics from comment text (and, for the full archive, posts): the AI project's BERTopic-style pipeline (embeddings, UMAP, k-means k sweep scored on silhouette, coherence, diversity and stability, c-TF-IDF labels), discover-then-measure split by comment ID. `--source cga` (this corpus) or `--source cmv` (the full r/CMV archive from `reddit-data-pipeline`, 2013–2026). Writes a codebook draft for naming topics and mapping them to explicitly political / issue-based / not political. | `prepped_data_anonymized/` or `--cmv-dir` | `topic_runs/` (gitignored), `descriptive_results/topics_bertopic/` (text-free) |
| `5d_topic_stability.py` | A stronger stability check for a `5c` run: refits UMAP and k-means on fresh subsamples and compares them with the run's topics (ARI per refit; per-topic Jaccard with Hennig's bands). | `topic_runs/latest/<label>/`, the embedding cache | `descriptive_results/topics_bertopic/<label>/stability_*.csv` |
| `6_descriptives_networks.R` | Reply network (repeat encounters within and across threads), user × topic specialisation, and topic × topic links, each against a shuffled baseline. | `prepped_data_anonymized/`, thread topics | `*/networks/` |
| `7_export_tex.R` | Turns the results above into LaTeX inputs: `\newcommand` macros for every number cited in write-ups, and booktabs tables. Computes nothing new (except post-ID coverage by year). | `descriptive_results/`, `prepped_data_anonymized/conversations.rds` | `tex_outputs/` |
| `8a_export_cga_texts.py` | The comments the benchmark classifiers score, once each: every path's final comment (Test 1), opener (Test 2) and the final comment's parent (context). Text is `text_own` (quotes removed). | `prepped_data_anonymized/` | `measures/cga_texts_v0.csv` (gitignored) |
| `8b_run_benchmarks.py` | Benchmark classifiers: Political DEBATE (political content), GoEmotions, Detoxify, CoPE with the Rule 2 policy. Resumable; logs model revisions and config hashes. See `docs/measurement_and_analysis_plan.md`. | `measures/cga_texts_v0.csv`, `config/benchmarks/` | `measures/benchmarks_v1/` |
| `8c_validation_sample.py` | 200 CGA final comments to rate for incivility, blind to removal, topic and scores (removed × political, matched on length); alone, then with the parent comment. Guide: `docs/validation_cga.md`. | `prepped_data_anonymized/`, `config/topics/` | `measures/local/validation_cga_*.csv` (gitignored) |
| `8d_compare_measures.py` | Compares the hand ratings of the 200 with Detoxify and CoPE: does any measure lean on political content at the same rating? Runs only when both rating passes are complete. | `measures/local/validation_cga_*.csv`, `measures/local/validation_scores/` | `descriptive_results/validation_cga/` |
| `9a_cmv_removal_table.py` | r/CMV comments, Nov 2023–Oct 2026: removal group of each (Rule 2 notice, other removal, deleted, not removed) and whether its text is readable; monthly counts; 100 readable Rule 2 removals and their notices (no usernames) for a hand check. | `--cmv-dir` (reddit-data-pipeline) | `measures/local/` (gitignored), `descriptive_results/moderation_by_topic/5_monthly_counts.csv` |
| `9b_keyword_topics.py` | Keyword topics (`config/topics/topic_keywords_v1.csv`, from the BERTopic run) for every r/CMV comment and thread in the window and every CGA comment and thread; check files for precision and for topics missed in untagged comments. | `--cmv-dir`, `prepped_data_anonymized/` | `measures/local/` (r/CMV, gitignored), `measures/topics_keywords_cga_*_v1.csv` (IDs only) |
| `9c_moderation_by_topic.py` | Rule 2 removal rates and shares by keyword topic and category, by quarter; category overlap; CGA within-pair comparison; thread vs comment topics. | `9a`, `9b` outputs | `descriptive_results/moderation_by_topic/`, `graphical_output/moderation_by_topic/` |
| `10a_politicization_types.py` | Type of politicization of every CGA comment: partisan, elections, international, identity, policy, cultural, non-political, speech, no topic. | `9b` output, `config/topics/partisan_terms_v1.csv` | `measures/politicization_types_cga_v1.csv` (IDs only) |
| `10b_tests_cga.py` | Tests 0, 1 and 2: incivility scores, removal of final comments and derailment by type of politicization, within matched pairs. Closed until the hand ratings are done; `--shuffle` for a test run. | `10a`, `8b` outputs, `prepped_data_anonymized/` | `descriptive_results/tests_cga/` |
| `10d_figures_tables.py` | Figures and LaTeX tables for Tests 0-2, from the newest runs of `10b` and `10c`. | `10b`, `10c` outputs | `graphical_output/tests_cga_figures/`, `tex_outputs/numbers_tests.tex`, `tex_outputs/tables/tests_*.tex` |
| `10c_measurement_error.py` | How much of the gap in Tests 1 and 2 a noisy incivility measure could produce by itself: false gap, tipping point, plausible reliability. Closed until the hand ratings are done; `--check` tests the formula. See `docs/measurement_error_check.md`. | `10a`, `8b` outputs | `descriptive_results/measurement_error/` |
| `11a_study3_sample.py` | Study 3 sample from the r/CMV archive: every readable Rule 2 removal, controls from the same threads, and a baseline of not-removed comments per type. Outcome kept in a separate key file. See `docs/study3_sample.md`. | `--cmv-dir`, `9a`, `9b` outputs | `measures/local/study3_*` (gitignored), `descriptive_results/study3_sample/` |
| `12a_partisan_direction.py` | For partisan comments: which side is evaluated, how, who is criticized, and whether another user is labelled. Hand sample, LLM coding (Anthropic API) and agreement. Codebook: `docs/partisan_direction/codebook.md` (draft). | `10a` output, `prepped_data_anonymized/` | `measures/partisan_direction_v0/` (IDs and codes), `descriptive_results/partisan_direction_check/` |
| `cloud/run_cope.sh` | Runs CoPE (and optionally DEBATE) on CGA on a rented 80 GB GPU: pilot, then full. Guide: `docs/cope_gpu_run.md`. | `prepped_data_anonymized/`, `config/benchmarks/` | `measures/benchmarks_v1/cope_scores.csv` |
| `11b_tests_study3.py` | Study 3 tests: weighted logit against the baseline, conditional logit within threads, measurement-error correction, and the registered decision rule. Locked until `config/study3/registration.json` exists; `--check` (simulation) and `--shuffle` work before. | `11a`, `8b` outputs | `descriptive_results/tests_study3/` |
| `sync_overleaf.R` | Mirrors `tex_outputs/`, `graphical_output/` and `study_exhibits/` into local clones of Overleaf projects, then commits and pushes. | `tex_outputs/`, figures | Overleaf project(s) |

`*/` stands for both `descriptive_results/` (CSV tables) and `graphical_output/` (PNG figures).

**Coming back to the project?** `docs/pipeline_guide.md` says what is done, what to run next and how to read the results.

**Results folders: `latest/` and `runs/`**

From December 2026, the Python scripts `8d`, `9a`, `9c` and `10a` onwards keep every run (`scripts/results_io.py`):

- `descriptive_results/<name>/latest/` and `graphical_output/<name>/latest/`: the newest run. Read results from here.
- `.../runs/<date>_<label>/`: every run, never overwritten. `run_info.json` says which script, options and input versions made it. Add `--label` to name what changed.
- `measures/` files are versioned by name (`_v1`), not by run.

The R scripts (`1`-`7`) still write straight into their folders; git history has their older versions.

**Dependencies between scripts**

- `3b` does not depend on `3`.
- `5b` needs `3` (for the user table), `4` and `5`.
- `6` needs `5` for sections 2–3.
- `5c` needs `4` (for `--source cga`); install `requirements-topics.txt` first.
- `7` needs `1`–`6` (and the filled topic coding sheet); `sync_overleaf.R` needs `7`.
- `8a` needs `4`; `8b` needs `8a`. Install `requirements-benchmarks.txt` first; pilot `8b` with `--limit 200`.
- `5d` needs a `5c` run. `9a`, then `9b`, then `9c`; `9b` and `9c` can run on CGA alone with `--skip-cmv`. See `docs/keyword_topics_v1.md`.

**Topic coding (manual step between `5_topics.py` and `5b`)**

1. Copy `descriptive_results/topics/topic_coding_sheet_k15_BLANK.csv` to `topic_coding_sheet_k15.csv` (or `.xlsx`) in the same folder.
2. Fill in `topic_name`, `political` (Explicit / Implicit) and `political_subtype` (Actors and institutions / Identity-based / Policy issues / Moral and lifestyle).
3. The blank sheet is overwritten on every run of `5_topics.py`; your filled copy is never touched.
4. `5b` and `6` find the filled sheet automatically.

**Tables and figures.** Figures group long tails for readability, and every grouped figure has a matching `*_uncapped` or `*_detailed` table. Most file names end in `_postid` (the analysis sample) or `_full` (the full corpus).

---

## Folder structure

```
.
├── CGA_CMV_Pol_Comments.Rproj
├── README.md
├── .gitignore
├── scripts/                    # all pipeline scripts (1_data_prep.R ... 8b_run_benchmarks.py, sync_overleaf.R, tex_helpers.R)
│   └── deprecated/             # retired code kept for reference
│
├── input_data_from_python/     # LOCAL ONLY: exported CSVs with usernames, private ID key
├── prepped_data/               # LOCAL ONLY: prepped .rds with usernames
├── input_data_anonymized/      # shareable: CSVs with user IDs, user table
├── prepped_data_anonymized/    # shareable: prepped .rds with user IDs, cleaned text, thread topics
│
├── descriptive_results/        # CSV tables, one subfolder per script
│   ├── conversations/  users/  removal_authors/  content/  topics/  networks/
├── graphical_output/           # PNG figures, same subfolders
│
├── tex_outputs/                # LaTeX macros and tables for Overleaf (7_export_tex.R)
├── study_exhibits/             # schematics and tables not produced by the scripts
├── docs/                       # measurement and analysis plan; incivility codebook v0 (parked)
├── config/                     # benchmark settings (CoPE policy, DEBATE hypotheses); codebook configs
└── measures/                   # classifier inputs (gitignored), scores and CGA keyword topics (IDs only); local/ (gitignored)
```

---

## Write-ups (Overleaf)

Numbers, tables and figures in LaTeX write-ups come straight from the pipeline, so a re-run updates the document.

1. Run `7_export_tex.R`. It writes `tex_outputs/numbers_descriptives.tex` (macros such as `\nPairs`, `\pctSameLength`) and `tex_outputs/tables/*.tex`. Each macro is commented with its source CSV.
2. Run `sync_overleaf.R`. It mirrors `tex_outputs/` and the figures into each Overleaf project listed at the top of the script and pushes (Overleaf Git integration or GitHub sync). With `PUSH <- FALSE` it only copies, for a manual upload.
3. In the Overleaf document:
   - preamble: `\input{tex_outputs/numbers_descriptives}` and `\graphicspath{{figures/}}`
   - text: `\nPairs{} pairs`, `\pctSameLength\%`
   - tables: `\input{tex_outputs/tables/tab_sample_comparison}` inside a `table` float
   - figures: `\includegraphics{conversations/4c_pair_length_within_k_postid}`

Never edit `tex_outputs/` or `figures/` on Overleaf: the next sync overwrites them. New scripts (measurement, models) can `source("scripts/tex_helpers.R")` and write their own `numbers_<name>.tex` and tables the same way.

---

## Data handling

- **Pseudonymisation, not anonymisation.** Usernames are replaced with ranked IDs before any shareable file is written. Comment text, comment and conversation IDs, and permalinks still link back to Reddit, so users can still be re-identified.
- **Kept out of the repo:**
  - `input_data_from_python/`, `prepped_data/` and `PRIVATE_user_id_key.csv` (the username ↔ ID key);
  - `.env` (an optional OpenAI key for `5_topics.py`);
  - the embedding cache in `prepped_data_anonymized/topic_embeddings/`.
- **Aggregate reporting only.** Results are reported for groups. No individual user is named or singled out in any table, figure or write-up.

---

## Setup

**R** (RStudio). Packages load through `pacman::p_load()` at the top of each script:

- `tidyverse`, `lubridate`, `ggpubr`, `patchwork`, `scales`, `igraph`, `Matrix`
- `readxl`, if the coding sheet is saved as `.xlsx`

**Python** (for `5_topics.py`). Use a virtual environment:

```bash
pip install pandas numpy scikit-learn umap-learn sentence-transformers matplotlib scipy
pip install wordcloud   # optional
python scripts/5_topics.py
```

- The first run downloads the embedding model and is slow without a GPU. Later runs reuse the cached embeddings.
- Set `CONFIG["run_sweep"] = False` to skip the k sweep when comparing k values.

---

## Design notes and caveats

- **Pair design.** Both paths in a pair share a thread, so thread-level factors such as topic cannot predict which path is removed. They can only enter as interactions.
  - The corpus contains a removal in every thread by construction, so it cannot show whether political threads produce more removals.
  - It can show whether removed comments in political contexts are less uncivil: the threshold question.
- **Only final comments can be removed.** Removal rates per comment partly reflect how often a user writes a path's final comment. `3b` adjusts for this.
- **Removal rates** are only reported for users with 25+ comments. At that volume, an average user has about a 5% chance of showing double the average rate by chance.
- **Comment scores** are set aside: they were collected at different comment ages, cut short by removal, skewed and post-treatment.
- **Only sampled paths are observed.** Unsampled branches, the original post and its author are not in the data, so repeat encounters between users are lower bounds.
- **Timing of pairs.** The papers describe pairing on post, length and class balance but do not report a timing criterion. Start-time differences are therefore interpreted within pairs only.
- **`[deleted]`** covers an unknown number of accounts and is excluded from user-level analyses (described separately in `3`).

---

## References

- Zhang, J., Chang, J. P., Danescu-Niculescu-Mizil, C., Dixon, L., Hua, Y., Taraborelli, D., & Thain, N. (2018). Conversations gone awry: Detecting early signs of conversational failure. *ACL*.
- Chang, J. P., & Danescu-Niculescu-Mizil, C. (2019). Trouble on the horizon: Forecasting the derailment of online conversations as they develop. *EMNLP*.
- Altarawneh, E., Agrawal, A., Jenkin, M., & Papagelis, M. (2023). Conversation derailment forecasting with graph convolutional networks. *WOAH*.
- Hua, Y., Chernogor, N., Gu, Y., Jeong, S., Luo, M., & Danescu-Niculescu-Mizil, C. (2024). How did we get here? Summarizing conversation dynamics. *NAACL*.
- Tran, S. Q., Gangavarapu, T., Chernogor, N., Chang, J. P., & Danescu-Niculescu-Mizil, C. (2025). Conversations gone awry, but then? Evaluating conversational forecasting models.
- Tan, C., Niculae, V., Danescu-Niculescu-Mizil, C., & Lee, L. (2016). Winning arguments: Interaction dynamics and persuasion strategies in good-faith online discussions. *WWW*.
- Burnham, M., Kahn, K., Wang, R., & Peng, R. (2026). Political DEBATE: Efficient zero-shot and few-shot classifiers for political text. *Political Analysis*, 34(3).
- Gervais, B.T., Dye, C. and Chin, A. (2025) ‘Incivility or Invalidity? Evaluating Perspective API Scores as a Measure of Political Incivility’, American Politics Research, 53(3), pp. 266–274. 