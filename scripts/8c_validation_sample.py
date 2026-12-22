"""8c_validation_sample.py: 200 CGA final comments to rate by hand, blind to removal, topic and model scores.

Purpose: check whether an incivility classifier (Detoxify, CoPE) agrees with human ratings equally well on
political and non-political comments, before its scores are used in Tests 0 and 1. Guide: docs/validation_cga.md.

Design: 4 cells of 50 (removed / not removed x political / not political), from the last comment of each path.
  political      25 with an overtly political topic (rank 1), 25 with politicized identity or policy topics
                 (ranks 2-3) and no overt one
  not political  25 with only cultural or non-political topics (ranks 4-5), 25 with no topic
Topics are the keyword topics (9b's matcher, topic_keywords_v1.csv), used only to draw the sample. Texts whose only
topic outside ranks 4-5 is speech and media are left out: that category is unranked. Every group of 25 has the same
mix of lengths (5-19, 20-59, 60-149, 150+ words), so political content is not mixed up with length. At most one
comment per pair.

Writes to measures/local/ (gitignored). Existing files are never overwritten, since they may hold ratings:
  validation_cga_pass1_alone.csv         comment only, random order; fill civility_rating
  validation_cga_pass2_with_parent.csv   the same comments with the comment replied to, in a new order
  validation_cga_texts.csv               comment_id and text, the input for 8b and for Zentropi
  validation_cga_key.csv                 removed, political, group, length, weight. DO NOT OPEN before both passes

Usage (from the repo root):
  python scripts/8c_validation_sample.py
Needs: pandas, pyarrow, pyreadr, tqdm (as 9b).
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
BANDS = [("5-19", 5, 19, 5), ("20-59", 20, 59, 9), ("60-149", 60, 149, 8), ("150+", 150, 10**9, 3)]  # texts per group
GONE = {"[removed]", "[deleted]", ""}


def load_9b():
    spec = importlib.util.spec_from_file_location("kw9b", REPO / "scripts" / "9b_keyword_topics.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["kw9b"] = mod
    spec.loader.exec_module(mod)
    return mod


def group_of(ranks: list[float]) -> str | None:
    """ranks: category rank of each topic a text carries (nan = speech and media, unranked)."""
    if 1 in ranks:
        return "overt"
    if 2 in ranks or 3 in ranks:
        return "politicized"
    if any(np.isnan(r) for r in ranks):
        return None
    return "other_topic" if ranks else "no_topic"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"))
    ap.add_argument("--local", default=str(REPO / "measures" / "local"))
    ap.add_argument("--seed", type=int, default=2212)
    args = ap.parse_args()
    local = Path(args.local)
    local.mkdir(parents=True, exist_ok=True)
    files = {k: local / f"validation_cga_{k}.csv" for k in ("pass1_alone", "pass2_with_parent", "texts", "key")}
    there = [f.name for f in files.values() if f.exists()]
    if there:
        raise SystemExit(f"Already drawn, not overwritten: {', '.join(there)}")

    prepped = Path(args.prepped)
    text = pyreadr.read_r(prepped / "comments_text_clean.rds")[None][
        ["comment_id", "conversation_id", "pair_key", "thread_depth", "text_own"]]
    enr = pyreadr.read_r(prepped / "comments_enriched.rds")[None][["comment_id", "reply_to", "is_removed_comment"]]
    df = text.merge(enr, on="comment_id", validate="one_to_one")
    df["text_own"] = df["text_own"].fillna("").str.strip()
    fin = df[df["thread_depth"] == df.groupby("conversation_id")["thread_depth"].transform("max")].copy()
    fin["parent_text"] = fin["reply_to"].map(dict(zip(df["comment_id"], df["text_own"]))).fillna("")

    kw = load_9b()
    m, c5 = kw.Matcher(kw.KEYWORDS), kw.load_5c()
    clean = [kw.prep(c5, x) for x in fin["text_own"]]
    rank = pd.to_numeric(m.info["category_rank"], errors="coerce").tolist()
    bits = m.bits(clean)
    fin["topics"] = [m.names(int(b)) for b in bits]
    fin["group"] = [group_of([rank[i] for i in range(len(rank)) if int(b) >> i & 1]) for b in bits]
    fin["words"] = [len(x.split()) for x in clean]
    fin["band"] = None
    for name, lo, hi, _ in BANDS:
        fin.loc[fin["words"].between(lo, hi), "band"] = name
    fin["removed"] = fin["is_removed_comment"].astype(bool).astype(int)
    pool = fin[fin["group"].notna() & fin["band"].notna() & ~fin["parent_text"].isin(GONE) & ~fin["text_own"].isin(GONE)]

    # fill the scarcest strata first; one comment per pair
    want = {name: n for name, _, _, n in BANDS}
    strata = sorted(pool.groupby(["removed", "group", "band"]), key=lambda x: len(x[1]) / want[x[0][2]])
    used, parts = set(), []
    for j, ((rem, grp, band), g) in enumerate(strata):
        free = g[~g["pair_key"].isin(used)]
        if len(free) < want[band]:
            raise SystemExit(f"Too few comments: removed={rem}, {grp}, {band} words ({len(free)} of {want[band]})")
        s = free.sample(n=want[band], random_state=args.seed + j).assign(weight=round(len(g) / want[band], 2))
        used |= set(s["pair_key"])
        parts.append(s)
    s = pd.concat(parts)
    s["political"] = s["group"].isin(["overt", "politicized"]).astype(int)

    p1 = s.sample(frac=1, random_state=args.seed)
    p2 = s.sample(frac=1, random_state=args.seed + 999)
    out = {
        "pass1_alone": p1.assign(text=p1["text_own"], civility_rating="", note="")[
            ["comment_id", "text", "civility_rating", "note"]],
        "pass2_with_parent": p2.assign(text=p2["text_own"], civility_rating="", note="")[
            ["comment_id", "parent_text", "text", "civility_rating", "note"]],
        "texts": p1.assign(text=p1["text_own"])[["comment_id", "text"]],
        "key": p1[["comment_id", "pair_key", "removed", "political", "group", "band", "words", "topics", "weight"]],
    }
    for k, d in out.items():
        d.to_csv(files[k], index=False, encoding="utf-8" if k == "texts" else "utf-8-sig")
    print(f"{len(s)} comments from {s['pair_key'].nunique()} pairs")
    print(pd.crosstab(s["group"], s["removed"]).rename(columns={0: "not removed", 1: "removed"}).to_string())
    print(f"Files -> {local}\nRate pass 1 before opening pass 2, and both before opening the key or any model scores.")


if __name__ == "__main__":
    main()
