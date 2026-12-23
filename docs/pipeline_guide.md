# Pipeline guide: from scores to results (22 Dec 2026)

Start here when coming back to the project. It covers the Python scripts from `8` on; the README lists every script. Run everything from the repo root.

## Where things stand

| | Script | What it answers | Status, 22 Dec |
|---|---|---|---|
| 1 | `8a`, `8b` | How rude, how political, how angry is each CGA comment? | Detoxify, GoEmotions, DEBATE running on final comments; openers and CoPE to come |
| 2 | `8c` | Draws 200 comments to rate blind | Drawn; ratings to do |
| 3 | `8d` | Do the classifiers differ from the hand ratings more on political comments? | Waits for the ratings |
| 4 | `10a` | What type of politicization is each comment? | Done |
| 5 | `10b` | Tests 0, 1, 2: is there a gap? | Built; waits for the ratings |
| 6 | `10c` | Could a noisy measure explain the gap? | Built; waits for the ratings |
| 7 | `10d` | Figures and LaTeX | Built; waits for `10b` and `10c` |
| 8 | `cloud/run_cope.sh` | CoPE scores, on a rented GPU | Built; not run |
| 9 | `11a` | The Study 3 sample | Built; not run |
| 10 | `11b` | The Study 3 tests | Built and checked on simulated data; locked until Study 3 is registered |
| 11 | `12a` | Which side does a partisan comment criticize? | Draft; codebook to confirm |

## The order from here

**A. While the ratings are open** (these show no results)

```powershell
python scripts/8b_run_benchmarks.py --input measures/cga_texts_v0.csv --outdir measures/benchmarks_v1 --models detoxify goemotions debate --roles final
python scripts/8b_run_benchmarks.py --input measures/cga_texts_v0.csv --outdir measures/benchmarks_v1 --models detoxify goemotions debate --roles opener
python scripts/10c_measurement_error.py --check
```

Rate the 200 comments: pass 1, a gap of at least a day, then pass 2 (`validation_cga.md`). Until both are done, leave `measures/benchmarks_v1/` and `measures/local/validation_scores/` closed.

**B. Once both passes are done**

```powershell
python scripts/8d_compare_measures.py
python scripts/10b_tests_cga.py
python scripts/10c_measurement_error.py
python scripts/10d_figures_tables.py
```

Read them in that order. `10b` tells you if there is a gap; `10c` tells you whether to believe it.

**C. CoPE** (`cope_gpu_run.md`), then run B again. The new run is added; the old one stays in `runs/`.

**D. Partisan direction** (`partisan_direction/codebook.md`): confirm the five choices, code 150 by hand, then let the model code the rest.

**E. Study 3** (`study3_sample.md`): draw the sample, preregister (`preregistration_study3_draft.md`), then score and test.

```powershell
python scripts/11b_tests_study3.py --check
python scripts/11a_study3_sample.py --cmv-dir C:/Users/rmirza/Documents/RedditArchive/derived/changemyview
python scripts/8b_run_benchmarks.py --input measures/local/study3_texts.csv --outdir measures/benchmarks_study3 --models detoxify
python scripts/11b_tests_study3.py --shuffle
```

These four are safe before registering. After registering, fill in `config/study3/registration.json` and run `11b` without options. Do not join scores to the key by hand before that.

## How to read the main tables

- **`tests_cga/latest/1_test1.csv`:** look at `model` = M1. `odds_ratio` above 1 for a type means: more likely to be removed than a clearly non-political comment with the same score and length. `pairs_that_differ` is how many pairs the estimate rests on.
- **Is it real?** Four questions: does the interval exclude 1; does it hold for every standard; does it survive `10c` at a plausible reliability; and does it hold in the other versions of M1 (`M1s`, `M1 vs rest`, `M1 multi`, `M1 debate`)?
- **Many comparisons:** eight types, several standards and versions. One significant cell among many means little. Types and models were fixed before any result (`measurement_and_analysis_plan.md` §2 and §4); CGA is exploratory all the same.
- **No gap** is a result too, but check the interval: with the small non-political group, only fairly large gaps can be ruled out.

## Testing without seeing results

`--shuffle` on `10b`, `10c` and `10d` runs everything on scrambled data into `measures/local/`. With `10c`, scrambled scores do not predict removal, so it says that no correction is computed and `10d` leaves out figure 4. That is expected.

## Decisions only the author can make

1. The definitions of the 4-point scale (`validation_cga.md`), before pass 1.
2. The five codebook choices for partisan direction.
3. The CoPE prompt, compared by eye with the model card, before paying for the full run.
4. Whether Study 3 text may leave the laptop: IRB protocol and Reddit's terms.
5. For the preregistration: which incivility standard is primary, or whether the gap must appear against all of them.
