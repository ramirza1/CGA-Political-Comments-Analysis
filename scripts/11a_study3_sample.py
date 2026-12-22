"""11a_study3_sample.py: the r/CMV comments that Study 3 scores and models (docs/study3_sample.md).

From 9a's removal table and 9b's topics (r/CMV, Nov 2023 to Oct 2026), readable comments only, March 2024 left out:
  cases      every Rule 2 removal
  thread     for each case, up to --per-case comments that were not removed, from the same thread (within-thread tests)
  baseline   --per-type comments that were not removed, for each type of politicization, spread over quarters
             (partisan vs non-political, which rarely share a thread). `weight` says how many comments each stands for
Controls are comments in 9a's `not_removed` group: those removed for other reasons or deleted by their author are out.
A comment can be drawn for both `thread` and `baseline`; it is scored once.

Writes to measures/local/ (gitignored; Reddit text stays on this computer):
  study3_texts.csv     comment_id, text: input for 8b. No outcome, no type
  study3_parents.csv   comment_id, parent_text: context, for later use
  study3_key.parquet   outcome, type (and all types that fit), sample part, weight, thread, controls. Do not join it to scores before Study 3 is
                       preregistered
and sample sizes, never split by removal, to descriptive_results/study3_sample/latest/.

Usage (from the repo root, after 9a and 9b on the r/CMV archive):
  python scripts/11a_study3_sample.py --cmv-dir C:/Users/rmirza/Documents/RedditArchive/derived/changemyview
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

import results_io

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
GONE = {"[removed]", "[deleted]", ""}


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def partisan_ids(comments, lo: int, hi: int, kw9b, c5, pattern: str) -> set:
    """IDs of comments that name a side. The raw text is searched first (fast); only hits are cleaned and rechecked, so
    that names inside quotes or links do not count."""
    from tqdm import tqdm
    out, rx = set(), re.compile(pattern)
    flt = (ds.field("created_utc") >= lo) & (ds.field("created_utc") < hi)
    bar = tqdm(total=comments.count_rows(filter=flt), unit="comment", desc="partisan terms")
    for b in comments.to_batches(columns=["id", "body"], filter=flt, batch_size=100_000):
        bar.update(b.num_rows)
        body = pc.fill_null(b.column("body"), "")
        hit = pc.match_substring_regex(pc.utf8_lower(body), pattern)
        ids, texts = b.column("id").filter(hit).to_pylist(), body.filter(hit).to_pylist()
        out.update(i for i, x in zip(ids, texts) if rx.search(kw9b.prep(c5, x)))
    bar.close()
    return out


def types_from_bits(bits: np.ndarray, partisan: np.ndarray, topics: list[str], of_topic: dict, order: list[str]) -> np.ndarray:
    out = np.full(len(bits), "no_topic", dtype=object)
    for t in reversed([x for x in order if x not in ("partisan", "no_topic")]):  # the first type in the order wins
        mask = sum(1 << i for i, tp in enumerate(topics) if of_topic[tp] == t)
        out[(bits & mask) > 0] = t
    out[partisan] = "partisan"
    return out


def all_types_from_bits(bits: np.ndarray, partisan: np.ndarray, topics: list[str], of_topic: dict, order: list[str]) -> list[str]:
    """Every type that fits, as in 10a's all_types."""
    masks = {t: sum(1 << i for i, tp in enumerate(topics) if of_topic[tp] == t) for t in order}
    return [";".join(t for t in order if (t == "partisan" and p) or int(b) & masks[t]) for b, p in zip(bits, partisan)]


