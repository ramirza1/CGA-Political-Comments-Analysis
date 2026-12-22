"""9b_keyword_topics.py: tag comments and threads with keyword topics (config/topics/topic_keywords_v1.csv).

The dictionary turns the inductive BERTopic topics into keyword topics: 29 topics, each in one category of
docs/topic_categories_v1.md (dictionary notes: docs/keyword_topics_v1.md). A text can carry several topics.

Matching, on 5c's cleaned text (quoted lines, links and markup removed), lower-cased, whole words only:
  - a topic is tagged if any of its `strong` terms appears, or at least two different `weak` terms do;
  - weak terms are words that are ambiguous alone (vote, party, race, black, game, god) or that double as insults
    (racist, nazi, sexist), so that a topic is not tagged on an insult alone;
  - a topic's `ignore` phrases are blanked out before its terms are matched ("dating back", "bad actors");
  - a topic with a `fold_into` row is dropped from texts that also carry the topic named there, unless one of its
    `keep` terms appears (extremism folds into Israel-Palestine, except domestic extremism).

Units:
  - r/CMV (--cmv-dir): every human, readable comment in the window, and every thread (title and post text).
  - CGA: every comment (text_own), and every thread with a post ID (the post's title and text from the archive
    when --cmv-dir is given, otherwise the title from the URL slug).

Writes:
  measures/local/cmv_comment_topics.parquet      id, words, topic bits (local only)
  measures/local/cmv_thread_topics.parquet       thread_id, topic bits (local only)
  measures/local/check_keyword_precision_wave_2.csv   10 random tagged comments for each topic in CHECK_TOPICS, with
                                                      the terms matched and the thread title (text)
  measures/local/check_keyword_missed_wave_2.csv      100 random comments of 20+ words that carry no topic, with the
                                                      thread title: which topics or keywords are missing? (text)
  An existing check file is never overwritten, since it may hold hand codes.
  measures/topics_keywords_cga_comments_v1.csv   comment_id, topics (IDs only; committed)
  measures/topics_keywords_cga_threads_v1.csv    post_id, topics (IDs only; committed)
  measures/local/topic_bits.json                 which bit is which topic, and the dictionary's hash

Usage (from the repo root):
  python scripts/9b_keyword_topics.py --cmv-dir C:/Users/rmirza/Documents/RedditArchive/derived/changemyview
  python scripts/9b_keyword_topics.py --skip-cmv          # CGA only (no archive needed)
Needs: pandas, pyarrow, pyreadr, tqdm. The r/CMV pass cleans and matches several million comments: expect
around half an hour.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
KEYWORDS = REPO / "config" / "topics" / "topic_keywords_v1.csv"
GONE = {"[removed]", "[deleted]", ""}
BOT_AUTHORS = ["AutoModerator", "DeltaBot", "CMVModBot"]
# Precision check: topics at 70% or below in wave 1, plus those new or redefined in v1. --precision-topics overrides.
CHECK_TOPICS = ["lgbtq", "islam", "economy", "nations", "policing", "entertainment", "extremism", "health", "climate",
                "education", "transport", "israel_palestine", "conflicts", "local_politics", "regulation"]
TITLE_PREFIX_RE = re.compile(r"^\s*(?:cmv|change my view)\s*[:\-]\s*", re.IGNORECASE)


def load_5c():
    """5c's text cleaning, so keyword topics see the same text as the topic model."""
    spec = importlib.util.spec_from_file_location("topics5c", REPO / "scripts" / "5c_topics_bertopic.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["topics5c"] = mod
    spec.loader.exec_module(mod)
    return mod


TIERS = {"strong", "weak", "ignore", "fold_into", "keep"}


class Matcher:
    def __init__(self, path: Path):
        kw = pd.read_csv(path, dtype=str, keep_default_na=False)
        if set(kw["tier"]) - TIERS:
            raise SystemExit(f"Unknown tiers in {path}: {sorted(set(kw['tier']) - TIERS)}")
        self.hash = hashlib.md5(path.read_bytes()).hexdigest()[:10]
        self.info = kw.drop_duplicates("topic_id")[["topic_id", "topic", "category", "category_rank"]].reset_index(drop=True)
        if len(self.info) > 31:
            raise SystemExit("At most 31 topics fit in the topic bits.")
        self.topics = self.info["topic_id"].tolist()
        self.strong, self.weak, self.ignore, self.keep, self.weak_terms, self.all_terms = [], [], [], [], [], []
        self.folds = []  # (topic, topic it folds into), as positions
        for i, t in enumerate(self.topics):
            g = {k: kw.loc[(kw.topic_id == t) & (kw.tier == k), "term"].tolist() for k in TIERS}
            for name in ("strong", "weak", "ignore", "keep"):
                getattr(self, name).append(r"\b(?:" + "|".join(g[name]) + r")\b" if g[name] else None)
            self.weak_terms.append([re.compile(r"\b(?:" + x + r")\b") for x in g["weak"]])
            self.all_terms.append([(x, k, re.compile(r"\b(?:" + x + r")\b")) for k in ("strong", "weak") for x in g[k]])
            self.folds += [(i, self.topics.index(x)) for x in g["fold_into"]]

    def bits(self, texts: list[str]) -> np.ndarray:
        """texts: cleaned, lower-cased. Returns one int per text, bit i set if topic i is tagged."""
        full = pa.array(texts, pa.string())
        out = np.zeros(len(texts), dtype=np.int64)
        for i in range(len(self.topics)):
            arr = pc.replace_substring_regex(full, self.ignore[i], " ") if self.ignore[i] else full
            hit = (pc.match_substring_regex(arr, self.strong[i]).to_numpy(zero_copy_only=False).copy()
                   if self.strong[i] else np.zeros(len(texts), bool))
            if self.weak[i]:
                cnt = pc.count_substring_regex(arr, self.weak[i]).to_numpy(zero_copy_only=False)
                for j in np.flatnonzero(~hit & (cnt >= 2)):
                    x = arr[int(j)].as_py()
                    if sum(1 for r in self.weak_terms[i] if r.search(x)) >= 2:
                        hit[j] = True
            out |= hit.astype(np.int64) << i
        tagged = out.copy()
        for i, into in self.folds:
            drop = (tagged >> i & 1).astype(bool) & (tagged >> into & 1).astype(bool)
            if self.keep[i]:
                drop &= ~pc.match_substring_regex(full, self.keep[i]).to_numpy(zero_copy_only=False)
            out[drop] &= ~(np.int64(1) << i)
        return out

    def names(self, b: int) -> str:
        return ";".join(t for i, t in enumerate(self.topics) if b >> i & 1)

    def matched(self, text: str, i: int) -> str:
        if self.ignore[i]:
            text = re.sub(self.ignore[i], " ", text)
        found = []
        for _, tier, r in self.all_terms[i]:
            hit = r.search(text)
            if hit:
                found.append(f"{hit.group(0)} ({tier})")
        return "; ".join(found)


def prep(c5, raw: str) -> str:
    return c5.clean(raw or "").lower()


class Reservoir:
    """Keeps the n rows with the smallest random keys: a uniform random sample of everything offered."""
    def __init__(self, n: int):
        self.n, self.df = n, None

    def offer(self, df: pd.DataFrame) -> None:
        if df.empty:
            return
        self.df = df if self.df is None else pd.concat([self.df, df], ignore_index=True)
        if len(self.df) > self.n:
            self.df = self.df.nsmallest(self.n, "key")


def write_check(df: pd.DataFrame, path: Path) -> None:
    if path.exists():
        print(f"  {path.name} exists and may hold hand codes: not overwritten (move or rename it to draw a new one)")
        return
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"  {len(df)} rows to check -> {path}")


