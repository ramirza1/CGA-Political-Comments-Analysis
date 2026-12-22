"""9a_cmv_removal_table.py: one row per r/CMV comment in the study window, with how (if at all) it was removed.

Study 3 window: Nov 2023 to Oct 2026, the months in which Arctic Shift's _meta removal flags exist.

Removal groups (one per comment, in this order of precedence):
  rule2           a moderator's reply to the comment mentions Rule 2 ("rule 2" / "rule ii"); the notice may come
                  up to 31 days after the window ends
  other_removed   _meta says removed (by moderators or by Reddit), with no Rule 2 notice
  deleted         _meta says the author deleted it later
  not_removed     everything else
Bots and moderators (AutoModerator, DeltaBot, CMVModBot, anything distinguished as moderator) are left out.
`readable` says whether the comment's text survived in the archive (not "[removed]" / "[deleted]").

Writes:
  measures/local/cmv_comments_<start>_<end>.parquet   IDs, thread, month, group, readable (no text; local only)
  measures/local/check_rule2_notices_wave_2.csv       100 random Rule 2 removals whose text is readable, with the
                                                       notice, for a hand check (text, usernames replaced by [user];
                                                       local only). Never overwritten: it may hold hand codes.
  descriptive_results/cmv_removals/latest/5_monthly_counts.csv  (and runs/<id>/; see results_io.py)

Usage (from the repo root):
  python scripts/9a_cmv_removal_table.py --cmv-dir C:/Users/rmirza/Documents/RedditArchive/derived/changemyview
Needs: pandas, pyarrow. Reads the archive in batches, so memory stays small; expect several minutes.
"""
from __future__ import annotations

import argparse
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

import results_io

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
BOT_AUTHORS = ["AutoModerator", "DeltaBot", "CMVModBot"]
GONE = ["[removed]", "[deleted]", ""]
RULE2_RE = r"\brule\s*(?:2|ii)\b"
LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")  # notice links can carry the username in their address
USER_RE = re.compile(r"(?<!\w)/?u(?:ser)?/(?:[A-Za-z0-9_-]|\\[_-])+", re.IGNORECASE)
COLS = ["id", "link_id", "parent_id", "created_utc", "author", "distinguished", "meta_removal_type", "body"]


