"""5d_topic_stability.py: a stronger stability check for a 5c topic run, varying UMAP and the sample.

5c's own stability score varies only the k-means seed, on fixed UMAP coordinates and a fixed sample, which is
the easiest test to pass. Here each refit:
  1. draws a fresh random subsample of the run's texts (default 80%),
  2. refits UMAP with a new seed, then k-means at each k,
  3. compares the result with the run's own topics on the texts the two share.

Reported per k: the adjusted Rand index (ARI) of each refit against the run's topics; and per topic, Hennig's
(2007) cluster-wise stability: the Jaccard similarity between the topic and its best-matching refit cluster,
averaged over refits. Hennig's bands: below 0.5 the topic dissolves; 0.6-0.75 a pattern, but where it belongs
is unclear; above 0.75 valid and stable; above 0.85 highly stable.

Reads the run's doc_topics.parquet and sample (topic_runs/latest/<label>/) and the embedding cache that 5c wrote
(topic_runs/embeddings/<source>/), so no text is embedded again.

Writes descriptive_results/topics_bertopic/<label>/stability_refits.csv and stability_topics.csv (text-free).

Usage (from the repo root):
  python scripts/5d_topic_stability.py --label cmv_mpnet
  python scripts/5d_topic_stability.py --label cmv_mpnet --k 20 --refits 5 --frac 0.8
Needs: the 5c requirements (umap-learn, scikit-learn). About 1-3 minutes per refit for 42,000 texts.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)


def load_5c():
    spec = importlib.util.spec_from_file_location("topics5c", REPO / "scripts" / "5c_topics_bertopic.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["topics5c"] = mod
    spec.loader.exec_module(mod)
    return mod


def band(j: float) -> str:
    if j >= 0.85:
        return "highly stable (>= 0.85)"
    if j > 0.75:
        return "valid and stable (> 0.75)"
    if j >= 0.6:
        return "pattern, uncertain (0.6-0.75)"
    if j > 0.5:
        return "weak (0.5-0.6)"
    return "dissolved (<= 0.5)"


def best_jaccard(ref: np.ndarray, new: np.ndarray, topic: int) -> float:
    a = ref == topic
    if not a.any():
        return np.nan
    best = 0.0
    for c in np.unique(new[a]):
        b = new == c
        best = max(best, (a & b).sum() / (a | b).sum())
    return best


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--label", required=True, help="the 5c run label, e.g. cmv_mpnet")
    ap.add_argument("--work-dir", default=str(REPO / "topic_runs"))
    ap.add_argument("--k", type=int, nargs="+", help="k values to check (default: those the run wrote)")
    ap.add_argument("--refits", type=int, default=5)
    ap.add_argument("--frac", type=float, default=0.8, help="share of texts in each refit's subsample")
    ap.add_argument("--seed", type=int, default=1000, help="refit r uses seed + r (5c's run used 42)")
    args = ap.parse_args()

    import umap
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score

    c5 = load_5c()
    work = Path(args.work_dir)
    run = work / "latest" / args.label
    info = json.loads((run / "run_info.json").read_text(encoding="utf-8"))
    settings = info["settings"] if isinstance(info["settings"], dict) else ast.literal_eval(info["settings"])
    docs = pd.read_parquet(run / "doc_topics.parquet")
    sample = pd.read_parquet(run / "sample" / "sample_texts.parquet", columns=["id", "text_clean"])
    d = docs.merge(sample.rename(columns={"text_clean": "clean"}), on="id", how="left", validate="one_to_one")
    ks = args.k or [int(c.split("_k")[1]) for c in docs.columns if c.startswith("topic_k")]
    X = c5.embed(d, info["embedding_model"], work / "embeddings" / settings["source"], int(settings.get("batch", 64)),
                 int(settings.get("max_len", 256)))
    n = len(d)
    print(f"{n:,} texts, {info['embedding_model']}; k = {ks}; {args.refits} refits of {args.frac:.0%}")

    refit_rows, topic_rows = [], []
    for r in range(args.refits):
        rng = np.random.default_rng(args.seed + r)
        idx = np.sort(rng.choice(n, int(n * args.frac), replace=False))
        Z = umap.UMAP(n_neighbors=min(15, len(idx) - 1), n_components=5, min_dist=0.0, metric="cosine",
                      random_state=args.seed + r).fit_transform(X[idx])
        for k in ks:
            ref = d[f"topic_k{k}"].to_numpy()[idx]
            new = KMeans(n_clusters=k, n_init=10, random_state=args.seed + r).fit_predict(Z)
            refit_rows.append({"k": k, "refit": r + 1, "texts": len(idx), "ari_vs_run": round(adjusted_rand_score(ref, new), 3)})
            for t in range(k):
                topic_rows.append({"k": k, "refit": r + 1, "topic": t, "jaccard": best_jaccard(ref, new, t)})
            print(f"  refit {r + 1}, k = {k}: ARI {refit_rows[-1]['ari_vs_run']:.3f}")

    out = REPO / "descriptive_results" / "topics_bertopic" / args.label
    out.mkdir(parents=True, exist_ok=True)
    rf = pd.DataFrame(refit_rows)
    rf.to_csv(out / "stability_refits.csv", index=False)
    tp = pd.DataFrame(topic_rows).groupby(["k", "topic"])["jaccard"].agg(["mean", "min", "max"]).round(3).reset_index()
    tp = tp.rename(columns={"mean": "jaccard_mean", "min": "jaccard_min", "max": "jaccard_max"})
    tp["hennig_band"] = tp["jaccard_mean"].map(band)
    tp.to_csv(out / "stability_topics.csv", index=False)
    for k in ks:
        s = tp[tp["k"] == k]
        print(f"k = {k}: mean ARI {rf.loc[rf['k'] == k, 'ari_vs_run'].mean():.3f}; topics by band: "
              f"{s['hennig_band'].value_counts().to_dict()}")
    print(f"-> {out / 'stability_refits.csv'}, {out / 'stability_topics.csv'}")


if __name__ == "__main__":
    main()
