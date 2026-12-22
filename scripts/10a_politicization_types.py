"""10a_politicization_types.py: the type of politicization of every CGA comment (measurement_and_analysis_plan.md, section 2).

Each comment takes the first type that fits:
  partisan       names a US party, a political camp or a national politician (config/topics/partisan_terms_v1.csv)
  elections      elections and institutions: the elections topic, with no side named
  international  nations, Israel-Palestine or other conflicts, with no side in US politics named
  identity       politicized identity (category 2)
  policy         policy contention (category 3)
  cultural       cultural issue (category 4)
  nonpolitical   sport, entertainment, education (category 5): the reference in the tests
  speech         speech and media only (unranked)
  no_topic       no keyword topic; NOT the same as non-political
all_types lists every type that fits, for the robustness check in which a comment can carry several.

Reads 9b's topics (measures/topics_keywords_cga_comments_v1.csv) and the comment text; writes
measures/politicization_types_cga_v1.csv (IDs and types only) and prints counts, never by removal.

Usage (from the repo root, after 9b):  python scripts/10a_politicization_types.py
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pyreadr

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
TYPES = ["partisan", "elections", "international", "identity", "policy", "cultural", "nonpolitical", "speech", "no_topic"]
BY_RANK = {"2": "identity", "3": "policy", "4": "cultural", "5": "nonpolitical", "": "speech"}


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"))
    ap.add_argument("--topics", default=str(REPO / "measures" / "topics_keywords_cga_comments_v1.csv"))
    ap.add_argument("--keywords", default=str(REPO / "config" / "topics" / "topic_keywords_v1.csv"))
    ap.add_argument("--partisan", default=str(REPO / "config" / "topics" / "partisan_terms_v1.csv"))
    ap.add_argument("--out", default=str(REPO / "measures" / "politicization_types_cga_v1.csv"))
    args = ap.parse_args()

    kw = pd.read_csv(args.keywords, dtype=str, keep_default_na=False).drop_duplicates("topic_id")
    of_topic = {t: ("elections" if t == "elections" else "international" if r == "1" else BY_RANK[r])
                for t, r in zip(kw["topic_id"], kw["category_rank"])}
    kw9b = load("kw9b", "9b_keyword_topics.py")
    c5 = kw9b.load_5c()
    text = pyreadr.read_r(Path(args.prepped) / "comments_text_clean.rds")[None][["comment_id", "text_own"]]
    d = text.merge(pd.read_csv(args.topics, dtype=str, keep_default_na=False)[["comment_id", "topics"]],
                   on="comment_id", how="left", validate="one_to_one")
    if d["topics"].isna().any():
        raise SystemExit("Some comments have no row in the topics file: rerun 9b.")
    clean = pd.Series([kw9b.prep(c5, x) for x in d["text_own"].fillna("")])
    pats = pd.read_csv(args.partisan)
    named = {k: clean.str.contains(r"\b(?:" + p + r")(?!\w)", regex=True) for k, p in zip(pats["kind"], pats["pattern"])}
    partisan = pd.concat(named, axis=1).any(axis=1)

    sets = [({"partisan"} if p else set()) | {of_topic[t] for t in s.split(";") if t}
            for s, p in zip(d["topics"], partisan)]
    d["type"] = [next((t for t in TYPES if t in s), "no_topic") for s in sets]
    d["all_types"] = [";".join(t for t in TYPES if t in s) for s in sets]
    d["names"] = [";".join(k for k in named if named[k].iat[i]) for i in range(len(d))]
    d[["comment_id", "type", "all_types", "names"]].to_csv(args.out, index=False)
    print(d["type"].value_counts().reindex(TYPES).to_string())
    print(f"{len(d):,} comments -> {args.out}")


if __name__ == "__main__":
    main()
