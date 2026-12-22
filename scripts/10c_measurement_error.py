"""10c_measurement_error.py: how much of a political gap could measurement error alone produce?
(docs/measurement_and_analysis_plan.md, section 3a; derivation: docs/measurement_error_check.md)

For each type of politicization, incivility standard, and Test 1 / Test 2, from three observed quantities:
  gap    the type's coefficient in M1 (log odds of removal at the same score)
  slope  the score's coefficient in M1
  d      how much higher the type scores than non-political comments (score SD, within pairs, same length)
the gap that would appear with NO enforcement gap is
  false gap = slope x [ (d - lean) / k - d ],     k = reliability + shared x (1 - reliability)
  reliability  share of the score's variation, within type, that is true incivility (1 = perfect)
  lean         how much too harshly the measure scores the type (score SD; negative = too leniently)
  shared       how far moderators react to the measure's errors too, e.g. swearing aimed at nobody (0 = not at all,
               1 = as much as to true incivility)
None of the three is known, so results are shown over a grid, and as a tipping point: the reliability at which noise
alone would explain the whole gap.

Writes to descriptive_results/measurement_error/latest/ (and runs/<id>/):
  1_false_gap.csv    observed, false and corrected gap over the grid, 95% bootstrap intervals (pairs resampled)
  2_tipping_point.csv
  3_reliability.csv  what the measures' agreement with each other says about plausible reliability
Closed until both hand-rating passes are done, like 10b; --shuffle runs it on scrambled data, --check tests the formula
against simulated pairs.

Usage (from the repo root, after 10a and 8b):
  python scripts/10c_measurement_error.py --check
  python scripts/10c_measurement_error.py --shuffle
  python scripts/10c_measurement_error.py
"""
from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

import results_io

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
RELIABILITY = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
LEAN = [-0.2, -0.1, 0.0, 0.1, 0.2]
SHARED = [0.0, 0.25, 0.5]


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


T = load("tests10b", "10b_tests_cga.py")


def false_gap(slope, d, reliability, lean=0.0, shared=0.0):
    k = reliability + shared * (1 - reliability)
    return slope * ((d - lean) / k - d)


def tipping(gap, slope, d):
    """Reliability at which noise alone (no lean, nothing shared) gives the observed gap; nan if noise cannot."""
    with np.errstate(divide="ignore", invalid="ignore"):
        k = d / (d + gap / slope)
    return np.where((slope > 0) & (gap * d > 0) & (k > 0) & (k <= 1), k, np.nan)


def estimates(D: np.ndarray, n_types: int):
    """D: pair differences of [types..., score, log words]. Returns gap (per type), slope, d (per type)."""
    b, _, _ = T.clogit(D)
    X = np.delete(D, n_types, axis=1)
    d = np.linalg.lstsq(X, D[:, n_types], rcond=None)[0][:n_types]
    return b[:n_types], b[n_types], d


