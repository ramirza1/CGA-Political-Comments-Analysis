"""10b_tests_cga.py: Tests 0, 1 and 2 on CGA (docs/measurement_and_analysis_plan.md, section 4).

Test 0  incivility score ~ type of politicization + length                    (is a measure itself harsher on a type?)
Test 1  final comment removed ~ type + score + length, within pairs           (enforcement gap)
Test 2  opener's path derails ~ type + score + length, within pairs           (does political talk escalate?)
Types come from 10a; non-political is the reference. Each test is run against every incivility standard that has scores.

Models of Tests 1 and 2 (conditional logit within matched pairs; one row of each pair ends in a removal):
  M0   type only                                     M1x  M1 with score x type (is the gap larger at low incivility?)
  M1   + score + log words (main model)              M2   + number of speakers (Test 1 only)
  M1s  M1 with a curved score (score squared, cubed) M3   + anger, disgust, annoyance (GoEmotions; provisional)
Other versions of M1: `vs rest` (each type against all other comments, one at a time: far more pairs than against the
small non-political group, but a mixed comparison), `overt` (overtly political or not), `multi` (a comment can carry several types),
`debate` (DEBATE probabilities in place of keyword types).
Threshold shift = type coefficient / score coefficient: the extra incivility (in SD) worth the same as the type.

BLINDING. The script stops until both hand-rating passes are complete (8c, 8d). Until then use --shuffle: it swaps the
removed label at random within pairs and scrambles scores and types across comments, so the whole pipeline runs and
every true effect is zero. Shuffled output goes to a separate, gitignored folder.

Writes text-free tables to descriptive_results/tests_cga/latest/ (and runs/<id>/; see results_io.py): 0_test0.csv, 1_test1.csv, 2_test2.csv, sample_sizes.csv

Usage (from the repo root, after 10a and 8b):
  python scripts/10b_tests_cga.py --shuffle
  python scripts/10b_tests_cga.py                  # after both rating passes
Needs: pandas, numpy, pyreadr.
"""
from __future__ import annotations

import argparse
import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr

import results_io

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
REF = "nonpolitical"
TYPES = ["partisan", "elections", "international", "identity", "policy", "cultural", "speech", "no_topic"]
OVERT = {"partisan", "elections", "international"}
STANDARDS = [("detoxify", "tox_toxicity", "Detoxify toxicity"), ("detoxify", "tox_insult", "Detoxify insult"),
             ("cope", "cope_p_violation", "CoPE Rule 2")]
EMOTIONS = ["ge_anger", "ge_disgust", "ge_annoyance"]


def norm_p(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2))


def zlogit(p: pd.Series) -> pd.Series:
    """Log-odds of a probability, standardized: raw probabilities pile up near 0 and 1."""
    p = p.clip(1e-5, 1 - 1e-5)
    x = np.log(p / (1 - p))
    return (x - x.mean()) / x.std()


def clogit(D: np.ndarray):
    """Conditional logit for 1:1 pairs. D: removed minus not-removed difference of each covariate.
    Returns coefficients, covariance, log-likelihood; columns that never differ within pairs give nan."""
    keep = (np.abs(D) > 0).sum(0) > 0
    X = D[:, keep]
    b = np.zeros(X.shape[1])
    ll = -len(X) * math.log(2)
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -35, 35)))
        H = X.T @ (X * (p * (1 - p))[:, None])
        step = np.linalg.lstsq(H, X.T @ (1 - p), rcond=None)[0]
        t = 1.0
        while True:  # halve the step until the likelihood does not fall
            new = b + t * step
            ll_new = -np.logaddexp(0, -(X @ new)).sum()
            if ll_new >= ll - 1e-10 or t < 1e-6:
                break
            t /= 2
        done = np.abs(t * step).max() < 1e-9
        b, ll = new, ll_new
        if done:
            break
    p = 1 / (1 + np.exp(-np.clip(X @ b, -35, 35)))
    V = np.linalg.pinv(X.T @ (X * (p * (1 - p))[:, None]))
    B, C = np.full(D.shape[1], np.nan), np.full((D.shape[1],) * 2, np.nan)
    B[keep] = b
    C[np.ix_(keep, keep)] = V
    return B, C, float(ll)


def ols_cluster(y, X, groups):
    """OLS with standard errors clustered by pair."""
    A = np.linalg.pinv(X.T @ X)
    b = A @ X.T @ y
    s = pd.DataFrame(X * (y - X @ b)[:, None]).groupby(np.asarray(groups)).sum().to_numpy()
    g, n, k = len(s), *X.shape
    return b, A @ (s.T @ s) @ A * g / (g - 1) * (n - 1) / (n - k)


