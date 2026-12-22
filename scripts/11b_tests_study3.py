"""11b_tests_study3.py: the Study 3 tests, as in docs/preregistration_study3_draft.md.

  Model A  cases and baseline controls: weighted logit, standard errors clustered by thread        (main test of H1, H2)
           removed ~ type + S + S^2 + S^3 + controls + month
  Model B  cases and controls from the same thread: conditional logit                             (second test of H2)
  Model C  Model A with type x S                                                                    (H3)
S is the standardized log-odds of the incivility score. Each model is run once per standard.
The measurement-error correction (10c's formula) and the decision rule are applied automatically.

LOCKED until Study 3 is registered: needs config/study3/registration.json, copied from registration_TEMPLATE.json, with the
registration's address and the values fixed in it. Before that, only these run:
  --check     simulated comments with a known answer: do the models and the correction find it?
  --shuffle   the real sample with types and scores scrambled, so that every true gap is zero (needs 11a and 8b)

Model B maximizes the pairwise conditional likelihood: every case is compared with every control of its thread, which
removes the thread's intercept as exact conditional logit does, stays fast in threads with many cases, and allows
standard errors clustered by thread.

Writes to descriptive_results/tests_study3/latest/ (and runs/<id>/), text-free:
  0_decisions.csv            each hypothesis against each part of the decision rule
  1_models.csv               every coefficient of Models A, B and C
  2_measurement_error.csv    false gap, corrected gap and tipping point over the grid
  3_sensitivity.csv          reference group, several types, DEBATE, years
  4_sample.csv               sizes by type, for cases and controls
  5_unreadable_removals.csv  share of removals without archived text, by topic of the thread

Usage (from the repo root):
  python scripts/11b_tests_study3.py --check
  python scripts/11b_tests_study3.py --shuffle
  python scripts/11b_tests_study3.py                 # after registering
Needs: pandas, numpy, pyarrow.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

import results_io

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
LOCAL = REPO / "measures" / "local"
REGISTRATION = REPO / "config" / "study3" / "registration.json"
REF = "nonpolitical"
TYPES = ["partisan", "elections", "international", "identity", "policy", "cultural", "speech", "no_topic"]
LEANS_ON = {"partisan", "elections", "international", "identity", "policy"}
STANDARDS = {"Detoxify toxicity": ("detoxify", "tox_toxicity"), "CoPE Rule 2": ("cope", "cope_p_violation")}
RELIABILITY = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]


# --------------------------------------------------------------------------- estimators
def p_two(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2)) if z == z else np.nan


def by_cluster(psi: np.ndarray, groups: np.ndarray) -> np.ndarray:
    """Covariance from influence values, summed within clusters."""
    g = pd.factorize(groups)[0]
    s = np.zeros((g.max() + 1, psi.shape[1]))
    np.add.at(s, g, psi)
    return s.T @ s * len(s) / (len(s) - 1)


def logit(y, X, w):
    """Weighted logit by Newton's method. Returns coefficients and each row's influence on them."""
    b = np.zeros(X.shape[1])
    ybar = np.average(y, weights=w)
    b[0] = math.log(ybar / (1 - ybar))  # column 0 is the intercept

    def ll(v):
        e = X @ v
        return float((w * (y * e - np.logaddexp(0, e))).sum())
    cur = ll(b)
    for it in range(60):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -35, 35)))
        H = X.T @ (X * (w * p * (1 - p))[:, None])
        step = np.linalg.solve(H, X.T @ (w * (y - p)))
        t, new = 1.0, ll(b + step)
        while new < cur - 1e-9 * abs(cur) and t > 1e-6:
            t /= 2
            new = ll(b + t * step)
        b, cur = b + t * step, new
        if np.abs(t * step).max() < 1e-8:
            break
    else:
        raise RuntimeError("The logit did not converge.")
    p = 1 / (1 + np.exp(-np.clip(X @ b, -35, 35)))
    H = X.T @ (X * (w * p * (1 - p))[:, None])
    return b, (X * (w * (y - p))[:, None]) @ np.linalg.inv(H)


def wls(y, X, w):
    A = np.linalg.inv(X.T @ (X * w[:, None]))
    b = A @ (X.T @ (w * y))
    return b, (X * (w * (y - X @ b))[:, None]) @ A


def thread_pairs(threads: np.ndarray, case: np.ndarray):
    """Every case x control pair within a thread. Pairs are weighted so that large threads do not dominate."""
    o = np.lexsort((~case, threads))
    t, c = threads[o], case[o]
    start = np.flatnonzero(np.r_[True, t[1:] != t[:-1]])
    end = np.r_[start[1:], len(t)]
    I, J, W, G = [], [], [], []
    for k, (a, z) in enumerate(zip(start, end)):
        n1 = int(c[a:z].sum())
        n0 = z - a - n1
        if n1 and n0:
            I.append(np.repeat(o[a:a + n1], n0))
            J.append(np.tile(o[a + n1:z], n1))
            W.append(np.full(n1 * n0, 2.0 / (n1 + n0)))
            G.append(np.full(n1 * n0, k))
    if not I:
        raise SystemExit("No thread has both a case and a control.")
    return np.concatenate(I), np.concatenate(J), np.concatenate(W), np.concatenate(G)


def cond_logit(X, threads, case):
    I, J, w, g = thread_pairs(threads, case)
    D = X[I] - X[J]
    b = np.zeros(X.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-np.clip(D @ b, -35, 35)))
        H = D.T @ (D * (w * p * (1 - p))[:, None])
        step = np.linalg.solve(H, D.T @ (w * (1 - p)))
        step *= min(1.0, 2.0 / max(np.abs(step).max(), 1e-12))
        b += step
        if np.abs(step).max() < 1e-8:
            break
    else:
        raise RuntimeError("The conditional logit did not converge.")
    p = 1 / (1 + np.exp(-np.clip(D @ b, -35, 35)))
    H = D.T @ (D * (w * p * (1 - p))[:, None])
    return b, by_cluster((D * (w * (1 - p))[:, None]) @ np.linalg.inv(H), g), len(np.unique(g))


# --------------------------------------------------------------------------- design
def std(x: pd.Series) -> pd.Series:
    s = x.std()
    return (x - x.mean()) / s if s > 0 else x * 0.0


def score(p: pd.Series, w: pd.Series) -> pd.Series:
    """Log-odds, standardized in the population (weighted), so that one unit means the same in every model."""
    p = p.clip(1e-5, 1 - 1e-5)
    x = np.log(p / (1 - p))
    k = w.notna() & x.notna()
    m = np.average(x[k], weights=w[k])
    return (x - m) / math.sqrt(np.average((x[k] - m) ** 2, weights=w[k]))


def controls(d: pd.DataFrame, within: bool) -> pd.DataFrame:
    lw, age = std(np.log1p(d["words"])), std(np.log(d["thread_age_hours"].clip(lower=0) * 60 + 1))
    c = {"log_words": lw, "log_words_sq": lw**2, "top_level": d["top_level"].astype(float), "log_thread_age": age}
    if not within:
        size = std(np.log(d["thread_size"]))
        c |= {"log_thread_age_sq": age**2, "log_thread_size": size, "log_thread_size_sq": size**2}
    return pd.DataFrame(c)


def type_columns(d: pd.DataFrame, ref: str = REF) -> pd.DataFrame:
    return pd.DataFrame({t: d["type"].eq(t).astype(float) for t in [*TYPES, REF] if t != ref})


def fit_a(d, S, types, curved=True, extra=None, month="month"):
    """Model A (or C, with extra). Returns names, coefficients, influence values, design."""
    parts = [pd.Series(1.0, index=d.index, name="intercept"), types]
    s = {"score": S}
    if curved:
        s |= {"score_sq": S**2, "score_cu": S**3}
    parts += [pd.DataFrame(s), controls(d, within=False)]
    if extra is not None:
        parts.append(extra)
    parts.append(pd.get_dummies(d[month], prefix="t", drop_first=True, dtype=float))
    X = pd.concat(parts, axis=1)
    X = X.loc[:, (X.abs().sum() > 0)]
    try:
        b, psi = logit(d["case"].to_numpy(float), X.to_numpy(float), d["weight"].to_numpy(float))
    except (np.linalg.LinAlgError, RuntimeError):
        if month == "month":  # registered fallback: quarters in place of months
            print("  Model A: months merged into quarters to fit")
            return fit_a(d, S, types, curved, extra, "quarter")
        raise
    return list(X.columns), b, psi, X


def rows_of(names, b, V, **info) -> list[dict]:
    out = []
    for i, n in enumerate(names):
        if n == "intercept" or n.startswith("t_"):
            continue
        se = math.sqrt(V[i, i])
        out.append({**info, "term": n, "coef": b[i], "se": se, "ci_low": b[i] - 1.96 * se, "ci_high": b[i] + 1.96 * se, "p": p_two(b[i] / se)})
    return out


# --------------------------------------------------------------------------- measurement error
def corrected(d, S, types, grid) -> list[dict]:
    """Gap left after removing what noise in S would produce (10c's formula), with intervals clustered by thread.
    Uses Model A with a straight score term, which the formula assumes."""
    names, b, psi, X = fit_a(d, S, types, curved=False)
    j = names.index("score")
    Xd = X.drop(columns="score")
    bd, psid = wls(S.to_numpy(float), Xd.to_numpy(float), d["weight"].to_numpy(float))
    out = []
    for t in types.columns:
        i, k = names.index(t), list(Xd.columns).index(t)
        g, s, q = b[i], b[j], bd[k]
        V = by_cluster(np.column_stack([psi[:, i], psi[:, j], psid[:, k]]), d["thread_id"].to_numpy())
        tip = q / (q + g / s) if s > 0 and g * q > 0 else np.nan
        for rel, lean, shared in grid:
            m = lean if t in LEANS_ON else 0.0
            f = rel + shared * (1 - rel)
            a = (q - m) / f - q
            grad = np.array([1.0, -a, -s * (1 / f - 1)])
            c, se = g - s * a, math.sqrt(grad @ V @ grad)
            out.append({"type": t, "reliability": rel, "lean_sd": m, "shared_cues": shared, "gap_linear_model": g, "score_slope": s,
                        "type_scores_higher_by_sd": q, "false_gap": s * a, "corrected_gap": c, "corrected_low": c - 1.96 * se,
                        "corrected_high": c + 1.96 * se, "tipping_reliability": tip})
    return out


# --------------------------------------------------------------------------- one standard
def holm(p: dict) -> dict:
    out, prev = {}, 0.0
    for k, (t, v) in enumerate(sorted(p.items(), key=lambda x: x[1])):
        prev = max(prev, min(1.0, v * (len(p) - k)))
        out[t] = prev
    return out


def analyse(d: pd.DataFrame, name: str, col: str, reg: dict) -> dict:
    d = d[d[col].notna()].reset_index(drop=True)
    S = score(d[col], d["weight"])
    ia, ib = d["case"] | d["in_baseline"], d["case"] | d["in_thread"]
    A, SA = d[ia].reset_index(drop=True), S[ia].reset_index(drop=True)
    ty = type_columns(A)
    cl = A["thread_id"].to_numpy()
    models, sens = [], []

    na, ba, pa, _ = fit_a(A, SA, ty)
    Va = by_cluster(pa, cl)
    models += rows_of(na, ba, Va, standard=name, model="A", comments=len(A), threads=A["thread_id"].nunique())
    # threshold shift: extra incivility (SD) worth the same as the type, from the straight-score model
    nl, bl, pl, _ = fit_a(A, SA, ty, curved=False)
    Vl = by_cluster(pl, cl)
    j = nl.index("score")
    lin = rows_of(nl, bl, Vl, standard=name, model="A straight score", comments=len(A), threads=A["thread_id"].nunique())
    for r in lin:
        if r["term"] in TYPES and bl[j] > 3 * math.sqrt(Vl[j, j]):
            i = nl.index(r["term"])
            q = bl[i] / bl[j]
            se = math.sqrt(max(Vl[i, i] - 2 * q * Vl[i, j] + q * q * Vl[j, j], 0)) / bl[j]
            r.update(threshold_shift_sd=q, shift_low=q - 1.96 * se, shift_high=q + 1.96 * se)
    models += lin
    nc, bc, pc_, _ = fit_a(A, SA, ty, extra=pd.DataFrame({f"score x {t}": SA * ty[t] for t in ty}))
    models += rows_of(nc, bc, by_cluster(pc_, cl), standard=name, model="C", comments=len(A), threads=A["thread_id"].nunique())

    B, SB = d[ib].reset_index(drop=True), S[ib].reset_index(drop=True)
    XB = pd.concat([type_columns(B), pd.DataFrame({"score": SB, "score_sq": SB**2, "score_cu": SB**3}), controls(B, within=True)], axis=1)
    bb, Vb, nth = cond_logit(XB.to_numpy(float), B["thread_id"].to_numpy(), B["case"].to_numpy(bool))
    models += rows_of(list(XB.columns), bb, Vb, standard=name, model="B", comments=len(B), threads=nth)

    lam = reg["reliability"][name]
    grid = [(r, 0.0, 0.0) for r in sorted({*RELIABILITY, lam})] + [(lam, m, 0.0) for m in (-0.2, -0.1, 0.1, 0.2)] + [(lam, 0.0, s) for s in (0.25, 0.5)]
    err = [{"standard": name, **r} for r in corrected(A, SA, ty, grid)]

    # sensitivity
    def add(label, sub, s, types):
        n, b, p, _ = fit_a(sub, s, types)
        sens.extend(r for r in rows_of(n, b, by_cluster(p, sub["thread_id"].to_numpy()), standard=name, check=label, comments=len(sub))
                    if r["term"] in types.columns)
    add("reference: cultural", A, SA, type_columns(A, "cultural"))
    for t in reg["confirmatory_types"]:
        add("each type against all others", A, SA, ty[[t]])
    if "all_types" in A:
        sets = A["all_types"].fillna("").str.split(";")
        add("several types per comment", A, SA, pd.DataFrame({t: (A["type"].eq(t) if t == "no_topic" else sets.map(lambda x, t=t: t in x)).astype(float) for t in TYPES}))
    deb = [c for c in A if c.startswith("debate_")]
    if deb and A[deb].notna().all(axis=None):
        add("DEBATE probabilities in place of keywords", A, SA, A[deb].astype(float))
    yr = A["month"].str[:4]
    for lab, k in [("without 2026", yr != "2026")] + [(f"year {y}", yr == y) for y in sorted(yr.unique())]:
        if 0 < k.sum() < len(A) and A.loc[k, "case"].sum() > 200:
            add(lab, A[k].reset_index(drop=True), SA[k].reset_index(drop=True), type_columns(A[k].reset_index(drop=True)))
    return {"models": models, "error": err, "sensitivity": sens}


def decide(models: pd.DataFrame, err: pd.DataFrame, reg: dict) -> pd.DataFrame:
    """The registered decision rule."""
    std_, conf, alpha = reg["standards"], reg["confirmatory_types"], reg["alpha"]

    def get(model, s, term):
        return models[(models["model"] == model) & (models["standard"] == s) & (models["term"] == term)].iloc[0]
    padj = {s: holm({t: get("A", s, t)["p"] for t in conf}) for s in std_}
    rows = []
    for t in conf:
        r = {"hypothesis": f"gap: {t}"}
        one, two, three, small, below = [], [], [], [], []
        for s in std_:
            a = get("A", s, t)
            e = err[(err["standard"] == s) & (err["type"] == t) & (err["reliability"] == reg["reliability"][s]) & (err["lean_sd"] == 0) & (err["shared_cues"] == 0)].iloc[0]
            b = get("B", s, t)
            one.append(a["coef"] > 0 and padj[s][t] < alpha)
            two.append(e["corrected_low"] > 0)
            three.append(b["ci_low"] > 0)
            small.append(a["ci_high"] < math.log(reg["smallest_odds_ratio"]))
            below.append(a["coef"] < 0 and padj[s][t] < alpha)
            r |= {f"{s}: odds ratio": math.exp(a["coef"]), f"{s}: low": math.exp(a["ci_low"]), f"{s}: high": math.exp(a["ci_high"]),
                  f"{s}: p (Holm)": padj[s][t], f"{s}: corrected odds ratio": math.exp(e["corrected_gap"]),
                  f"{s}: corrected low": math.exp(e["corrected_low"]), f"{s}: within threads": math.exp(b["coef"]),
                  f"{s}: within threads low": math.exp(b["ci_low"])}
        need3 = t in reg["also_within_threads"]
        ok = all(one) and all(two) and (all(three) or not need3)
        r |= {"1 significant with every standard": all(one), "2 survives the correction": all(two), "3 holds within threads": all(three) if need3 else "not required"}
        r["reading"] = ("supported" if ok else
                        "a gap in the opposite direction" if all(below) else
                        "no gap of a size we consider meaningful" if all(small) else
                        "a gap that depends on how incivility is measured" if any(one) and not all(one) else
                        "a gap that measurement error could explain" if all(one) and not all(two) else
                        "a gap across threads that is not confirmed within them" if all(one) else "inconclusive")
        rows.append(r)
        cs = [get("C", s, f"score x {t}") for s in std_]
        rows.append({"hypothesis": f"concentration at low incivility: {t}", **{f"{s}: interaction": c["coef"] for s, c in zip(std_, cs)},
                     **{f"{s}: interaction p": c["p"] for s, c in zip(std_, cs)},
                     "reading": "not tested: its gap is not supported" if not ok else
                                "supported" if all(c["coef"] < 0 and c["p"] < alpha for c in cs) else "inconclusive"})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- data
def registration() -> dict:
    if not REGISTRATION.exists():
        raise SystemExit("LOCKED: Study 3 is not registered yet (no config/study3/registration.json). --check and --shuffle work now.")
    r = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    bad = []
    if not re.fullmatch(r"https://(osf\.io|doi\.org)/\S+", r.get("registration_url", "")) or "XXXXX" in r["registration_url"]:
        bad.append("registration_url")
    if not re.fullmatch(r"20\d\d-\d\d-\d\d", r.get("registered_on", "")):
        bad.append("registered_on")
    if not r.get("standards") or set(r["standards"]) - set(STANDARDS):
        bad.append("standards")
    for s in r.get("standards", []):
        v = r.get("reliability", {}).get(s)
        if not isinstance(v, (int, float)) or not 0 < v <= 1:
            bad.append(f"reliability of {s}")
    if not r.get("confirmatory_types") or set(r["confirmatory_types"]) - set(TYPES):
        bad.append("confirmatory_types")
    if bad:
        raise SystemExit(f"LOCKED: missing or wrong in registration.json: {', '.join(bad)}")
    return r


def load_sample(scores: Path, standards: list[str]) -> pd.DataFrame:
    key = LOCAL / "study3_key.parquet"
    if not key.exists():
        raise SystemExit("No Study 3 sample: run 11a first.")
    d = pd.read_parquet(key)
    miss = d["thread_age_hours"].isna()
    if miss.any():
        print(f"  {miss.sum():,} comments without a thread start time: median used")
        d.loc[miss, "thread_age_hours"] = d["thread_age_hours"].median()
    for f in [STANDARDS[s][0] for s in standards] + ["debate"]:
        p = scores / f"{f}_scores.csv"
        if not p.exists():
            if f == "debate":
                continue
            raise SystemExit(f"No {p}: run 8b on measures/local/study3_texts.csv first.")
        s = pd.read_csv(p).drop_duplicates("comment_id")
        d = d.merge(s, on="comment_id", how="left")
        print(f"  {f}: {d[s.columns[1]].isna().sum():,} of {len(d):,} without a score")
    return d


def scramble(d: pd.DataFrame, rng) -> pd.DataFrame:
    """Scores move at random between comments. Cases and thread controls get types drawn at random from the population's mix;
    baseline controls keep theirs, since their weights depend on it. So no true gap is left in any model."""
    d = d.copy()
    d["in_thread"] &= ~d["in_baseline"]
    sc = [c for c in d if c.startswith(("tox_", "cope_", "debate_"))]
    d[sc] = d[sc].to_numpy()[rng.permutation(len(d))]
    b = d[d["in_baseline"]]
    pop = b.groupby("type")["weight"].sum()
    n = d["case"].sum()
    new = rng.choice(pop.index.to_numpy(), size=n, p=(pop / pop.sum()).to_numpy())
    d.loc[d["case"], "type"] = new
    only = d["in_thread"]
    d.loc[only, "type"] = rng.choice(pop.index.to_numpy(), size=only.sum(), p=(pop / pop.sum()).to_numpy())
    d["all_types"] = d["type"].where(d["type"] != "no_topic", "")
    return d


def unreadable(start: str, end: str) -> pd.DataFrame:
    """Share of Rule 2 removals without archived text, by topic of the thread (9a and 9b)."""
    c = pd.read_parquet(LOCAL / f"cmv_comments_{start}_{end}.parquet", columns=["thread_id", "group", "readable"])
    c = c[c["group"] == "rule2"]
    meta = json.loads((LOCAL / "topic_bits.json").read_text(encoding="utf-8"))
    kw = pd.read_csv(REPO / "config" / "topics" / meta["keywords"], dtype=str, keep_default_na=False).drop_duplicates("topic_id").set_index("topic_id")
    th = pd.read_parquet(LOCAL / "cmv_thread_topics.parquet").drop_duplicates("thread_id").set_index("thread_id")["bits"]
    bits = c["thread_id"].map(th).fillna(0).astype("int64").to_numpy()
    rows = []
    for lab, ok in [("elections and parties", lambda t: t == "elections"), ("politicized identity", lambda t: kw.at[t, "category_rank"] == "2"),
                    ("policy", lambda t: kw.at[t, "category_rank"] == "3"), ("non-political", lambda t: kw.at[t, "category_rank"] == "5"), ("all removals", None)]:
        k = np.ones(len(c), bool) if ok is None else (bits & sum(1 << i for i, t in enumerate(meta["topics"]) if ok(t))) > 0
        rows.append({"thread_topic": lab, "removals": int(k.sum()), "unreadable_pct": round(100 * (~c["readable"].to_numpy()[k]).mean(), 1) if k.any() else np.nan})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- check on simulated comments
def simulate(rng, gap: dict, ruder: dict, reliability: float, threads: int = 5000, per: int = 90, per_type: int = 2500):
    """Threads of comments with a true incivility, a removal rule with the gaps given, and 11a's three-part sample."""
    allt = [*TYPES, REF]
    base = np.array([0.09, 0.04, 0.06, 0.18, 0.09, 0.05, 0.03, 0.40, 0.06])
    n = threads * per
    th = np.repeat(np.arange(threads), per)
    main = rng.choice(len(allt), threads, p=base)
    ty = np.where(rng.random(n) < 0.35, main[th], rng.choice(len(allt), n, p=base))
    t = np.array(allt, dtype=object)[ty]
    lift = np.array([ruder.get(x, 0.0) for x in allt])[ty]
    u = lift + 0.4 * rng.normal(size=threads)[th] + math.sqrt(1 - 0.16) * rng.normal(size=n)
    noise = math.sqrt((1 - reliability) / reliability)
    d = pd.DataFrame({"comment_id": np.arange(n).astype(str), "thread_id": th, "type": t, "words": np.exp(rng.normal(3.7, 1, n)).astype(int) + 1,
                      "top_level": rng.random(n) < 0.25, "thread_age_hours": rng.exponential(12, n),
                      "month": np.array([f"{2024 + k // 12}-{k % 12 + 1:02d}" for k in range(24)])[rng.integers(0, 24, threads)][th]})
    d["quarter"] = d["month"].str[:4] + "Q" + ((d["month"].str[5:7].astype(int) - 1) // 3 + 1).astype(str)
    d["thread_size"] = np.exp(rng.normal(5, 1, threads)).astype(int)[th] + 1
    eta = -5.3 + 1.0 * u + np.array([gap.get(x, 0.0) for x in allt])[ty] + 0.5 * rng.normal(size=threads)[th] - 0.1 * np.log(d["words"]) + 0.2 * d["top_level"]
    d["case"] = rng.random(n) < 1 / (1 + np.exp(-eta))
    for name, k in (("tox_toxicity", 1.0), ("cope_p_violation", 1.0)):
        d[name] = 1 / (1 + np.exp(-(u + k * noise * rng.normal(size=n) - 2)))
    d["key"] = rng.random(n)
    need = d[d["case"]].groupby("thread_id").size()
    c = d[~d["case"]]
    pool = c[c["thread_id"].isin(need.index)].sort_values("key")
    inth = pool[pool.groupby("thread_id").cumcount() < pool["thread_id"].map(need)].index
    d["in_thread"] = d.index.isin(inth)
    d["in_baseline"], d["weight"] = False, np.nan
    for _, g in c.groupby("type"):
        s = g.nsmallest(per_type, "key")
        d.loc[s.index, "in_baseline"] = True
        d.loc[s.index, "weight"] = len(g) / len(s)
    d.loc[d["case"], "weight"] = 1.0
    d["all_types"] = d["type"].where(d["type"] != "no_topic", "")
    return d[d["case"] | d["in_thread"] | d["in_baseline"]].reset_index(drop=True)


CHECK_REG = {"standards": list(STANDARDS), "reliability": {s: 0.6 for s in STANDARDS}, "confirmatory_types": ["partisan", "identity"],
             "also_within_threads": ["identity"], "smallest_odds_ratio": 1.2, "alpha": 0.05}


def check(reps: int) -> None:
    rng = np.random.default_rng(1)
    print("Simulated comments. True answer: partisan comments are ruder but NOT over-removed; identity comments ARE (log odds 0.40).\n"
          "The incivility measure has reliability 0.6.")
    res, reads = [], []
    for i in range(reps):
        d = simulate(rng, gap={"identity": 0.40}, ruder={"partisan": 0.5, "identity": 0.2}, reliability=0.6)
        m, e = [], []
        for s in STANDARDS:
            r = analyse(d, s, STANDARDS[s][1], CHECK_REG)
            m += r["models"]
            e += r["error"]
        m, e = pd.DataFrame(m), pd.DataFrame(e)
        s0 = "Detoxify toxicity"
        for t in ("partisan", "identity", "policy"):
            a = m[(m["model"] == "A") & (m["standard"] == s0) & (m["term"] == t)].iloc[0]
            b = m[(m["model"] == "B") & (m["standard"] == s0) & (m["term"] == t)].iloc[0]
            c = e[(e["standard"] == s0) & (e["type"] == t) & (e["reliability"] == 0.6) & (e["lean_sd"] == 0) & (e["shared_cues"] == 0)].iloc[0]
            res.append({"type": t, "A": a["coef"], "A_se": a["se"], "B": b["coef"], "B_se": b["se"], "corrected": c["corrected_gap"],
                        "c_se": (c["corrected_high"] - c["corrected_low"]) / 3.92, "c_covers_0": c["corrected_low"] <= 0 <= c["corrected_high"]})
        dec = decide(m, e, CHECK_REG)
        reads += [(h, x) for h, x in zip(dec["hypothesis"], dec["reading"]) if h.startswith("gap")]
        print(f"\r  {i + 1}/{reps}", end="", flush=True)
    r = pd.DataFrame(res)
    g = r.groupby("type").agg(A=("A", "mean"), A_spread=("A", "std"), A_se=("A_se", "mean"), B=("B", "mean"), B_spread=("B", "std"), B_se=("B_se", "mean"),
                              corrected=("corrected", "mean"), corrected_spread=("corrected", "std"), corrected_se=("c_se", "mean"), interval_covers_0=("c_covers_0", "mean"))
    print("\n\nAverage over simulations (spread = actual variation, se = what the model reports; they should be close)")
    print(g.round(3).T.to_string())
    print("\nHow often each reading was given")
    print(pd.Series(reads).value_counts().to_string())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reps", type=int, default=20, help="simulations for --check")
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--scores", default=str(REPO / "measures" / "benchmarks_study3"))
    ap.add_argument("--start", default="2023-11")
    ap.add_argument("--end", default="2026-10")
    ap.add_argument("--label", default="")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if args.check:
        return check(args.reps)
    if args.shuffle:
        have = [s for s, (f, _) in STANDARDS.items() if (Path(args.scores) / f"{f}_scores.csv").exists()]
        if not have:
            raise SystemExit(f"No scores in {args.scores}: run 8b on measures/local/study3_texts.csv first, or use --check.")
        reg = {**CHECK_REG, "standards": have}
    else:
        reg = registration()
    d = load_sample(Path(args.scores), reg["standards"])
    if args.shuffle:
        d = scramble(d, np.random.default_rng(args.seed))
        run, out = None, LOCAL / "tests_study3_shuffled"
        out.mkdir(parents=True, exist_ok=True)
    else:
        run = results_io.Run("tests_study3", args.label)
        out = run.tables
    m, e, s = [], [], []
    for name in reg["standards"]:
        r = analyse(d, name, STANDARDS[name][1], reg)
        m, e, s = m + r["models"], e + r["error"], s + r["sensitivity"]
        print(f"  {name}: done")
    m, e, s = pd.DataFrame(m), pd.DataFrame(e), pd.DataFrame(s)
    for x in (m, s):
        x["odds_ratio"] = np.exp(x["coef"].where(x["coef"].abs() < 50))
    dec = decide(m, e, reg)
    dec.round(4).to_csv(out / "0_decisions.csv", index=False)
    m.round(5).to_csv(out / "1_models.csv", index=False)
    e.round(5).to_csv(out / "2_measurement_error.csv", index=False)
    s.round(5).to_csv(out / "3_sensitivity.csv", index=False)
    if run:
        size = d.assign(part=np.where(d["case"], "cases", "controls")).groupby(["type", "part"]).size().unstack(fill_value=0)
        size["baseline_controls"] = d[d["in_baseline"]].groupby("type").size()
        size["thread_controls"] = d[d["in_thread"]].groupby("type").size()
        size.drop(columns="controls").to_csv(out / "4_sample.csv")
        unreadable(args.start, args.end).to_csv(out / "5_unreadable_removals.csv", index=False)
        print(dec[["hypothesis", "reading"]].to_string(index=False))
        run.finish(inputs={"key": LOCAL / "study3_key.parquet", "registration": REGISTRATION}, registration=reg["registration_url"])
    else:
        print(f"SCRAMBLED (no results in here) -> {out}")


if __name__ == "__main__":
    main()
