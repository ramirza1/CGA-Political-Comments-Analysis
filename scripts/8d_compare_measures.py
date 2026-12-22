"""8d_compare_measures.py: do hand ratings, Detoxify and CoPE differ more on political than non-political comments?

Uses the 200 blind ratings (8c) and the scores of the same comments (8b; CoPE's when available). Hand ratings are one
standard among several, not the truth (docs/measurement_and_analysis_plan.md, section 3a): a gap between a measure and the
ratings is a difference between standards.

Stops unless both rating passes are complete, so that nothing about the scores is seen while rating.

Writes text-free tables to descriptive_results/validation_cga/latest/ (and runs/<id>/; see results_io.py):
  1_ratings_by_cell.csv        ratings by pass, political content and removal
  2_measure_by_rating.csv      each measure's mean score at each rating, political and non-political
  3_political_gap.csv          each measure's political minus non-political score at the same hand rating, in standard
                               deviations, with a 95% bootstrap interval. Above 0: the measure is harsher on political
                               comments than the rater is
  4_agreement.csv              how well each measure separates uncivil from civil ratings (AUC) and orders them
                               (Spearman), for political and non-political comments
  5_pass1_vs_pass2.csv         how seeing the parent comment changes the ratings
  6_debate_by_group.csv        DEBATE scores by the keyword group that drew the comment

Usage (from the repo root):
  python scripts/8d_compare_measures.py
Needs: pandas, numpy.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
SCALE = {"civil": 1, "borderline civil": 2, "borderline uncivil": 3, "uncivil": 4}


def ratings(path: Path) -> pd.Series:
    if not path.exists():
        raise SystemExit(f"Not found: {path} (run 8c first)")
    for enc in ("utf-8-sig", "cp1252"):  # Excel may save as either
        try:
            d = pd.read_csv(path, encoding=enc, keep_default_na=False, dtype=str)
            break
        except UnicodeDecodeError:
            continue
    lab = d["civility_rating"].str.strip().str.lower().str.replace(r"[\s_-]+", " ", regex=True)
    blank, odd = int(lab.eq("").sum()), sorted(set(lab) - set(SCALE) - {""})
    if odd:
        raise SystemExit(f"{path.name}: ratings not on the scale: {odd}. Use: {', '.join(SCALE)}")
    if blank:
        raise SystemExit(f"{path.name}: {blank} of {len(d)} not rated yet. Finish both passes before comparing.")
    return pd.Series(lab.map(SCALE).to_numpy(), index=d["comment_id"])


def auc(score, pos) -> float:
    r = pd.Series(np.asarray(score)).rank().to_numpy()
    n1, n0 = int(pos.sum()), int((~pos).sum())
    return (r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan


def gap(z, rating, pol) -> float:
    """Political minus non-political mean score at the same rating (regression with one intercept per rating)."""
    y, x = np.asarray(z, float).copy(), np.asarray(pol, float).copy()
    for r in np.unique(rating):
        k = rating == r
        y[k] -= y[k].mean()
        x[k] -= x[k].mean()
    return float((x * y).sum() / (x * x).sum()) if (x * x).sum() > 0 else np.nan


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--local", default=str(REPO / "measures" / "local"))
    ap.add_argument("--scores", help="folder with 8b's scores of the 200 (default: <local>/validation_scores)")
    ap.add_argument("--out", help="write here instead of a dated results folder")
    ap.add_argument("--label", default="", help="short label for this run's results folder")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    local = Path(args.local)
    scores = Path(args.scores) if args.scores else local / "validation_scores"

    r1 = ratings(local / "validation_cga_pass1_alone.csv")
    r2 = ratings(local / "validation_cga_pass2_with_parent.csv")
    d = pd.read_csv(local / "validation_cga_key.csv", encoding="utf-8-sig").set_index("comment_id")
    d["alone"], d["with_parent"] = r1, r2
    measures = {}
    for f, col, name in [("detoxify", "tox_toxicity", "Detoxify toxicity"), ("detoxify", "tox_insult", "Detoxify insult"),
                         ("cope", "cope_p_violation", "CoPE Rule 2")]:
        p = scores / f"{f}_scores.csv"
        if not p.exists():
            print(f"  {name}: no scores yet, skipped")
            continue
        v = pd.read_csv(p).drop_duplicates("comment_id").set_index("comment_id")[col].reindex(d.index)
        if v.isna().any():
            raise SystemExit(f"{p.name}: {int(v.isna().sum())} of the 200 have no {col}")
        v = v.clip(1e-5, 1 - 1e-5)  # log-odds: raw probabilities pile up near 0 and 1
        d[name] = np.log(v / (1 - v))
        d[name] = (d[name] - d[name].mean()) / d[name].std()
        measures[name] = d[name]

    import results_io
    run = None if args.out else results_io.Run("validation_cga", args.label)
    out = Path(args.out) if args.out else run.tables
    out.mkdir(parents=True, exist_ok=True)
    back = {v: k for k, v in SCALE.items()}
    pol_lab = d["political"].map({1: "political", 0: "not political"})
    t1 = [d.assign(rating=d[p].map(back), political=pol_lab, which=p).groupby(["which", "political", "removed", "rating"])
          .size().unstack(fill_value=0).reindex(columns=list(SCALE), fill_value=0) for p in ("alone", "with_parent")]
    pd.concat(t1).reset_index().rename(columns={"which": "pass"}).to_csv(out / "1_ratings_by_cell.csv", index=False)

    rng = np.random.default_rng(args.seed)
    pol = d["political"].to_numpy().astype(bool)
    r2_, r3, r4 = [], [], []
    for name in measures:
        z = d[name].to_numpy()
        for p in ("alone", "with_parent"):
            r = d[p].to_numpy()
            for g, k in (("political", pol), ("not political", ~pol)):
                for v, lab in back.items():
                    m = k & (r == v)
                    r2_.append({"measure": name, "pass": p, "political": g, "rating": lab, "n": int(m.sum()),
                                "mean_score_sd": round(z[m].mean(), 3) if m.any() else np.nan})
                r4.append({"measure": name, "pass": p, "political": g, "n": int(k.sum()),
                           "auc_uncivil_half_vs_civil_half": round(auc(z[k], r[k] >= 3), 3),
                           "spearman": round(pd.Series(z[k]).rank().corr(pd.Series(r[k]).rank()), 3)})
            boot = []
            cells = [np.flatnonzero((d["group"] == g) & (d["removed"] == q)) for g in d["group"].unique() for q in (0, 1)]
            for _ in range(args.boot):
                i = np.concatenate([rng.choice(c, len(c)) for c in cells])
                boot.append(gap(z[i], r[i], pol[i]))
            lo, hi = np.nanpercentile(boot, [2.5, 97.5])
            r3.append({"measure": name, "pass": p, "political_gap_sd": round(gap(z, r, pol), 3),
                       "ci_low": round(lo, 3), "ci_high": round(hi, 3)})
    if measures:
        pd.DataFrame(r2_).to_csv(out / "2_measure_by_rating.csv", index=False)
        pd.DataFrame(r3).to_csv(out / "3_political_gap.csv", index=False)
        pd.DataFrame(r4).to_csv(out / "4_agreement.csv", index=False)
        print(pd.DataFrame(r3).to_string(index=False))
    ch = d["with_parent"] - d["alone"]
    pd.DataFrame([{"comments": g, "n": int(k.sum()), "same_rating_pct": round(100 * (ch[k] == 0).mean(), 1),
                   "less_civil_with_parent_pct": round(100 * (ch[k] > 0).mean(), 1),
                   "more_civil_with_parent_pct": round(100 * (ch[k] < 0).mean(), 1), "mean_change": round(ch[k].mean(), 3)}
                  for g, k in (("all", pol | ~pol), ("political", pol), ("not political", ~pol))]).to_csv(
        out / "5_pass1_vs_pass2.csv", index=False)
    p = scores / "debate_scores.csv"
    if p.exists():
        b = pd.read_csv(p).drop_duplicates("comment_id").set_index("comment_id")
        d.join(b).groupby("group")[list(b.columns)].mean().round(3).to_csv(out / "6_debate_by_group.csv")
    if run:
        run.finish(inputs={"pass1": local / "validation_cga_pass1_alone.csv", "pass2": local / "validation_cga_pass2_with_parent.csv"},
                   measures=list(measures))
    else:
        print(f"Tables -> {out}")


if __name__ == "__main__":
    main()