def month_start(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m").replace(tzinfo=timezone.utc)


def next_month(d: datetime) -> datetime:
    return d.replace(year=d.year + (d.month == 12), month=d.month % 12 + 1)


def strip_users(text: str, author: str = "") -> str:
    """Replace u/name mentions, and the comment author's name on its own, with [user]."""
    t = USER_RE.sub("[user]", text or "")
    if author and author not in GONE:
        name = re.escape(author).replace("_", r"\\?_")
        t = re.sub(rf"(?<![\w-]){name}(?![\w-])", "[user]", t, flags=re.IGNORECASE)
    return t


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cmv-dir", required=True, help="reddit-data-pipeline's derived/changemyview folder")
    ap.add_argument("--start", default="2023-11", help="first month (YYYY-MM)")
    ap.add_argument("--end", default="2026-10", help="last month (YYYY-MM), inclusive")
    ap.add_argument("--local", default=str(REPO / "measures" / "local"), help="gitignored output folder")
    ap.add_argument("--label", default="", help="short label for this run's results folder")
    ap.add_argument("--notice-sample", type=int, default=100)
    ap.add_argument("--seed", type=int, default=43, help="42 drew wave 1; a new seed avoids re-checking its comments")
    args = ap.parse_args()

    t0, t1 = month_start(args.start), next_month(month_start(args.end))
    t_notice = t1 + timedelta(days=31)
    lo, hi, hi_n = int(t0.timestamp()), int(t1.timestamp()), int(t_notice.timestamp())
    local = Path(args.local)
    local.mkdir(parents=True, exist_ok=True)

    d = ds.dataset(Path(args.cmv_dir) / "comments", format="parquet", partitioning="hive")
    years = [str(y) for y in range(t0.year, t_notice.year + 1)]
    year_field = d.schema.field("year").type if "year" in d.schema.names else None
    yr = pa.array([int(y) for y in years]) if year_field is not None and pa.types.is_integer(year_field) else pa.array(years)
    flt = (ds.field("year").isin(yr) if year_field is not None else ds.scalar(True)) & \
          (ds.field("created_utc") >= lo) & (ds.field("created_utc") < hi_n)

    parts, notices = [], []
    seen = 0
    for b in d.to_batches(columns=COLS, filter=flt, batch_size=250_000):
        t = pa.Table.from_batches([b])
        seen += t.num_rows
        dist = pc.fill_null(t["distinguished"], "")
        author = pc.fill_null(t["author"], "")
        body = pc.fill_null(t["body"], "")
        is_mod = pc.equal(dist, "moderator")
        # notices: moderator comments that mention Rule 2 and reply to a comment
        hit = pc.and_(is_mod, pc.match_substring_regex(pc.utf8_lower(body), RULE2_RE))
        par = pc.fill_null(t["parent_id"], "")
        hit = pc.and_(hit, pc.starts_with(par, "t1_"))
        if pc.any(hit).as_py():
            n = t.filter(hit)
            notices.append(pd.DataFrame({"notice_id": n["id"].to_pylist(),
                                         "comment_id": [p[3:] for p in n["parent_id"].to_pylist()],
                                         "notice_utc": n["created_utc"].to_pylist(),
                                         "notice_text": n["body"].to_pylist()}))
        # human comments inside the window
        keep = pc.and_(pc.invert(is_mod), pc.invert(pc.is_in(author, value_set=pa.array(BOT_AUTHORS))))
        keep = pc.and_(keep, pc.less(t["created_utc"], hi))
        h = t.filter(keep)
        if h.num_rows:
            parts.append(pd.DataFrame({
                "id": h["id"].to_pylist(),
                "thread_id": [x[3:] if x else None for x in h["link_id"].to_pylist()],
                "created_utc": h["created_utc"].to_numpy(zero_copy_only=False),
                "meta_removal_type": h["meta_removal_type"].to_pylist(),
                "readable": pc.invert(pc.is_in(pc.utf8_trim_whitespace(pc.fill_null(h["body"], "")),
                                               value_set=pa.array(GONE))).to_numpy(zero_copy_only=False),
            }))
        print(f"\r  read {seen / 1e6:6.2f}M rows", end="", flush=True)
    print()
    if not parts:
        raise SystemExit("No comments found in the window: check --cmv-dir, --start and --end.")

    c = pd.concat(parts, ignore_index=True)
    nt = pd.concat(notices, ignore_index=True) if notices else pd.DataFrame(
        columns=["notice_id", "comment_id", "notice_utc", "notice_text"])
    r2 = set(nt["comment_id"])
    mrt = c["meta_removal_type"].fillna("")
    c["group"] = np.select(
        [c["id"].isin(r2), mrt.str.startswith("removed"), mrt.eq("deleted")],
        ["rule2", "other_removed", "deleted"], default="not_removed")
    c["month"] = pd.to_datetime(c["created_utc"], unit="s", utc=True).dt.strftime("%Y-%m")
    c = c.drop(columns=["meta_removal_type"]).drop_duplicates("id")
    out = local / f"cmv_comments_{args.start}_{args.end}.parquet"
    c.to_parquet(out, index=False)

    # monthly counts
    g = c.groupby(["month", "group"]).size().unstack(fill_value=0)
    gr = c[c["readable"]].groupby(["month", "group"]).size().unstack(fill_value=0)
    m = pd.DataFrame({"comments": c.groupby("month").size()})
    for col in ["rule2", "other_removed", "deleted", "not_removed"]:
        m[col] = g.get(col, 0)
        if col in ("rule2", "other_removed"):
            m[f"{col}_readable"] = gr.get(col, 0)
    nt["month"] = pd.to_datetime(nt["notice_utc"], unit="s", utc=True).dt.strftime("%Y-%m")
    m["rule2_notices"] = nt.groupby("month").size().reindex(m.index, fill_value=0)
    m["notices_pointing_outside_window"] = (~nt.drop_duplicates("comment_id")["comment_id"].isin(c["id"])).groupby(
        nt.drop_duplicates("comment_id")["month"]).sum().reindex(m.index, fill_value=0)
    m["rule2_rate"] = (m["rule2"] / m["comments"]).round(4)
    m = m.reset_index()
    tot = m.drop(columns=["month", "rule2_rate"]).sum()
    m = pd.concat([m, pd.DataFrame([{"month": "all", **tot, "rule2_rate": round(tot["rule2"] / tot["comments"], 4)}])])
    run = results_io.Run("cmv_removals", args.label)
    m.to_csv(run.tables / "5_monthly_counts.csv", index=False)

    # notice check sample: one notice per removed comment, readable comments only
    check = local / "check_rule2_notices_wave_2.csv"
    r2c = c[c["group"].eq("rule2")]
    ok = set(r2c.loc[r2c["readable"], "id"])
    print(f"Notice check: {len(r2c) - len(ok):,} of {len(r2c):,} Rule 2 removals have no readable text and are left out")
    if check.exists():
        print(f"  {check.name} exists and may hold hand codes: not overwritten (move or rename it to draw a new one)")
    elif ok:
        pool = nt[nt["comment_id"].isin(ok)].drop_duplicates("comment_id")
        s = pool.sample(n=min(args.notice_sample, len(pool)), random_state=args.seed)
        ids = pa.array(sorted(s["comment_id"]), pa.string())
        found = d.to_table(columns=["id", "author", "body"], filter=ds.field("id").isin(ids)).to_pandas().drop_duplicates("id")
        s = s.merge(found.rename(columns={"id": "comment_id"}), on="comment_id", how="left")
        s["notice_text"] = [strip_users(LINK_RE.sub(r"\1", n), a) for n, a in zip(s["notice_text"], s["author"])]
        s["comment_text"] = [strip_users(b, a) for b, a in zip(s["body"], s["author"])]
        for col in ["is_rule2_removal", "should_be_removed", "civility_rating", "note"]:
            s[col] = ""
        s[["notice_id", "comment_id", "notice_text", "comment_text", "is_rule2_removal", "should_be_removed",
           "civility_rating", "note"]].to_csv(check, index=False, encoding="utf-8-sig")
        print(f"  {len(s)} rows to check -> {check}")

    print(f"{len(c):,} human comments in {args.start} to {args.end} -> {out}")
    print(c["group"].value_counts().to_string())
    print(f"readable: {c['readable'].mean():.1%} of all; {c.loc[c['group'].eq('rule2'), 'readable'].mean():.1%} of rule2")
    print(f"Rule 2 notices found: {len(nt):,} ({nt['comment_id'].nunique():,} comments)")
    run.finish(window=[args.start, args.end], comments=len(c), rule2_notices=len(nt))


if __name__ == "__main__":
    main()
