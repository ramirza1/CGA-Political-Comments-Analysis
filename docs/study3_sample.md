# Study 3 sample (22 Dec 2026)

Which r/CMV comments are scored and modelled in Study 3. Script: `scripts/11a_study3_sample.py`. Not yet run on the archive.

## Three parts

| Part | What | For |
|---|---|---|
| Cases | Every readable Rule 2 removal, Nov 2023 to Oct 2026 without March 2024 (about 52,000) | All tests |
| Thread controls | One not-removed comment from the same thread for each case (`--per-case`) | Within-thread tests: do types differ in removal at the same incivility? |
| Baseline controls | 4,000 not-removed comments per type (`--per-type`), spread over quarters | Partisan vs non-political, which rarely share a thread; also overall rates |

- Expect about 140,000 texts to score. All cases are kept because removals are rare (0.76%); controls are a sample, and `weight` says how many comments each baseline control stands for.
- **Weights differ by part.**
  - **Thread controls: no weights.** They are a random draw within each thread, so with thread fixed effects the sampling changes only the thread's intercept.
  - **Baseline controls: `weight` is required, also for the type coefficients.** Equal numbers were drawn per type, so an unweighted model would mistake the sampling for a difference between types. (Corrected 22 Dec: an earlier version said that weights mattered only for overall rates.)
- Types are those of `10a`, by the same rules.
- Controls are comments that were not removed. Those removed for other reasons, or deleted by their author, are left out; author deletion may hide some rude comments.

## Keeping it blind

- `study3_texts.csv` has IDs and text only. The outcome, type and controls are in `study3_key.parquet`.
- **Do not join scores to the key before Study 3 is preregistered.** Scoring the texts beforehand is fine and can be disclosed.
- The committed tables give sample sizes by type and part, never removals by type.

## Before running

- `9a` and `9b` must have been run on the archive with the current dictionary (they were, on 22 Dec).
- Reddit text stays on the laptop. Check the IRB protocol and Reddit's terms before scoring it on a rented GPU or through any outside service.
- Scoring time on the laptop, from the CGA rates: Detoxify about 9 hours. DEBATE about 4 to 5 days, so use a GPU for it.

## Known gaps

- Removed comments whose text was not archived (about a third) cannot be used. They are probably the fastest removals.
- Depth is recorded only as top-level or reply.
- "Partisan" means a side is *named*, not that one is taken (see `partisan_direction/codebook.md`).