def table(names, b, V, **info) -> list[dict]:
    rows = []
    for i, nm in enumerate(names):
        se = math.sqrt(V[i, i]) if V[i, i] == V[i, i] and V[i, i] > 0 else np.nan
        rows.append({**info, "term": nm, "coef": b[i], "se": se, "ci_low": b[i] - 1.96 * se, "ci_high": b[i] + 1.96 * se,
                     "p": norm_p(b[i] / se) if se == se else np.nan})
    return rows


def add_shift(rows: list[dict], names, b, V) -> None:
    """Threshold shift b_type / b_score with a delta-method interval; blank unless the score clearly predicts removal."""
    j = names.index("score")
    for r in rows:
        if r["term"] not in TYPES + ["overt"] or r["coef"] != r["coef"]:
            continue
        i = names.index(r["term"])
        if not b[j] > 3 * math.sqrt(V[j, j]):
            continue
        q = b[i] / b[j]
        se = math.sqrt(max(V[i, i] - 2 * q * V[i, j] + q * q * V[j, j], 0)) / b[j]
        r.update(threshold_shift_sd=q, shift_low=q - 1.96 * se, shift_high=q + 1.96 * se)


def ratings_done() -> bool:
    spec = importlib.util.spec_from_file_location("cmp8d", REPO / "scripts" / "8d_compare_measures.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    local = REPO / "measures" / "local"
    try:
        for f in ("validation_cga_pass1_alone.csv", "validation_cga_pass2_with_parent.csv"):
            m.ratings(local / f)
    except SystemExit as e:
        print(f"  {e}")
        return False
    return True


def load_units(args, role: str, rng) -> tuple[pd.DataFrame, list[str]]:
    """One row per path: its final comment or its opener, with type, scores and controls."""
    pre = Path(args.prepped)
    t = pyreadr.read_r(pre / "comments_text_clean.rds")[None][["comment_id", "conversation_id", "pair_key", "thread_depth", "text_own"]]
    e = pyreadr.read_r(pre / "comments_enriched.rds")[None][["comment_id", "speaker", "has_removed_comment"]]
    d = t.merge(e, on="comment_id", validate="one_to_one")
    d["speakers"] = d.groupby("conversation_id")["speaker"].transform("nunique")
    last = d.groupby("conversation_id")["thread_depth"].transform("max")
    d = d[d["thread_depth"].eq(last if role == "final" else 0)].copy()
    d["words"] = d["text_own"].fillna("").str.split().str.len()
    d = d.drop(columns=["text_own", "speaker"])
    d["y"] = d["has_removed_comment"].astype(bool).astype(int)
    d = d.merge(pd.read_csv(args.types, dtype=str, keep_default_na=False), on="comment_id", how="left", validate="one_to_one")
    have = []
    for f in ("detoxify", "cope", "goemotions", "debate"):
        p = Path(args.scores) / f"{f}_scores.csv"
        if not p.exists():
            continue
        s = pd.read_csv(p).drop_duplicates("comment_id")
        cover = d["comment_id"].isin(s["comment_id"]).mean()
        if cover < 0.99:
            print(f"  {role}: {f} covers {cover:.0%} of comments, skipped (finish 8b with --roles {role})")
            continue
        d = d.merge(s, on="comment_id", how="left")
        have.append(f)
    if args.shuffle:
        flip = pd.Series(rng.random(d["pair_key"].nunique()) < 0.5, index=d["pair_key"].unique())
        d["y"] = np.where(d["pair_key"].map(flip), 1 - d["y"], d["y"])
        cols = [c for c in d if c.startswith(("tox_", "cope_", "ge_", "debate_"))]
        if cols:
            d[cols] = d[cols].to_numpy()[rng.permutation(len(d))]
        tc = ["type", "all_types", "names"]
        d[tc] = d[tc].to_numpy()[rng.permutation(len(d))]
    d["log_words"] = np.log1p(d["words"])
    d["log_words"] -= d["log_words"].mean()
    # complete pairs only: both comments have text, exactly one path ends in a removal
    ok = d["words"].gt(0) & d["type"].notna()
    d = d[ok].groupby("pair_key").filter(lambda g: len(g) == 2 and g["y"].sum() == 1)
    return d.sort_values(["pair_key", "y"]).reset_index(drop=True), have


def dummies(d: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({t: d["type"].eq(t).astype(float) for t in TYPES})


def pair_tests(d: pd.DataFrame, have: list[str], role: str) -> list[dict]:
    rows = []

    def fit(cols: dict, **info):
        X = pd.DataFrame(cols).astype(float)
        full = X.notna().all(axis=1).to_numpy().reshape(-1, 2).all(axis=1)
        A = X.to_numpy().reshape(len(d) // 2, 2, -1)[full]
        D = A[:, 1] - A[:, 0]  # rows are sorted by pair, then y
        b, V, ll = clogit(D)
        names = list(X.columns)
        r = table(names, b, V, **info, pairs=len(D), log_lik=round(ll, 3))
        for x, k in zip(r, (np.abs(D) > 0).sum(0)):
            x["pairs_that_differ"] = int(k)
            x["odds_ratio"] = math.exp(x["coef"]) if x["coef"] == x["coef"] else np.nan
        if "score" in names and info["model"] != "M1x":
            add_shift(r, names, b, V)
        rows.extend(r)

    ty = dict(dummies(d))
    fit(ty, standard="none", model="M0")
    for f, col, name in STANDARDS:
        if f not in have:
            continue
        s, lw = zlogit(d[col]), d["log_words"]
        base = {"score": s, "log_words": lw}
        fit({**ty, **base}, standard=name, model="M1")
        fit({**ty, **base, "score2": s**2, "score3": s**3}, standard=name, model="M1s")
        fit({**ty, **base, **{f"score x {k}": s * v for k, v in ty.items()}}, standard=name, model="M1x")
        if role == "final":
            fit({**ty, **base, "speakers": d["speakers"]}, standard=name, model="M2")
        if "goemotions" in have:
            fit({**ty, **base, **({"speakers": d["speakers"]} if role == "final" else {}),
                 **{e: zlogit(d[e]) for e in EMOTIONS}}, standard=name, model="M3")
        for k, v in ty.items():
            fit({k: v, **base}, standard=name, model="M1 vs rest")
        fit({"overt": d["type"].isin(OVERT), **base}, standard=name, model="M1 overt")
        many = {t: d["all_types"].str.split(";").map(lambda x, t=t: t in x) for t in TYPES if t != "no_topic"}
        fit({**many, "no_topic": d["type"].eq("no_topic"), **base}, standard=name, model="M1 multi")
        deb = [c for c in d if c.startswith("debate_")]
        if deb:
            fit({**{c: d[c] for c in deb}, **base}, standard=name, model="M1 debate")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"))
    ap.add_argument("--types", default=str(REPO / "measures" / "politicization_types_cga_v1.csv"))
    ap.add_argument("--scores", default=str(REPO / "measures" / "benchmarks_v1"))
    ap.add_argument("--out", help="write here instead of a dated results folder")
    ap.add_argument("--label", default="", help="short label for this run's results folder")
    ap.add_argument("--shuffle", action="store_true", help="scramble outcomes, scores and types: a test run with no results in it")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if not args.shuffle and not ratings_done():
        raise SystemExit("Hand ratings are not finished, so results stay closed. Use --shuffle to test the pipeline.")
    if not Path(args.types).exists():
        raise SystemExit("Run 10a first.")
    run = None
    if args.out or args.shuffle:
        out = Path(args.out) if args.out else REPO / "measures" / "local" / "tests_cga_shuffled"
    else:
        run = results_io.Run("tests_cga", args.label)
        out = run.tables
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    sizes, t0 = [], []
    for role, file in (("final", "1_test1.csv"), ("opener", "2_test2.csv")):
        d, have = load_units(args, role, rng)
        n = d["type"].value_counts()
        dif = dummies(d).assign(nonpolitical=d["type"].eq(REF).astype(float)).to_numpy().reshape(len(d) // 2, 2, -1)
        dif = dict(zip(TYPES + [REF], (dif[:, 0] != dif[:, 1]).sum(0)))
        sizes += [{"unit": role, "pairs": len(d) // 2, "type": t, "comments": int(n.get(t, 0)),
                   "pairs_where_only_one_has_it": int(dif[t])} for t in TYPES + [REF]]
        for f, col, name in STANDARDS:
            if f not in have:
                continue
            y = zlogit(d[col])
            X = pd.concat([pd.Series(1.0, index=d.index, name="intercept"), dummies(d), d["log_words"]], axis=1)
            k = y.notna()
            b, V = ols_cluster(y[k].to_numpy(), X[k].to_numpy(), d.loc[k, "pair_key"])
            t0 += table(list(X.columns), b, V, unit=role, standard=name, comments=int(k.sum()))
        pd.DataFrame(pair_tests(d, have, role)).round(4).to_csv(out / file, index=False)
        print(f"{role}: {len(d) // 2:,} pairs; scores: {', '.join(have) or 'none yet'}")
    pd.DataFrame(sizes).to_csv(out / "sample_sizes.csv", index=False)
    if t0:
        pd.DataFrame(t0).round(4).to_csv(out / "0_test0.csv", index=False)
    if run:
        run.finish(inputs={"types": args.types, **{f: Path(args.scores) / f"{f}_scores.csv" for f in
                           ("detoxify", "cope", "goemotions", "debate") if (Path(args.scores) / f"{f}_scores.csv").exists()}})
    else:
        print(f"{'SHUFFLED (no results in here)' if args.shuffle else 'Tables'} -> {out}")


if __name__ == "__main__":
    main()
