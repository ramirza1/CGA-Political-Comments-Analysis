"""5c_topics_bertopic.py: what r/ChangeMyView discusses, found inductively from posts and comments.

Adapted from the AI discourse project's topic script (reddit-ai-politicization scripts/09_topics.py, Dec 2026
version), which follows the BERTopic architecture (Grootendorst 2022): embed -> UMAP -> cluster -> c-TF-IDF labels.
This is the "topics first" step of the incivility paper (docs/measurement_and_analysis_plan.md, step 1): the topics
found here are read, named and mapped to explicitly political / issue-based / not political, and that mapping
defines "political" for the paper and the DEBATE hypotheses.

Two sources:
  --source cga   CGA-CMV comments (2015-2022), text_own from prepped_data_anonymized/comments_text_clean.rds
                 (quoted paragraphs already removed by 4_descriptives_content.R). The corpus has no post bodies.
  --source cmv   The full r/CMV archive from reddit-data-pipeline: <cmv-dir>/{submissions,comments}/year=YYYY/,
                 posts (title + body) and comments, sampled by year (2013-2026). Text stays on the laptop.

    python scripts/5c_topics_bertopic.py --source cga --quick --model all-MiniLM-L6-v2      # small test
    python scripts/5c_topics_bertopic.py --source cga --model all-MiniLM-L6-v2              # iterate fast
    python scripts/5c_topics_bertopic.py --source cga                                       # final: all-mpnet-base-v2
    python scripts/5c_topics_bertopic.py --source cmv --cmv-dir E:/RedditArchive/derived/changemyview
    python scripts/5c_topics_bertopic.py --source cmv --cmv-dir ... --kinds submissions     # original posts only
    python scripts/5c_topics_bertopic.py --source cga --k-final 12 20                       # rerun with chosen k (cached)
    python scripts/5c_topics_bertopic.py --source cga --model tfidf --quick                 # no download: pipeline test only

Design, as in the AI project:
  - Discover-then-measure (Egami et al. 2022): every text is put in one half by a hash of its id. This script reads
    only the discovery half (0); the measurement half (1) stays untouched for the classifier that measures the topics
    later. The hash is the same in both sources, so a CGA comment falls in the same half in the full archive.
  - Sampled within cells (kind x year), drawn at random, so every year counts and shares are representative within
    cells. Sample first, clean second.
  - Embeddings: a local sentence-transformers model (default all-mpnet-base-v2). Nothing leaves the laptop. Cached.
  - UMAP to 5 dimensions (clustering) and 2 (plots); k-means over a k sweep scored on silhouette, coherence (NPMI),
    diversity and stability across seeds; HDBSCAN as a check.
  - Labels: class-based TF-IDF; CMV boilerplate (cmv, view, delta, ...) is a stopword for labels only.

Output, one folder per run (never overwritten): <work-dir>/runs/<id>_<label>/, with latest/<label>/:
  sample/ (texts drawn, for an LDA check), k_sweep.csv/.png, k<k>/ (topics.csv, topic_terms_top25.csv, wordclouds,
  shared_terms, topic_similarity, examples.csv, shares.csv, umap.png, shares.png), codebook_draft.csv (topics with
  blank columns to name them and map them to political categories), hdbscan_check.csv, doc_topics.parquet,
  run_info.json.
<work-dir> (default topic_runs/) is gitignored: the sample, examples and doc_topics hold text or comment IDs.
Text-free outputs (k sweep, topics, terms, shares, figures, codebook draft) are copied to
descriptive_results/topics_bertopic/<label>/, which is committed.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import time
import warnings
import zlib
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq
from tqdm import tqdm

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
K_MAX = 30
SNIPPET = 400

# --------------------------------------------------------------------------- stopwords (labels only)
# Embeddings see the full cleaned text. Labels use scikit-learn's English list plus the groups below.
SNOWBALL = """
i me my myself we our ours ourselves you your yours yourself yourselves he him his himself she her hers herself
it its itself they them their theirs themselves what which who whom this that these those am is are was were be
been being have has had having do does did doing would should could ought im youre hes shes its were theyre ive
youve weve theyve id youd hed shed wed theyd ill youll hell shell well theyll isnt arent wasnt werent hasnt havent
hadnt doesnt dont didnt wont wouldnt shant shouldnt cant cannot couldnt mustnt lets thats whos whats heres theres
whens wheres whys hows a an the and but if or because as until while of at by for with about against between into
through during before after above below to from up down in out on off over under again further then once here
there when where why how all any both each few more most other some such no nor not only own same so than too very
will
""".split()
REDDIT_FILLER = """
lol lmao lmfao rofl haha tbh imo imho idk iirc afaik smh btw fyi tldr yeah yep yup nope nah yes okay ok oh um uh
gonna wanna gotta kinda sorta pretty really actually literally basically probably maybe honestly anyway guess
just like thing things stuff lot lots kind sort mean means think thought know knew say says said got get gets
getting going want wants way good sure make makes made let edit deleted removed people someone something
anything everything can now see put also even still much many one
use person need time year point look new try come give take tell day week month million billion thousand
using used better best good bad great worse help ask feel felt feeling seem start keep talk saying able different
https http www com org amp gt lt nbsp xb
""".split()
REDDIT_META = ("subreddit sub thread upvote downvote karma mod mods moderator op repost crosspost reddit post "
               "comment reply").split()
# r/CMV's own furniture (from 5_topics.py's title boilerplate, plus deltas): words about debating, not the topic
CMV_WORDS = """
cmv changemyview view views change changed changing believe believes belief opinion opinions argue argument arguments
delta deltas awarded agree disagree true false wrong right fact facts reason reasons claim claims
everyone anyone generally overall inherently simply truly
""".split()
EXTRA_STOPWORDS = SNOWBALL + REDDIT_FILLER + REDDIT_META + CMV_WORDS

# --------------------------------------------------------------------------- text
URL_RE = re.compile(r"https?://\S+|www\.\S+")
MDLINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
QUOTE_RE = re.compile(r"(?m)^\s*(?:>|&gt;).*$")
USER_RE = re.compile(r"(?<![\w/])/?u/[A-Za-z0-9_-]+")
ZW_RE = re.compile(r"&#x200[bB];|\u200b|&nbsp;")
MARK_RE = re.compile(r"[*_~`#|^]+|\\")
SPACE_RE = re.compile(r"\s+")
# Moderator and bot boilerplate on r/CMV (removal notices, delta confirmations, the footer on every post)
BOT_TEXT_RE = re.compile(
    r"has been removed for breaking rule|your (?:comment|submission) has been removed|confirmed: \d+ delta|"
    r"delta awarded|this delta has been rejected|hello, users of cmv|^\s*(?:\[deleted\]|\[removed\])\s*$",
    re.IGNORECASE)
BOT_AUTHORS = {"AutoModerator", "DeltaBot", "CMVModBot"}
CLEAN_VERSION = "c2cmv"


def clean(text: str) -> str:
    """Reddit markdown to plain text: drop quoted lines (they repeat the parent), links, u/ mentions, markup."""
    t = QUOTE_RE.sub(" ", text or "")
    t = MDLINK_RE.sub(r"\1", t)
    t = URL_RE.sub(" ", t)
    t = ZW_RE.sub(" ", t)
    t = html.unescape(t)
    t = USER_RE.sub(" ", t)
    t = MARK_RE.sub(" ", t)
    return SPACE_RE.sub(" ", t).strip()


WORD_RE = re.compile(r"[a-z][a-z0-9\-]*")


@lru_cache(maxsize=200_000)
def lemma(word: str) -> str:
    try:
        import simplemma
    except ImportError:
        return word
    return simplemma.lemmatize(word, lang="en").lower()


@lru_cache(maxsize=1)
def stopwords() -> list[str]:
    from sklearn.feature_extraction import text as sk_text
    words = set(sk_text.ENGLISH_STOP_WORDS) | set(EXTRA_STOPWORDS)
    return sorted(words | {lemma(w) for w in words if "." not in w})


def label_text(text: str) -> str:
    t = re.sub(r"['\u2019]s\b", "", text.lower())
    t = re.sub(r"['\u2019]", "", t)
    return WORD_RE.sub(lambda m: lemma(m.group()), t)


def half(ids) -> np.ndarray:
    """0 = discovery half, 1 = measurement half: fixed by the id (same function as the AI project)."""
    return np.array([int(hashlib.md5(str(i).encode()).hexdigest()[:8], 16) % 2 for i in ids], dtype=np.int8)


# --------------------------------------------------------------------------- loading: CGA
def load_cga(prepped: Path, min_words: int, per_cell: int, seed: int) -> tuple[pd.DataFrame, dict]:
    import pyreadr
    text = pyreadr.read_r(prepped / "comments_text_clean.rds")[None][["comment_id", "text_own"]]
    enr = pyreadr.read_r(prepped / "comments_enriched.rds")[None][["comment_id", "timestamp_dt"]]
    df = text.merge(enr, on="comment_id", validate="one_to_one").rename(columns={"comment_id": "id"})
    ts = pd.to_datetime(df.pop("timestamp_dt"))
    df["year"], df["month"] = ts.dt.strftime("%Y"), ts.dt.strftime("%Y-%m")
    df["kind"] = "comments"
    stats = {"texts_read": len(df)}
    df = df[half(df["id"]) == 0]
    stats["discovery_half"] = len(df)
    df = df.rename(columns={"text_own": "raw"})
    return _draw(df, min_words, per_cell, seed, stats, already_cleaned=False)


# --------------------------------------------------------------------------- loading: full r/CMV archive
def _years(cmv_dir: Path, kind: str) -> list[str]:
    return sorted(p.name.split("=", 1)[1] for p in (cmv_dir / kind).glob("year=*") if p.is_dir())


def load_cmv(cmv_dir: Path, kinds: list[str], years: set[str] | None, min_words: int, per_cell: int, seed: int,
             oversample: float = 3.0) -> tuple[pd.DataFrame, dict]:
    """Sample first, clean second: step 1 reads ids and cheap filters (no text kept); step 2 reads, cleans and checks
    the texts in a random order, in rounds, until each kind x year cell has per_cell texts or runs out."""
    stats = dict(texts_read=0, bot_or_mod=0, too_short=0, discovery_half=0, cleaned=0, too_short_after_cleaning=0,
                 duplicates=0)
    out, seen = [], set()
    for kind in kinds:
        text_cols = ["body"] if kind == "comments" else ["title", "selftext"]
        for year in tqdm(_years(cmv_dir, kind), desc=f"r/CMV {kind}", unit="year"):
            if years and year not in years:
                continue
            dset = ds.dataset(cmv_dir / kind / f"year={year}", format="parquet")
            cand = []
            for b in dset.to_batches(columns=["id", "created_utc", "author", "distinguished"] + text_cols,
                                     batch_size=200_000):
                t = pa.Table.from_batches([b])
                stats["texts_read"] += len(t)
                body = t["body"] if kind == "comments" else pc.binary_join_element_wise(
                    pc.fill_null(t["title"], ""), pc.fill_null(t["selftext"], ""), " ")
                body = pc.fill_null(body, "")
                bot = pc.or_(pc.is_in(pc.fill_null(t["author"], ""), value_set=pa.array(sorted(BOT_AUTHORS))),
                             pc.equal(pc.fill_null(t["distinguished"], ""), "moderator"))
                bot = pc.or_(bot, pc.match_substring_regex(body, BOT_TEXT_RE.pattern, ignore_case=True))
                words = pc.fill_null(pc.list_value_length(pc.utf8_split_whitespace(body)), 0)
                short = pc.less(words, min_words)
                stats["bot_or_mod"] += pc.sum(bot).as_py() or 0
                stats["too_short"] += pc.sum(pc.and_(short, pc.invert(bot))).as_py() or 0
                keep = pc.and_(pc.invert(bot), pc.invert(short)).to_numpy(zero_copy_only=False)
                ids = np.array(t["id"].to_pylist(), dtype=object)
                ok = keep & (half(ids) == 0)
                stats["discovery_half"] += int(ok.sum())
                if ok.any():
                    ts = t["created_utc"].to_numpy(zero_copy_only=False)[ok]
                    cand.append(pd.DataFrame({"id": ids[ok], "created_utc": ts}))
            if not cand:
                continue
            c = pd.concat(cand, ignore_index=True)
            rng = np.random.default_rng([seed, zlib.crc32(f"{kind}{year}".encode())])
            c = c.assign(r=rng.random(len(c))).sort_values("r", kind="stable").reset_index(drop=True)
            step, got, need, rnd = max(int(per_cell * oversample), 200), [], per_cell, 0
            while need > 0 and rnd * step < len(c):
                take = c.iloc[rnd * step:(rnd + 1) * step]
                want = pa.array(take["id"].tolist(), type=pa.string())
                tt = dset.to_table(columns=["id"] + text_cols, filter=ds.field("id").isin(want))
                if kind == "comments":
                    texts = dict(zip(tt["id"].to_pylist(), tt["body"].to_pylist()))
                else:
                    texts = {i: f"{a or ''}. {b or ''}" for i, a, b in
                             zip(tt["id"].to_pylist(), tt["title"].to_pylist(), tt["selftext"].to_pylist())}
                take = take.assign(clean=[clean(texts.get(i) or "") for i in take["id"]])
                stats["cleaned"] += len(take)
                take["words"] = take["clean"].str.split().str.len()
                okw = take["words"] >= min_words
                stats["too_short_after_cleaning"] += int((~okw).sum())
                take = take[okw]
                fresh = []
                for h_ in pd.util.hash_pandas_object(take["clean"], index=False).to_numpy():
                    fresh.append(h_ not in seen)
                    seen.add(h_)
                fresh = np.array(fresh, dtype=bool)
                stats["duplicates"] += int((~fresh).sum())
                take = take[fresh].head(need)
                got.append(take)
                need -= len(take)
                rnd += 1
            if got:
                g = pd.concat(got, ignore_index=True)
                g["month"] = pd.to_datetime(g["created_utc"], unit="s", utc=True).dt.strftime("%Y-%m")
                g["kind"], g["year"] = kind, year
                out.append(g.drop(columns="created_utc"))
    if not out:
        raise SystemExit(f"No texts found under {cmv_dir}: expected {{submissions,comments}}/year=YYYY/*.parquet.")
    df = pd.concat(out, ignore_index=True)
    stats["drawn"] = len(df)
    return df, stats


def _draw(df: pd.DataFrame, min_words: int, per_cell: int, seed: int, stats: dict,
          already_cleaned: bool) -> tuple[pd.DataFrame, dict]:
    """CGA is small enough to clean whole: clean, filter, de-duplicate, then draw per_cell per kind x year."""
    df = df.assign(clean=[t if already_cleaned else clean(t) for t in df["raw"].fillna("")])
    bot = df["clean"].str.contains(BOT_TEXT_RE)
    stats["bot_or_mod"] = int(bot.sum())
    df = df[~bot]
    df["words"] = df["clean"].str.split().str.len()
    stats["too_short_after_cleaning"] = int((df["words"] < min_words).sum())
    df = df[df["words"] >= min_words]
    n0 = len(df)
    df = df.drop_duplicates("clean")
    stats["duplicates"] = n0 - len(df)
    df = df.sample(frac=1, random_state=seed).groupby(["kind", "year"]).head(per_cell).reset_index(drop=True)
    stats["drawn"] = len(df)
    return df.drop(columns="raw"), stats


# --------------------------------------------------------------------------- the sample, saved for an LDA check
def tokens(text_label: str, _analyzer=[]) -> str:
    if not _analyzer:
        from sklearn.feature_extraction.text import CountVectorizer
        cv = CountVectorizer(stop_words=stopwords(), lowercase=False, preprocessor=None,
                             token_pattern=vectorizer(2).token_pattern)
        _analyzer.append(cv.build_analyzer())
    return " ".join(_analyzer[0](text_label))


def save_sample(d: pd.DataFrame, dest: Path, info: dict) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    out = d[["id", "kind", "year", "month", "words"]].copy()
    out["text_clean"] = d["clean"].to_numpy()
    out["text_label"] = [label_text(t) for t in tqdm(d["clean"], desc="Lemmatizing", unit="text", leave=False)]
    out["tokens"] = [tokens(t) for t in out["text_label"]]
    out.to_parquet(dest / "sample_texts.parquet", index=False)
    (dest / "stopwords.txt").write_text("\n".join(stopwords()) + "\n", encoding="utf-8")
    (dest / "sample_info.json").write_text(json.dumps({**info, "rows": len(out), "clean_version": CLEAN_VERSION,
                                                       "token_pattern": vectorizer(2).token_pattern}, indent=2,
                                                      default=str))


# --------------------------------------------------------------------------- embeddings
def embed(texts: pd.DataFrame, model_name: str, cache_dir: Path, batch: int, max_len: int) -> np.ndarray:
    cache_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^A-Za-z0-9]+", "_", model_name) + f"_{CLEAN_VERSION}_len{max_len}"
    ids_path, vec_path = cache_dir / f"{slug}_ids.parquet", cache_dir / f"{slug}.npy"
    have_ids, have = [], np.zeros((0, 0), dtype=np.float32)
    if model_name != "tfidf" and ids_path.exists() and vec_path.exists():
        have_ids = pd.read_parquet(ids_path)["id"].tolist()
        have = np.load(vec_path)
    pos = {i: k for k, i in enumerate(have_ids)}
    todo = texts[~texts["id"].isin(pos)].drop_duplicates("id")
    if len(todo):
        print(f"  embedding {len(todo):,} new texts with {model_name} ({len(pos):,} cached)")
        t0 = time.time()
        new = _encode(todo["clean"].tolist(), model_name, batch, max_len)
        print(f"  ... {(time.time() - t0) / 60:.1f} min")
        have = new if not len(have) else np.vstack([have, new])
        have_ids = have_ids + todo["id"].tolist()
        if model_name != "tfidf":
            pq.write_table(pa.table({"id": have_ids}), ids_path)
            np.save(vec_path, have)
        pos = {i: k for k, i in enumerate(have_ids)}
    return have[[pos[i] for i in texts["id"]]]


def _encode(texts: list[str], model_name: str, batch: int, max_len: int) -> np.ndarray:
    if model_name == "tfidf":
        # Test backend: TF-IDF + SVD, no download. Not for the real analysis.
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer
        x = TfidfVectorizer(min_df=2, stop_words="english").fit_transform(texts)
        v = TruncatedSVD(n_components=min(50, x.shape[1] - 1, len(texts) - 1), random_state=0).fit_transform(x)
    else:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(model_name)
        model.max_seq_length = min(max_len, model.max_seq_length)
        v = model.encode(texts, batch_size=batch, show_progress_bar=True, convert_to_numpy=True)
    v = v.astype(np.float32)
    n = np.linalg.norm(v, axis=1, keepdims=True)
    n[n == 0] = 1
    return v / n


# --------------------------------------------------------------------------- labels and scores
def vectorizer(min_df: int):
    from sklearn.feature_extraction.text import CountVectorizer
    return CountVectorizer(ngram_range=(1, 2), min_df=min_df, stop_words=stopwords(), preprocessor=label_text,
                           token_pattern=r"(?u)\b(?=[a-z0-9\-]{3,}\b)[a-z][a-z0-9\-]*[a-z0-9]\b")


def ctfidf(counts, labels: np.ndarray, k: int) -> np.ndarray:
    """Class-based TF-IDF (Grootendorst 2022): W(t, c) = tf(t, c) * log(1 + A / f(t))."""
    import scipy.sparse as sp
    onehot = sp.csr_matrix((np.ones(len(labels)), (labels, np.arange(len(labels)))), shape=(k, len(labels)))
    tc = np.asarray((onehot @ counts).todense(), dtype=float)
    tf = tc / np.maximum(tc.sum(axis=1, keepdims=True), 1)
    A = tc.sum() / k
    f = np.maximum(tc.sum(axis=0), 1)
    return tf * np.log(1 + A / f)


def top_terms(w: np.ndarray, vocab: np.ndarray, n: int) -> list[list[str]]:
    out = []
    for row in w:
        picked, seen = [], set()
        for j in np.argsort(row)[::-1]:
            if row[j] <= 0 or len(picked) >= n:
                break
            term = vocab[j]
            if term in seen:
                continue
            picked.append(term)
            seen.update(term.split())
        out.append(picked)
    return out


def npmi(binary, vocab_index: dict, topics: list[list[str]], n: int = 10) -> float:
    N = binary.shape[0]
    df_ = np.asarray(binary.sum(axis=0)).ravel()
    scores = []
    for words in topics:
        idx = [vocab_index[w] for w in words[:n] if w in vocab_index and " " not in w]
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                i, j = idx[a], idx[b]
                pij = binary[:, i].multiply(binary[:, j]).sum() / N
                if pij == 0:
                    scores.append(-1.0)
                    continue
                pi, pj = df_[i] / N, df_[j] / N
                scores.append(np.log(pij / (pi * pj)) / -np.log(pij))
    return float(np.mean(scores)) if scores else float("nan")


def diversity(topics: list[list[str]], n: int = 25) -> float:
    words = [w for t in topics for w in t[:n]]
    return len(set(words)) / max(len(words), 1)


# --------------------------------------------------------------------------- the model
def fit(d: pd.DataFrame, X: np.ndarray, ks: list[int], k_finals: list[int], seed: int, out: Path,
        hdbscan: bool) -> tuple[pd.DataFrame, dict | None]:
    import umap
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score, silhouette_score

    out.mkdir(parents=True, exist_ok=True)
    n = len(d)
    ks = sorted({k for k in ks + k_finals if k < n // 10}) or [max(2, min(min(k_finals), n // 10))]
    k_finals = list(dict.fromkeys(k if k in ks else min(ks, key=lambda j: abs(j - k)) for k in k_finals))
    print(f"  {n:,} texts: reducing dimensions (UMAP) ...")
    nn = min(15, n - 1)
    Z = umap.UMAP(n_neighbors=nn, n_components=5, min_dist=0.0, metric="cosine", random_state=seed).fit_transform(X)
    Z2 = umap.UMAP(n_neighbors=nn, n_components=2, min_dist=0.1, metric="cosine", random_state=seed).fit_transform(X)

    cv = vectorizer(min_df=max(2, min(5, n // 200)))
    counts = cv.fit_transform(d["clean"])
    vocab = cv.get_feature_names_out()
    uni = np.array([" " not in v for v in vocab])
    binary = (counts[:, uni] > 0).astype(np.int8).tocsc()
    vocab_index = {w: i for i, w in enumerate(vocab[uni])}
    sil_idx = np.random.default_rng(seed).choice(n, min(n, 10000), replace=False)

    rows, labels_at = [], {}
    for k in tqdm(ks, desc="  k sweep", unit="k", leave=False):
        runs = [KMeans(n_clusters=k, n_init=10, random_state=seed + r).fit_predict(Z) for r in range(3)]
        lab = runs[0]
        labels_at[k] = lab
        tops = top_terms(ctfidf(counts, lab, k), vocab, 25)
        rows.append({"k": k, "silhouette": silhouette_score(Z[sil_idx], lab[sil_idx]),
                     "coherence_npmi": npmi(binary, vocab_index, tops), "diversity": diversity(tops),
                     "stability_ari": np.mean([adjusted_rand_score(lab, r) for r in runs[1:]]),
                     "smallest_topic": int(np.bincount(lab).min()), "largest_topic": int(np.bincount(lab).max())})
        tqdm.write(f"    k={k:>3}  silhouette={rows[-1]['silhouette']:.3f}  npmi={rows[-1]['coherence_npmi']:.3f}  "
                   f"diversity={rows[-1]['diversity']:.2f}  stability={rows[-1]['stability_ari']:.2f}")
    sweep = pd.DataFrame(rows)
    sweep.to_csv(out / "k_sweep.csv", index=False)
    _plot_sweep(sweep, k_finals, out / "k_sweep.png")

    d_first = d.copy()
    for k_final in k_finals:
        o = out / f"k{k_final}"
        o.mkdir(parents=True, exist_ok=True)
        dk = _outputs(d, X, Z, Z2, counts, vocab, labels_at[k_final], k_final, o)
        d_first[f"topic_k{k_final}"] = labels_at[k_final]
        d_first["x"], d_first["y"] = dk["x"].to_numpy(), dk["y"].to_numpy()

    info = None
    if hdbscan:
        from sklearn.cluster import HDBSCAN
        print("  HDBSCAN check ...")
        h = HDBSCAN(min_cluster_size=max(15, n // 200)).fit_predict(Z)
        keep = h >= 0
        info = {"texts": n, "hdbscan_clusters": int(h.max() + 1), "unassigned_share": round(1 - keep.mean(), 3)}
        for k in k_finals:
            info[f"ari_with_kmeans_k{k}_on_assigned"] = (round(adjusted_rand_score(h[keep], labels_at[k][keep]), 3)
                                                         if keep.any() else None)
    return d_first, info, k_finals


def _outputs(d, X, Z, Z2, counts, vocab, lab, k_final, out: Path) -> pd.DataFrame:
    n = len(d)
    w = ctfidf(counts, lab, k_final)
    tops25 = top_terms(w, vocab, 25)
    tops = [t[:15] for t in tops25]
    d = d.assign(topic=lab, x=Z2[:, 0], y=Z2[:, 1])
    sizes = np.bincount(lab, minlength=k_final)
    topics = pd.DataFrame({"topic": range(k_final), "size": sizes, "share": np.round(sizes / n, 4),
                           "top_terms": [", ".join(t) for t in tops]})
    for col in ("kind", "year"):
        top = d.groupby("topic")[col].agg(lambda s: s.value_counts(normalize=True).head(2).round(2).to_dict())
        topics[f"main_{col}"] = topics["topic"].map(lambda t: "; ".join(f"{a} {b:.0%}" for a, b in top.get(t, {}).items()))
    cent = np.vstack([X[lab == t].mean(axis=0) if (lab == t).any() else np.zeros(X.shape[1]) for t in range(k_final)])
    cent /= np.maximum(np.linalg.norm(cent, axis=1, keepdims=True), 1e-9)
    sim = cent @ cent.T
    np.fill_diagonal(sim, np.nan)
    topics["closest_topic"] = [f"{int(np.nanargmax(r))} ({np.nanmax(r):.2f})" for r in sim]
    topics.to_csv(out / "topics.csv", index=False, encoding="utf-8-sig")
    vi = {v: i for i, v in enumerate(vocab)}
    pd.DataFrame([{"topic": t, "rank": r, "term": term, "weight": round(float(w[t, vi[term]]), 5)}
                  for t, terms in enumerate(tops25) for r, term in enumerate(terms, 1)]).to_csv(
        out / "topic_terms_top25.csv", index=False, encoding="utf-8-sig")
    shared = _shared_terms(tops25)
    shared.to_csv(out / "shared_terms.csv", index=False, encoding="utf-8-sig")
    _plot_wordclouds(w, vocab, tops25, out / "wordclouds.png")
    _plot_shared(shared, len(tops25), out / "shared_terms.png")
    _plot_similarity(sim, tops, out / "topic_similarity.png")

    ex = []
    for t in range(k_final):
        idx = np.flatnonzero(lab == t)
        if not len(idx):
            continue
        c = Z[idx].mean(axis=0)
        near = idx[np.argsort(((Z[idx] - c) ** 2).sum(axis=1))[:10]]
        for r, i in enumerate(near, 1):
            row = d.iloc[i]
            ex.append({"topic": t, "rank": r, "id": row["id"], "kind": row["kind"], "year": row["year"],
                       "text": row["clean"][:SNIPPET] + ("..." if len(row["clean"]) > SNIPPET else "")})
    pd.DataFrame(ex).to_csv(out / "examples.csv", index=False, encoding="utf-8-sig")

    g = d.groupby(["kind", "year", "topic"]).size().rename("n").reset_index()
    g["share"] = (g["n"] / g.groupby(["kind", "year"])["n"].transform("sum")).round(4)
    g.to_csv(out / "shares.csv", index=False)
    _plot_umap(d, tops, out / "umap.png")
    _plot_shares(d, topics, out / "shares.png")

    codebook = topics[["topic", "size", "share", "top_terms", "closest_topic"]].assign(
        topic_name="", description="", political="", political_subtype="", include_when="", exclude_when="", notes="")
    codebook.to_csv(out / "codebook_draft.csv", index=False, encoding="utf-8-sig")
    return d


def _shared_terms(tops25: list[list[str]], min_topics: int = 3) -> pd.DataFrame:
    where: dict[str, list[int]] = {}
    for t, terms in enumerate(tops25):
        for term in terms:
            where.setdefault(term, []).append(t)
    rows = [{"term": term, "n_topics": len(ts), "topics": ", ".join(map(str, ts))}
            for term, ts in where.items() if len(ts) >= min_topics]
    return pd.DataFrame(rows, columns=["term", "n_topics", "topics"]).sort_values(["n_topics", "term"],
                                                                                 ascending=[False, True])


# --------------------------------------------------------------------------- figures
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _plot_wordclouds(w, vocab, tops25, path: Path) -> None:
    plt = _plt()
    try:
        from wordcloud import WordCloud
    except ImportError:
        print("  (word clouds skipped: pip install wordcloud)")
        return
    idx = {v: i for i, v in enumerate(vocab)}
    k = len(tops25)
    cols = 5 if k > 16 else 4 if k > 9 else 3
    rows = int(np.ceil(k / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 4.2, rows * 3.0))
    axes = np.array(axes).reshape(-1)
    for t, ax in enumerate(axes):
        ax.axis("off")
        if t >= k or not tops25[t]:
            continue
        freqs = {term: float(w[t, idx[term]]) for term in tops25[t]}
        wc = WordCloud(width=600, height=400, background_color="white", colormap="viridis", prefer_horizontal=0.9,
                       random_state=0).generate_from_frequencies(freqs)
        ax.imshow(wc, interpolation="bilinear")
        ax.set_title(f"Topic {t}", fontsize=10)
    fig.suptitle("Top 25 words per topic (size = c-TF-IDF weight)", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def _plot_shared(shared: pd.DataFrame, k: int, path: Path) -> None:
    if shared.empty:
        return
    plt = _plt()
    terms = shared["term"].tolist()[:40]
    fig, ax = plt.subplots(figsize=(0.45 * k + 3, 0.28 * len(terms) + 1.5))
    for i, term in enumerate(terms):
        ts = [int(x) for x in shared.loc[shared["term"] == term, "topics"].iloc[0].split(", ")]
        ax.scatter(ts, [i] * len(ts), s=30, color="#2b6cb0")
    ax.set_yticks(range(len(terms)), terms, fontsize=8)
    ax.set_xticks(range(k))
    ax.set_xlim(-0.5, k - 0.5)
    ax.invert_yaxis()
    ax.set_xlabel("topic")
    ax.set_title("Words in the top 25 of three or more topics", fontsize=10)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _plot_similarity(sim, tops, path: Path) -> None:
    plt = _plt()
    k = len(tops)
    labels = [f"{t}: {', '.join(tops[t][:3])}" for t in range(k)]
    fig, ax = plt.subplots(figsize=(0.5 * k + 5, 0.4 * k + 2))
    im = ax.imshow(np.nan_to_num(sim, nan=1.0), cmap="Blues", vmin=np.nanmin(sim), vmax=np.nanmax(sim))
    ax.set_yticks(range(k), labels, fontsize=7)
    ax.set_xticks(range(k), range(k), fontsize=7)
    for (i, j), v in np.ndenumerate(sim):
        if not np.isnan(v):
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=5.5,
                    color="white" if v > np.nanpercentile(sim, 85) else "black")
    fig.colorbar(im, ax=ax, fraction=0.03, label="cosine similarity of topic centres")
    ax.set_title("How similar the topics are (high = candidates to merge)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _plot_sweep(s: pd.DataFrame, k_finals: list[int], path: Path) -> None:
    plt = _plt()
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.2))
    for ax, col, title in zip(axes, ["silhouette", "coherence_npmi", "diversity", "stability_ari"],
                              ["Silhouette (UMAP space)", "Coherence (NPMI)", "Diversity", "Stability (ARI across seeds)"]):
        ax.plot(s["k"], s[col], marker="o", color="#2b6cb0")
        for k_final in k_finals:
            ax.axvline(k_final, color="#c05621", linestyle=":", label=f"k = {k_final} (outputs written)")
        ax.set_xticks(s["k"].astype(int).tolist())
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("k (number of topics)")
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=7)
    fig.suptitle("Choosing k", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _plot_umap(d: pd.DataFrame, tops, path: Path) -> None:
    plt = _plt()
    from matplotlib.patheffects import withStroke
    fig, ax = plt.subplots(figsize=(12, 9))
    cmap = plt.get_cmap("tab20")
    for t in range(len(tops)):
        m = d["topic"].to_numpy() == t
        ax.scatter(d["x"][m], d["y"][m], s=4, alpha=0.5, color=cmap(t % 20), edgecolors="none")
        if m.any():
            ax.text(d["x"][m].median(), d["y"][m].median(), f"{t}: {', '.join(tops[t][:2])}", fontsize=7,
                    ha="center", path_effects=[withStroke(linewidth=2.5, foreground="white")])
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"r/ChangeMyView texts by topic (k = {len(tops)})", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _plot_shares(d: pd.DataFrame, topics: pd.DataFrame, path: Path) -> None:
    plt = _plt()
    g = d.assign(col=d["kind"].str[:4] + " " + d["year"].astype(str)).groupby(["col", "topic"]).size().unstack(fill_value=0)
    share = g.div(g.sum(axis=1), axis=0).T
    labels = [f"{t}: {', '.join(topics.loc[t, 'top_terms'].split(', ')[:3])}" for t in share.index]
    fig, ax = plt.subplots(figsize=(0.7 * share.shape[1] + 5, 0.32 * share.shape[0] + 1.5))
    im = ax.imshow(share.to_numpy(), aspect="auto", cmap="Blues")
    ax.set_yticks(range(len(labels)), labels, fontsize=7)
    ax.set_xticks(range(share.shape[1]), share.columns, rotation=45, ha="right", fontsize=7)
    for (i, j), v in np.ndenumerate(share.to_numpy()):
        if v >= 0.02:
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=5.5, color="white" if v > 0.15 else "black")
    fig.colorbar(im, ax=ax, fraction=0.03, label="share of the column's texts")
    ax.set_title("Topic shares by kind and year", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- main
def git_version() -> str:
    try:
        r = subprocess.run(["git", "-C", str(REPO), "describe", "--always", "--dirty"], capture_output=True, text=True,
                           timeout=10)
        return r.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


SHAREABLE = ["k_sweep.csv", "k_sweep.png", "hdbscan_check.csv", "run_info.json", "k*/topics.csv",
             "k*/topic_terms_top25.csv", "k*/shared_terms.csv", "k*/shares.csv", "k*/codebook_draft.csv", "k*/*.png"]


def copy_shareable(run_dir: Path, dest: Path) -> None:
    """Text-free outputs only: no sample, examples, doc_topics or embeddings."""
    if dest.exists():
        shutil.rmtree(dest)
    for pattern in SHAREABLE:
        for f in run_dir.glob(pattern):
            target = dest / f.relative_to(run_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["cga", "cmv"], required=True)
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"), help="--source cga: prepped folder")
    ap.add_argument("--cmv-dir", help="--source cmv: reddit-data-pipeline's derived/changemyview folder")
    ap.add_argument("--kinds", nargs="+", choices=["submissions", "comments"], default=["submissions", "comments"],
                    help="--source cmv only (CGA has comments only)")
    ap.add_argument("--years", nargs="+", help="--source cmv: years to include (default: all)")
    ap.add_argument("--per-cell", type=int, default=1500, help="texts per kind x year")
    ap.add_argument("--min-words", type=int, default=20)
    ap.add_argument("--model", default="all-mpnet-base-v2",
                    help="sentence-transformers model; all-MiniLM-L6-v2 is about 5x faster on a CPU; tfidf = test only")
    ap.add_argument("--max-len", type=int, default=256)
    ap.add_argument("--k-sweep", type=int, nargs="+", default=[8, 10, 12, 15, 20, 25])
    ap.add_argument("--k-final", type=int, nargs="+", default=[12, 20], help="write full outputs for each of these k")
    ap.add_argument("--label", help="run label (default: the source and kinds)")
    ap.add_argument("--work-dir", default=str(REPO / "topic_runs"), help="gitignored: runs with text and IDs")
    ap.add_argument("--no-hdbscan", action="store_true")
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--quick", action="store_true", help="small test: 150 per cell, short k sweep")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if args.quick:
        args.per_cell, args.k_sweep, args.k_final = 150, [6, 10], [10]
    missing = [m for m in ("simplemma", "wordcloud", "umap", "sklearn") if importlib.util.find_spec(m) is None]
    if args.source == "cga" and importlib.util.find_spec("pyreadr") is None:
        missing.append("pyreadr")
    if args.model != "tfidf" and importlib.util.find_spec("sentence_transformers") is None:
        missing.append("sentence-transformers")
    if missing:
        sys.exit(f"Missing packages: {', '.join(missing)}. Run: pip install -r requirements-topics.txt")
    kinds = ["comments"] if args.source == "cga" else args.kinds
    label = args.label or f"{args.source}_{'_'.join(kinds)}" + ("_quick" if args.quick else "") + \
        ("_tfidf_test" if args.model == "tfidf" else "")

    started = datetime.now()
    print(f"Loading {args.source} texts ({', '.join(kinds)}) ...")
    if args.source == "cga":
        d, stats = load_cga(Path(args.prepped), args.min_words, args.per_cell, args.seed)
    else:
        if not args.cmv_dir:
            sys.exit("--source cmv needs --cmv-dir (reddit-data-pipeline's derived/changemyview folder)")
        d, stats = load_cmv(Path(args.cmv_dir), kinds, set(args.years) if args.years else None, args.min_words,
                            args.per_cell, args.seed)
    cells = d.groupby(["kind", "year"]).size().unstack(fill_value=0)
    print(f"  {stats}\n  texts per kind and year:\n{cells.to_string()}")

    work = Path(args.work_dir)
    run_dir, n = work / "runs" / f"{started:%Y%m%d_%H%M%S}_{label}", 2
    while run_dir.exists():
        run_dir, n = work / "runs" / f"{started:%Y%m%d_%H%M%S}_{label}_{n}", n + 1
    run_dir.mkdir(parents=True)
    save_sample(d, run_dir / "sample", {"label": label, "source": args.source, "seed": args.seed,
                                         "per_cell": args.per_cell, "min_words": args.min_words, "counts": stats})

    X = embed(d, args.model, work / "embeddings" / args.source, args.batch, args.max_len)
    docs, check, k_finals = fit(d.reset_index(drop=True), X, args.k_sweep, args.k_final, args.seed, run_dir,
                                not args.no_hdbscan)
    if check:
        pd.DataFrame([check]).to_csv(run_dir / "hdbscan_check.csv", index=False)
    topic_cols = [c for c in docs.columns if c.startswith("topic_k")]
    docs[["id", "kind", "year", "month", "words", *topic_cols, "x", "y"]].to_parquet(run_dir / "doc_topics.parquet",
                                                                                   index=False)
    (run_dir / "run_info.json").write_text(json.dumps({
        "run_id": run_dir.name, "label": label, "started": started.isoformat(timespec="seconds"),
        "finished": datetime.now().isoformat(timespec="seconds"), "command": sys.argv, "code_version": git_version(),
        "embedding_model": args.model, "settings": vars(args), "k_final_written": k_finals, "counts": stats,
        "cells": {f"{k}|{y}": int(v) for (k, y), v in d.groupby(["kind", "year"]).size().items()},
        "stopwords_added": EXTRA_STOPWORDS}, indent=2, default=str))

    latest = work / "latest" / label
    if latest.exists():
        shutil.rmtree(latest)
    shutil.copytree(run_dir, latest)
    shared = REPO / "descriptive_results" / "topics_bertopic" / label
    copy_shareable(run_dir, shared)
    print(f"\nDone in {(datetime.now() - started).seconds / 60:.1f} min -> {run_dir}\n"
          f"Text-free outputs copied to {shared}.\n"
          f"Start with k_sweep.png, then each k<k>/topics.csv, wordclouds.png and examples.csv (in {run_dir}).")


if __name__ == "__main__":
    main()