def month_start(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m").replace(tzinfo=timezone.utc)


def next_month(d: datetime) -> datetime:
    return d.replace(year=d.year + (d.month == 12), month=d.month % 12 + 1)


def year_filter(d: ds.Dataset, years: list[int]):
    if "year" not in d.schema.names:
        return ds.scalar(True)
    typ = d.schema.field("year").type
    return ds.field("year").isin(pa.array(years) if pa.types.is_integer(typ) else pa.array([str(y) for y in years]))


# --------------------------------------------------------------------------- r/CMV
def run_cmv(args, m: Matcher, c5, local: Path, rng: np.random.Generator) -> None:
    from tqdm import tqdm
    t0, t1 = month_start(args.start), next_month(month_start(args.end))
    lo, hi = int(t0.timestamp()), int(t1.timestamp())
    cmv = Path(args.cmv_dir)

    d = ds.dataset(cmv / "comments", format="parquet", partitioning="hive")
    flt = year_filter(d, list(range(t0.year, t1.year + 1))) & (ds.field("created_utc") >= lo) & (ds.field("created_utc") < hi)
    total = d.count_rows(filter=flt)
    writer, path = None, local / "cmv_comment_topics.parquet"
    prec = {m.topics.index(x): Reservoir(args.precision_n) for x in args.precision_topics}
    missed = Reservoir(args.recall_n)
    bar = tqdm(total=total, unit="comment", desc="r/CMV comments")
    for b in d.to_batches(columns=["id", "link_id", "author", "distinguished", "body"], filter=flt, batch_size=100_000):
        t = pa.Table.from_batches([b])
        bar.update(t.num_rows)
        keep = pc.and_(pc.invert(pc.equal(pc.fill_null(t["distinguished"], ""), "moderator")),
                       pc.invert(pc.is_in(pc.fill_null(t["author"], ""), value_set=pa.array(BOT_AUTHORS))))
        t = t.filter(keep)
        bodies = t["body"].to_pylist()
        ok = [(x or "").strip() not in GONE for x in bodies]
        ids = [i for i, k in zip(t["id"].to_pylist(), ok) if k]
        links = [(i or "")[3:] for i, k in zip(t["link_id"].to_pylist(), ok) if k]
        texts = [prep(c5, x) for x, k in zip(bodies, ok) if k]
        if not texts:
            continue
        bits = m.bits(texts)
        words = np.array([len(x.split()) for x in texts], dtype=np.int32)
        tab = pa.table({"id": ids, "words": words, "bits": bits})
        if writer is None:
            writer = pq.ParquetWriter(path, tab.schema)
        writer.write_table(tab)
        key = rng.random(len(texts))
        df = pd.DataFrame({"id": ids, "thread_id": links, "text": texts, "bits": bits, "key": key})
        missed.offer(df[(bits == 0) & (words >= args.recall_min_words)].nsmallest(args.recall_n, "key"))
        bb = df["bits"].to_numpy(np.int64)
        for i in prec:
            sub = df[(bb >> i & 1).astype(bool)]
            prec[i].offer(sub.nsmallest(args.precision_n, "key"))
    bar.close()
    if writer is None:
        raise SystemExit("No readable comments in the window: check --cmv-dir, --start and --end.")
    writer.close()
    print(f"  comment topics -> {path}")

    s = ds.dataset(cmv / "submissions", format="parquet", partitioning="hive")
    need = {x for r in [*prec.values(), missed] if r.df is not None for x in r.df["thread_id"]}
    tt = s.to_table(columns=["id", "title"], filter=ds.field("id").isin(pa.array(sorted(need), pa.string()))).to_pandas()
    titles = dict(zip(tt["id"], tt["title"]))
    rows = []
    for i, r in prec.items():
        if r.df is None:
            continue
        for _, x in r.df.iterrows():
            rows.append({"topic_id": m.topics[i], "topic": m.info.loc[i, "topic"], "comment_id": x["id"],
                         "matched_terms": m.matched(x["text"], i), "all_topics": m.names(int(x["bits"])),
                         "thread_title": titles.get(x["thread_id"], ""), "text": x["text"], "fit": "", "note": ""})
    write_check(pd.DataFrame(rows), local / "check_keyword_precision_wave_2.csv")
    if missed.df is not None:
        mc = missed.df.assign(thread_title=missed.df["thread_id"].map(titles).fillna(""), your_topics="",
                              missing_keywords="", note="").rename(columns={"id": "comment_id"})
        write_check(mc[["comment_id", "thread_title", "text", "your_topics", "missing_keywords", "note"]],
                    local / "check_keyword_missed_wave_2.csv")

    s_lo = int((t0 - timedelta(days=60)).timestamp())
    sf = year_filter(s, list(range(t0.year - 1, t1.year + 1))) & (ds.field("created_utc") >= s_lo) & (ds.field("created_utc") < hi)
    st = s.to_table(columns=["id", "title", "selftext"], filter=sf).to_pandas()
    texts = [prep(c5, thread_text(ti, se)) for ti, se in zip(st["title"], st["selftext"])]
    pd.DataFrame({"thread_id": st["id"], "bits": m.bits(texts)}).to_parquet(local / "cmv_thread_topics.parquet", index=False)
    print(f"  {len(st):,} threads -> {local / 'cmv_thread_topics.parquet'}")


def thread_text(title, selftext) -> str:
    t = TITLE_PREFIX_RE.sub("", title or "")
    body = (selftext or "").strip()
    return t + ("\n" + body if body not in GONE else "")


# --------------------------------------------------------------------------- CGA
def run_cga(args, m: Matcher, c5) -> None:
    import pyreadr
    prepped = Path(args.prepped)
    text = pyreadr.read_r(prepped / "comments_text_clean.rds")[None][["comment_id", "text_own"]]
    texts = [prep(c5, x) for x in text["text_own"].fillna("")]
    bits = m.bits(texts)
    out = pd.DataFrame({"comment_id": text["comment_id"], "topics": [m.names(int(b)) for b in bits],
                        "n_topics": [bin(int(b)).count("1") for b in bits],
                        "words": [len(x.split()) for x in texts]})
    meas = REPO / "measures"
    meas.mkdir(exist_ok=True)
    out.to_csv(meas / "topics_keywords_cga_comments_v1.csv", index=False)
    print(f"  {len(out):,} CGA comments -> {meas / 'topics_keywords_cga_comments_v1.csv'}")

    conv = pyreadr.read_r(prepped / "conversations.rds")[None]
    posts = sorted(conv.loc[conv["has_post_id"].astype(bool), "post_id"].dropna().astype(str).unique())
    src = pd.DataFrame({"post_id": posts})
    src["text"], src["text_source"] = "", "none"
    if args.cmv_dir:
        s = ds.dataset(Path(args.cmv_dir) / "submissions", format="parquet", partitioning="hive")
        st = s.to_table(columns=["id", "title", "selftext"], filter=ds.field("id").isin(pa.array(posts, pa.string()))).to_pandas()
        st = st.drop_duplicates("id").set_index("id")
        have = src["post_id"].isin(st.index)
        src.loc[have, "text"] = [thread_text(st.at[p, "title"], st.at[p, "selftext"]) for p in src.loc[have, "post_id"]]
        src.loc[have, "text_source"] = "archive"
    tt = REPO / "prepped_data_anonymized" / "thread_topics.csv"
    if tt.exists():
        slugs = pd.read_csv(tt, usecols=["post_id", "title_text"]).dropna().drop_duplicates("post_id")
        slugs["post_id"] = slugs["post_id"].astype(str)
        slug = src["post_id"].map(slugs.set_index("post_id")["title_text"])
        use = src["text_source"].eq("none") & slug.notna()
        src.loc[use, "text"] = slug[use]
        src.loc[use, "text_source"] = "url_slug"
    tb = m.bits([prep(c5, x) for x in src["text"]])
    src["topics"] = [m.names(int(b)) for b in tb]
    src["n_topics"] = [bin(int(b)).count("1") for b in tb]
    src[["post_id", "topics", "n_topics", "text_source"]].to_csv(meas / "topics_keywords_cga_threads_v1.csv", index=False)
    print(f"  {len(src):,} CGA threads -> {meas / 'topics_keywords_cga_threads_v1.csv'} "
          f"(text from: {src['text_source'].value_counts().to_dict()})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cmv-dir", help="reddit-data-pipeline's derived/changemyview folder")
    ap.add_argument("--start", default="2023-11")
    ap.add_argument("--end", default="2026-10")
    ap.add_argument("--keywords", default=str(KEYWORDS))
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"))
    ap.add_argument("--local", default=str(REPO / "measures" / "local"))
    ap.add_argument("--precision-n", type=int, default=10, help="tagged comments per topic for the precision check")
    ap.add_argument("--recall-n", type=int, default=100, help="untagged comments for the missed-topics check")
    ap.add_argument("--recall-min-words", type=int, default=20, help="shortest comment in the missed-topics check")
    ap.add_argument("--precision-topics", nargs="+", default=CHECK_TOPICS, help="topic_ids for the precision check")
    ap.add_argument("--skip-cmv", action="store_true")
    ap.add_argument("--skip-cga", action="store_true")
    ap.add_argument("--seed", type=int, default=43, help="42 drew wave 1; a new seed avoids re-checking its comments")
    args = ap.parse_args()
    if not args.skip_cmv and not args.cmv_dir:
        raise SystemExit("Give --cmv-dir, or --skip-cmv for CGA only.")

    m = Matcher(Path(args.keywords))
    if set(args.precision_topics) - set(m.topics):
        raise SystemExit(f"Not in the dictionary: {sorted(set(args.precision_topics) - set(m.topics))}")
    c5 = load_5c()
    local = Path(args.local)
    local.mkdir(parents=True, exist_ok=True)
    (local / "topic_bits.json").write_text(json.dumps(
        {"keywords": str(Path(args.keywords).name), "hash": m.hash, "topics": m.topics, "start": args.start,
         "end": args.end}, indent=2), encoding="utf-8")
    print(f"{len(m.topics)} topics from {args.keywords} (hash {m.hash})")
    if not args.skip_cga:
        run_cga(args, m, c5)
    if not args.skip_cmv:
        run_cmv(args, m, c5, local, np.random.default_rng(args.seed))


if __name__ == "__main__":
    main()
