"""8a_export_cga_texts.py: the CGA texts that the benchmark classifiers score.

Writes one row per comment that Tests 0-2 need:
  - final:  the last comment of each path (the removed one in derailed paths; Test 1)
  - opener: the first comment of each path, a direct reply to the original post (Test 2)
  - parent: the comment each final comment replies to (context and a retaliation control)
A comment with several roles appears once, with every role it has in `roles`.

Text is `text_own` from comments_text_clean.rds: quoted paragraphs removed by
4_descriptives_content.R. All 9,789 pairs are exported; the post-ID analysis
sample (has_post_id) is flagged, not filtered, so the models can subset.

--pilot N also writes measures/pilot_texts_<N>.csv: N final comments (half removed, half on-track, drawn at
random with a fixed seed) for a first run through Zentropi's web interface. Column `removed` is for checking
agreement afterwards only: do not upload it as a label for Zentropi's auto-optimization, which would tune the
policy towards the moderators' decisions, the outcome under study.

Usage (from the repo root):
  python scripts/8a_export_cga_texts.py --prepped prepped_data_anonymized --out measures/cga_texts_v0.csv
Needs: pandas, pyreadr.
"""
import argparse
from pathlib import Path

import pandas as pd
import pyreadr

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"))
    ap.add_argument("--out", default=str(REPO / "measures" / "cga_texts_v0.csv"))
    ap.add_argument("--pilot", type=int, help="also write a balanced pilot sample of N final comments")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    prepped = Path(args.prepped)
    text = pyreadr.read_r(prepped / "comments_text_clean.rds")[None]
    enr = pyreadr.read_r(prepped / "comments_enriched.rds")[None]
    df = text[["comment_id", "conversation_id", "pair_key", "thread_depth", "text_own"]].merge(
        enr[["comment_id", "reply_to", "has_removed_comment", "is_removed_comment", "has_post_id"]],
        on="comment_id", how="left", validate="one_to_one")

    depth_max = df.groupby("conversation_id")["thread_depth"].transform("max")
    finals = df[df["thread_depth"] == depth_max]
    openers = df[df["thread_depth"] == 0]
    if finals["conversation_id"].duplicated().any() or openers["conversation_id"].duplicated().any():
        raise SystemExit("A path has more than one final comment or opener: check thread_depth.")

    roles = pd.concat([
        finals[["comment_id"]].assign(role="final"),
        openers[["comment_id"]].assign(role="opener"),
        finals[["reply_to"]].rename(columns={"reply_to": "comment_id"}).assign(role="parent"),
    ]).dropna(subset=["comment_id"])
    roles = roles.groupby("comment_id")["role"].apply(lambda r: ";".join(sorted(set(r)))).rename("roles")

    out = df.merge(roles, left_on="comment_id", right_index=True, how="inner")
    out = out[["comment_id", "conversation_id", "pair_key", "roles", "thread_depth",
               "has_removed_comment", "is_removed_comment", "has_post_id", "text_own"]]
    out = out.rename(columns={"text_own": "text"})
    out["text"] = out["text"].fillna("")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)

    if args.pilot:
        fin = out[out["roles"].str.contains("final") & out["has_post_id"].astype(bool) & (out["text"].str.strip() != "")]
        half_n = args.pilot // 2
        pilot = pd.concat([g.sample(n=min(half_n, len(g)), random_state=args.seed)
                           for _, g in fin.groupby("is_removed_comment")]).sample(frac=1, random_state=args.seed)
        pilot = pilot.assign(removed=pilot["is_removed_comment"].astype(int))[["comment_id", "text", "removed"]]
        pilot_path = Path(args.out).parent / f"pilot_texts_{args.pilot}.csv"
        pilot.to_csv(pilot_path, index=False)
        print(f"pilot: {len(pilot):,} final comments ({pilot['removed'].sum():,} removed) -> {pilot_path}")

    n_conv = df["conversation_id"].nunique()
    print(f"{len(out):,} texts written to {args.out} (from {n_conv:,} paths)")
    for r in ["final", "opener", "parent"]:
        print(f"  {r}: {out['roles'].str.contains(r).sum():,}")
    print(f"  empty after quote removal: {(out['text'].str.strip() == '').sum():,}")


if __name__ == "__main__":
    main()