def fetch(comments, ids: list[str], columns: list[str]) -> pd.DataFrame:
    if not ids:
        return pd.DataFrame(columns=columns)
    parts = []
    for i in range(0, len(ids), 200_000):
        parts.append(comments.to_table(columns=columns, filter=ds.field("id").isin(pa.array(ids[i:i + 200_000], pa.string()))).to_pandas())
    return pd.concat(parts, ignore_index=True).drop_duplicates("id")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cmv-dir", required=True)
    ap.add_argument("--start", default="2023-11")
    ap.add_argument("--end", default="2026-10")
    ap.add_argument("--exclude-months", nargs="*", default=["2024-03"], help="months with gaps in the archive")
    ap.add_argument("--per-case", type=int, default=1)
    ap.add_argument("--per-type", type=int, default=4000)
    ap.add_argument("--local", default=str(REPO / "measures" / "local"))
    ap.add_argument("--label", default="")
    ap.add_argument("--seed", type=int, default=2311)
    args = ap.parse_args()
    local, rng = Path(args.local), np.random.default_rng(args.seed)
    files = {k: local / f"study3_{k}" for k in ("texts.csv", "parents.csv", "key.parquet")}
    there = [f.name for f in files.values() if f.exists()]
    if there:
        raise SystemExit(f"Already drawn, not overwritten: {', '.join(there)}. Move them to draw a new sample.")

    ty10, kw9b = load("ty10a", "10a_politicization_types.py"), load("kw9b", "9b_keyword_topics.py")
    c5 = kw9b.load_5c()
    meta = json.loads((local / "topic_bits.json").read_text(encoding="utf-8"))
    kw_path = REPO / "config" / "topics" / meta["keywords"]
    if results_io.file_hash(kw_path) != meta["hash"]:
        raise SystemExit(f"9b was run with another version of {meta['keywords']}: rerun 9b.")
    kw = pd.read_csv(kw_path, dtype=str, keep_default_na=False).drop_duplicates("topic_id")
    of_topic = {t: ("elections" if t == "elections" else "international" if r == "1" else ty10.BY_RANK[r])
                for t, r in zip(kw["topic_id"], kw["category_rank"])}

    d = pd.read_parquet(local / f"cmv_comments_{args.start}_{args.end}.parquet")
    d["thread_size"] = d.groupby("thread_id")["id"].transform("size")  # all human comments, readable or not
    d = d[d["readable"] & ~d["month"].isin(args.exclude_months) & d["group"].isin(["rule2", "not_removed"])]
    d = d.merge(pd.read_parquet(local / "cmv_comment_topics.parquet"), on="id", how="inner")
    comments = ds.dataset(Path(args.cmv_dir) / "comments", format="parquet", partitioning="hive")
    pats = pd.read_csv(REPO / "config" / "topics" / "partisan_terms_v1.csv")["pattern"]
    names = partisan_ids(comments, int(d["created_utc"].min()), int(d["created_utc"].max()) + 1, kw9b, c5,
                         r"\b(?:" + "|".join(pats) + r")\b")
    d["type"] = types_from_bits(d["bits"].to_numpy(np.int64), d["id"].isin(names).to_numpy(), meta["topics"], of_topic, ty10.TYPES)
    d = d[d["words"] > 0].drop(columns=["readable"]).reset_index(drop=True)
    y, m = d["month"].str[:4], d["month"].str[5:7].astype(int)
    d["quarter"] = y + "Q" + ((m - 1) // 3 + 1).astype(str)
    print(f"{len(d):,} readable comments; {d['group'].eq('rule2').sum():,} Rule 2 removals")

    d["key"] = rng.random(len(d))
    case, ctrl = d["group"].eq("rule2"), d[d["group"].eq("not_removed")]
    # controls from the same threads: as many per thread as it has cases x per-case, or all it has
    need = d[case].groupby("thread_id").size() * args.per_case
    pool = ctrl[ctrl["thread_id"].isin(need.index)].sort_values("key")
    in_thread = pool[pool.groupby("thread_id").cumcount() < pool["thread_id"].map(need)]
    # baseline: the same number per type, shared over quarters in proportion to the type's comments
    base = []
    for t, g in ctrl.groupby("type"):
        share = min(1.0, args.per_type / len(g))
        for _, q in g.groupby("quarter"):
            k = min(len(q), max(1, round(share * len(q))))
            base.append(q.nsmallest(k, "key").assign(weight=len(q) / k))
    base = pd.concat(base)

    s = d[case | d["id"].isin(in_thread["id"]) | d["id"].isin(base["id"])].copy()
    s["all_types"] = all_types_from_bits(s["bits"].to_numpy(np.int64), s["type"].eq("partisan").to_numpy(), meta["topics"], of_topic, ty10.TYPES)
    s["case"] = s["group"].eq("rule2")
    s["in_thread"] = s["id"].isin(in_thread["id"])
    s["in_baseline"] = s["id"].isin(base["id"])
    s["weight"] = s["id"].map(base.set_index("id")["weight"]).where(s["in_baseline"])
    s.loc[s["case"], "weight"] = 1.0

    txt = fetch(comments, s["id"].tolist(), ["id", "parent_id", "body"]).set_index("id")
    s["parent_id"] = s["id"].map(txt["parent_id"])
    s["top_level"] = s["parent_id"].fillna("").str.startswith("t3_")
    subs = ds.dataset(Path(args.cmv_dir) / "submissions", format="parquet", partitioning="hive")
    st = subs.to_table(columns=["id", "created_utc"], filter=ds.field("id").isin(pa.array(s["thread_id"].unique().tolist(), pa.string()))).to_pandas()
    s["thread_age_hours"] = (s["created_utc"] - s["thread_id"].map(st.drop_duplicates("id").set_index("id")["created_utc"])) / 3600
    s = s.sample(frac=1, random_state=args.seed)
    # as in 8a: quoted lines are dropped (they repeat the parent); the rest of the text is left as written
    own = s["id"].map(txt["body"]).fillna("").map(lambda x: c5.QUOTE_RE.sub(" ", x).strip())
    pids = s.loc[~s["top_level"], "parent_id"].dropna().str[3:]
    par = fetch(comments, sorted(set(pids)), ["id", "body"]).set_index("id")["body"]
    pt = pids.map(par).fillna("")
    pd.DataFrame({"comment_id": s["id"], "text": own}).to_csv(files["texts.csv"], index=False)
    pd.DataFrame({"comment_id": s.loc[pids.index, "id"], "parent_text": pt.where(~pt.str.strip().isin(GONE), "")}).to_csv(
        files["parents.csv"], index=False)
    s.rename(columns={"id": "comment_id"}).drop(columns=["key", "group", "bits"]).to_parquet(files["key.parquet"], index=False)

    run = results_io.Run("study3_sample", args.label)
    allc = d["type"].value_counts()
    size = pd.DataFrame({"type": ty10.TYPES})
    size["readable_comments"] = size["type"].map(allc).fillna(0).astype(int)
    size["scored"] = size["type"].map(s["type"].value_counts()).fillna(0).astype(int)
    size["baseline"] = size["type"].map(s[s["in_baseline"]]["type"].value_counts()).fillna(0).astype(int)
    size.to_csv(run.tables / "1_sample_by_type.csv", index=False)
    parts = pd.DataFrame([("cases (Rule 2 removals)", int(s["case"].sum())), ("thread controls", int(s["in_thread"].sum())),
                          ("baseline controls", int(s["in_baseline"].sum())), ("texts to score", len(s)),
                          ("threads", s["thread_id"].nunique()),
                          ("threads with a case and a control", int((s.groupby("thread_id")["case"].any() & s.groupby("thread_id")["in_thread"].any()).sum())),
                          ("replies whose parent text is missing", int(pt.str.strip().isin(GONE).sum()))], columns=["part", "n"])
    parts.to_csv(run.tables / "2_sample_parts.csv", index=False)
    print(parts.to_string(index=False))
    run.finish(inputs={"keywords": kw_path, "partisan_terms": REPO / "config" / "topics" / "partisan_terms_v1.csv"}, seed=args.seed,
               per_case=args.per_case, per_type=args.per_type, excluded_months=args.exclude_months)


if __name__ == "__main__":
    main()