def differences(d: pd.DataFrame, col: str) -> np.ndarray:
    X = pd.concat([T.dummies(d), T.zlogit(d[col]).rename("score"), d["log_words"]], axis=1).to_numpy(float)
    A = X.reshape(len(d) // 2, 2, -1)
    A = A[~np.isnan(A).any(axis=(1, 2))]
    return A[:, 1] - A[:, 0]


def check() -> None:
    """Simulate pairs with no enforcement gap and compare the fitted gap with the formula."""
    rng = np.random.default_rng(1)
    n = 400_000
    print("Simulated pairs with no enforcement gap: fitted gap against the formula")
    print("reliab.  lean  shared  harsher_by   fitted  formula")
    worst = 0.0
    for rel, lean, shared, delta, b in [(0.5, 0, 0, 0.4, 1.0), (0.7, 0, 0, 0.4, 1.0), (0.9, 0, 0, 0.4, 1.0), (0.7, 0, 0, 0.0, 1.0),
                                        (0.7, 0.2, 0, 0.4, 1.0), (0.7, -0.2, 0, 0.4, 1.0), (0.7, 0, 0.5, 0.4, 1.0),
                                        (0.6, 0.1, 0.25, 0.3, 2.0)]:
        t = (rng.random((n, 2)) < 0.3).astype(float)
        true = delta * t + np.sqrt(rel) * rng.normal(size=(n, 2))
        err = np.sqrt(1 - rel) * rng.normal(size=(n, 2))
        s = true + lean * t + err
        eta = b * (true + shared * err)
        second = rng.random(n) < 1 / (1 + np.exp(eta[:, 0] - eta[:, 1]))
        sign = np.where(second, 1, -1)[:, None]
        D = np.stack([t[:, 1] - t[:, 0], s[:, 1] - s[:, 0], np.zeros(n)], axis=1) * sign
        g, slope, d = estimates(D, 1)
        f = false_gap(slope, d[0], rel, lean, shared)
        worst = max(worst, abs(f - g[0]))
        print(f"{rel:6.1f} {lean:6.1f} {shared:6.2f} {delta + lean:9.2f}   {g[0]:8.3f} {f:8.3f}")
    print(f"Largest difference: {worst:.3f}")


def reliabilities(d: pd.DataFrame, have: list[str], role: str, use_ratings: bool) -> list[dict]:
    """Agreement between measures, after type and length. If two measures' errors are unrelated, the squared correlation
    is a lower bound for the reliability of each; with three, reliability follows from the three correlations."""
    cols = {name: T.zlogit(d[c]) for f, c, name in T.STANDARDS if f in have and name != "Detoxify insult"}
    base = np.column_stack([np.ones(len(d)), T.dummies(d).to_numpy(), d["log_words"].to_numpy()])

    def resid(y, X):
        return y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
    rows = []
    names = list(cols)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ok = (cols[a].notna() & cols[b].notna()).to_numpy()
            r = np.corrcoef(resid(cols[a][ok].to_numpy(), base[ok]), resid(cols[b][ok].to_numpy(), base[ok]))[0, 1]
            rows.append({"unit": role, "measures": f"{a} and {b}", "n": int(ok.sum()), "correlation": r, "reliability_at_least": r**2})
    if use_ratings and role == "final":
        m = load("cmp8d_", "8d_compare_measures.py")
        h = m.ratings(REPO / "measures" / "local" / "validation_cga_pass1_alone.csv")
        k = d["comment_id"].isin(h.index).to_numpy()
        hr = d.loc[k, "comment_id"].map(h).to_numpy(float)
        rh = {}
        for a in names:
            y = cols[a][k].to_numpy()
            ok = ~np.isnan(y)
            rh[a] = np.corrcoef(resid(y[ok], base[k][ok]), resid(hr[ok], base[k][ok]))[0, 1]
            rows.append({"unit": role, "measures": f"{a} and hand ratings (alone)", "n": int(ok.sum()),
                         "correlation": rh[a], "reliability_at_least": rh[a] ** 2})
        if len(names) == 2:
            r12 = next(x["correlation"] for x in rows if x["measures"] == f"{names[0]} and {names[1]}")
            for a, b in (names, names[::-1]):
                rows.append({"unit": role, "measures": f"{a}, from all three", "n": int(k.sum()),
                             "reliability_if_errors_unrelated": r12 * rh[a] / rh[b]})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"))
    ap.add_argument("--types", default=str(REPO / "measures" / "politicization_types_cga_v1.csv"))
    ap.add_argument("--scores", default=str(REPO / "measures" / "benchmarks_v1"))
    ap.add_argument("--boot", type=int, default=500)
    ap.add_argument("--label", default="", help="short label for this run's results folder")
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--check", action="store_true", help="test the formula on simulated pairs, then stop")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if args.check:
        return check()
    done = T.ratings_done() if not args.shuffle else False
    if not args.shuffle and not done:
        raise SystemExit("Hand ratings are not finished, so results stay closed. Use --shuffle or --check.")
    rng = np.random.default_rng(args.seed)
    if args.shuffle:
        run, out = None, REPO / "measures" / "local" / "measurement_error_shuffled"
        out.mkdir(parents=True, exist_ok=True)
    else:
        run = results_io.Run("measurement_error", args.label)
        out = run.tables

    grid = [(r, 0.0, 0.0) for r in RELIABILITY] + [(r, m, 0.0) for r in (0.5, 0.7, 0.9) for m in LEAN if m] + \
           [(r, 0.0, s) for r in (0.5, 0.7, 0.9) for s in SHARED if s]
    fg, tp, rel = [], [], []
    for role, test in (("final", "Test 1"), ("opener", "Test 2")):
        d, have = T.load_units(args, role, rng)
        for f, col, name in T.STANDARDS:
            if f not in have:
                continue
            D = differences(d, col)
            k = len(T.TYPES)
            g, s, dd = estimates(D, k)
            B = [estimates(D[rng.integers(0, len(D), len(D))], k) for _ in range(args.boot)]
            bg, bs, bd = np.array([x[0] for x in B]), np.array([x[1] for x in B])[:, None], np.array([x[2] for x in B])
            usable = s > 0 and np.nanpercentile(bs, 2.5) > 0  # the score must predict removal, or the ratio means nothing
            for i, ty in enumerate(T.TYPES):
                if not usable:
                    continue
                for r, m, sh in grid:
                    m_i = m if ty in ("partisan", "elections", "international", "identity", "policy") else 0.0
                    f0, fb = false_gap(s, dd[i], r, m_i, sh), false_gap(bs[:, 0], bd[:, i], r, m_i, sh)
                    lo, hi = np.nanpercentile(bg[:, i] - fb, [2.5, 97.5])
                    fg.append({"test": test, "standard": name, "type": ty, "reliability": r, "lean_sd": m_i, "shared_cues": sh,
                               "observed_gap": g[i], "false_gap": f0, "corrected_gap": g[i] - f0,
                               "corrected_low": lo, "corrected_high": hi, "corrected_odds_ratio": np.exp(g[i] - f0)})
                glo, ghi = np.nanpercentile(bg[:, i], [2.5, 97.5])
                t = float(tipping(g[i], s, dd[i]))
                # reliability at which the corrected gap's interval first includes zero, searched on a fine line
                line = np.linspace(1, 0.05, 191)
                iv = np.array([np.nanpercentile(bg[:, i] - false_gap(bs[:, 0], bd[:, i], r), [2.5, 97.5]) for r in line])
                zero = (iv[:, 0] <= 0) & (iv[:, 1] >= 0)
                tp.append({"test": test, "standard": name, "type": ty, "pairs": len(D), "observed_gap": g[i], "gap_low": glo,
                           "gap_high": ghi, "score_slope": s, "type_scores_higher_by_sd": dd[i], "tipping_reliability": t,
                           "gap_no_longer_clear_at_reliability": line[zero.argmax()] if zero.any() else np.nan,
                           "reading": "noise could not produce a gap in this direction" if t != t else
                                      f"noise alone explains the gap if reliability is about {t:.2f}"})
            if not usable:
                print(f"  {test}, {name}: score does not clearly predict removal, so no correction is computed")
        rel += reliabilities(d, have, role, done)
    pd.DataFrame(fg).round(4).to_csv(out / "1_false_gap.csv", index=False)
    pd.DataFrame(tp).round(4).to_csv(out / "2_tipping_point.csv", index=False)
    pd.DataFrame(rel).round(4).to_csv(out / "3_reliability.csv", index=False)
    if run:
        run.finish(inputs={"types": args.types}, bootstrap=args.boot)
    else:
        print(f"SHUFFLED (no results in here) -> {out}")


if __name__ == "__main__":
    main()
