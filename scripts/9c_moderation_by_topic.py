"""9c_moderation_by_topic.py: Rule 2 removals by keyword topic and category, before any hypothesis test.

Reads 9a's removal table and 9b's keyword topics. A comment counts once in every topic (and category) it carries,
so topic and category totals add up to more than the number of comments. "No topic" holds comments with none.
Rates use readable comments only (topics need text); 5_monthly_counts.csv (9a) has the unreadable ones.

Outputs (descriptive_results/moderation_by_topic/ and graphical_output/moderation_by_topic/):
  1_topics_per_text.csv               how many topics each comment and thread carries (r/CMV and CGA)
  1_category_overlap.csv / .png       which categories occur together in the same comment
  7_rule2_rate_by_topic.csv           Rule 2 removal rate by topic: comment's own topics, comments of 20+ words,
                                      and the topics of the comment's thread
  8_rule2_rate_by_category.csv / .png the same by category
  9_share_of_removals_topics.csv / .png      share of Rule 2 removals vs share of comments (chart: top 10)
  9_share_of_removals_categories.csv / .png  the same by category
  10_rule2_by_category_quarter.csv / .png    Rule 2 removals by category and quarter (chart: shares, stacked)
  12_cga_within_pair.csv              CGA pairs whose final comments differ in category: is the removed one in
                                      the higher-ranked category? Plus, per category, pairs where only one final
                                      carries it (12_cga_within_pair_by_category.csv)
  13_thread_vs_comment.csv            how often a comment's topics match its thread's (r/CMV and CGA)

Usage (from the repo root, after 9a and 9b):
  python scripts/9c_moderation_by_topic.py
  python scripts/9c_moderation_by_topic.py --skip-cmv     # CGA outputs only
Needs: pandas, pyarrow, matplotlib, pyreadr.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
KEYWORDS = REPO / "config" / "topics" / "topic_keywords_v0.csv"
NO_TOPIC = "No topic"
# One colour per category across every chart (Okabe-Ito); position or a direct label always names it too.
CAT_COLOURS = {"Overtly political": "#0072B2", "Politicized identity": "#D55E00", "Policy contention": "#009E73",
               "Cultural issue": "#CC79A7", "Non-political": "#B07A00", "Speech, media and platforms": "#56B4E9",
               NO_TOPIC: "#9A9A9A"}


# --------------------------------------------------------------------------- helpers
def load_info(path: Path):
    kw = pd.read_csv(path, dtype=str, keep_default_na=False)
    info = kw.drop_duplicates("topic_id")[["topic_id", "topic", "category", "category_rank"]].reset_index(drop=True)
    info["rank"] = pd.to_numeric(info["category_rank"], errors="coerce")
    cats = (info.drop_duplicates("category").assign(r=lambda x: x["rank"].fillna(99))
            .sort_values("r", kind="stable")["category"].tolist())
    return info, cats, hashlib.md5(path.read_bytes()).hexdigest()[:10]


def has(bits, i) -> np.ndarray:
    return (np.asarray(bits, dtype=np.int64) >> i & 1).astype(bool)


def cat_bits(bits, info: pd.DataFrame, cats: list[str]) -> np.ndarray:
    out = np.zeros(len(bits), dtype=np.int64)
    for i, c in enumerate(info["category"]):
        out |= has(bits, i).astype(np.int64) << cats.index(c)
    return out


def names_to_bits(series: pd.Series, topics: list[str]) -> np.ndarray:
    pos = {t: i for i, t in enumerate(topics)}
    return np.array([sum(1 << pos[t] for t in str(s).split(";") if t in pos) if isinstance(s, str) else 0
                     for s in series], dtype=np.int64)


def rate_rows(labels, masks, removed, extra=None) -> pd.DataFrame:
    rows = []
    for lab, mk in zip(labels, masks):
        n, k = int(mk.sum()), int((mk & removed).sum())
        rows.append({"label": lab, "comments": n, "rule2": k, "rule2_pct": round(100 * k / n, 2) if n else np.nan})
    return pd.DataFrame(rows)


def n_topics_dist(bits, unit: str) -> dict:
    n = np.array([bin(int(b)).count("1") for b in bits])
    out = {"unit": unit, "texts": len(n)}
    for lab, mk in [("0", n == 0), ("1", n == 1), ("2", n == 2), ("3+", n >= 3)]:
        out[f"pct_{lab}_topics"] = round(100 * mk.mean(), 1) if len(n) else np.nan
    return out


def style():
    import matplotlib as mpl
    mpl.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7,
                         "ytick.labelsize": 8, "legend.fontsize": 8, "legend.frameon": False,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
                         "savefig.dpi": 200, "savefig.bbox": "tight", "font.family": "DejaVu Sans"})


def fmt_n(n: int) -> str:
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e4 else f"{n / 1e3:.1f}k" if n >= 1e3 else str(n)


# --------------------------------------------------------------------------- charts
def chart_overlap(ov: pd.DataFrame, path: Path, n_by_cat: dict) -> None:
    import matplotlib.pyplot as plt
    labs = ov.index.tolist()
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    vals = ov.to_numpy(dtype=float)
    im = ax.imshow(vals, cmap="Blues", vmin=0, vmax=100)
    for i in range(len(labs)):
        for j in range(len(labs)):
            v = vals[i, j]
            ax.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=8,
                    color="white" if v > 55 else "black", fontweight="bold" if i == j else "normal")
    ax.set_xticks(range(len(labs)), [l.replace(", ", ",\n").replace(" ", "\n", 1) for l in labs], fontsize=7)
    ax.set_yticks(range(len(labs)), [f"{l} (n = {fmt_n(n_by_cat[l])})" for l in labs], fontsize=8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Comments in each row's category that also carry the column's category\n"
                 "(diagonal, bold: comments with no other category)")
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("% of the row's comments", fontsize=8)
    cb.ax.tick_params(labelsize=7)
    fig.savefig(path)
    plt.close(fig)


def chart_rate_by_category(df: pd.DataFrame, overall: float, path: Path, title: str) -> None:
    import matplotlib.pyplot as plt
    d = df.iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    y = np.arange(len(d))
    ax.barh(y, d["rule2_pct"], color=[CAT_COLOURS.get(c, "#666666") for c in d["label"]], height=0.65)
    for yi, v in zip(y, d["rule2_pct"]):
        ax.text(v, yi, f" {v:.2f}%", va="center", fontsize=8,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.3))
    ax.axvline(overall, color="#444444", lw=0.8, ls="--")
    ax.text(overall, len(d) - 0.45, f" all comments {overall:.2f}%", fontsize=7, color="#444444", va="bottom")
    ax.set_yticks(y, [f"{l} (n = {fmt_n(n)})" for l, n in zip(d["label"], d["comments"])])
    ax.set_xlabel("Comments removed under Rule 2 (%)")
    ax.set_xlim(0, max(d["rule2_pct"].max(), overall) * 1.25)
    ax.set_title(title)
    fig.savefig(path)
    plt.close(fig)


def chart_shares(df: pd.DataFrame, path: Path, title: str, colour_of) -> None:
    import matplotlib.pyplot as plt
    d = df.iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 0.42 * len(d) + 1.3))
    y = np.arange(len(d))
    cols = [colour_of(r) for _, r in d.iterrows()]
    ax.barh(y + 0.19, d["pct_of_rule2"], height=0.36, color=cols, label="share of Rule 2 removals")
    ax.barh(y - 0.19, d["pct_of_comments"], height=0.36, facecolor="white", edgecolor=cols, lw=1.2,
            label="share of all comments")
    for yi, a, b in zip(y, d["pct_of_rule2"], d["pct_of_comments"]):
        ax.text(a, yi + 0.19, f" {a:.1f}%", va="center", fontsize=7)
        ax.text(b, yi - 0.19, f" {b:.1f}%", va="center", fontsize=7, color="#555555")
    ax.set_yticks(y, d["label"])
    ax.set_xlabel("% (a comment counts in each of its topics, so shares add up to more than 100%)")
    ax.set_xlim(0, max(d["pct_of_rule2"].max(), d["pct_of_comments"].max()) * 1.18)
    ax.set_title(title)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="#555555", label="share of Rule 2 removals (filled)"),
                       Patch(facecolor="white", edgecolor="#555555", label="share of all comments (outline)")],
              loc="upper center", bbox_to_anchor=(0.5, -0.16 * 6 / (len(d) + 3)), ncol=2)
    fig.savefig(path)
    plt.close(fig)


def chart_quarters(sh: pd.DataFrame, partial: set, path: Path) -> None:
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    x = np.arange(len(sh))
    bottom = np.zeros(len(sh))
    handles = []
    for c in sh.columns:
        handles.append(ax.bar(x, sh[c], bottom=bottom, color=CAT_COLOURS.get(c, "#666666"), width=0.8,
                              edgecolor="white", lw=0.4, label=c))
        bottom += sh[c].fillna(0).to_numpy()
    ax.set_xticks(x, [q + ("*" if q in partial else "") for q in sh.index], rotation=90)
    ax.set_xlim(-0.6, len(x) - 0.4)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% of Rule 2 removals' category tags")
    ax.set_title("What Rule 2 removals are about, by quarter\n"
                 "(a removal counts once per category it carries; * part of the quarter only)")
    ax.legend(handles=handles[::-1], loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.savefig(path)
    plt.close(fig)


# --------------------------------------------------------------------------- r/CMV
def run_cmv(args, info, cats, desc: Path, figs: Path, rows_n: list, rows_13: list) -> None:
    local = Path(args.local)
    bitsmeta = json.loads((local / "topic_bits.json").read_text(encoding="utf-8"))
    if bitsmeta["topics"] != info["topic_id"].tolist():
        raise SystemExit("9b was run with a different keyword file: rerun 9b.")
    base = pd.read_parquet(local / f"cmv_comments_{args.start}_{args.end}.parquet")
    tops = pd.read_parquet(local / "cmv_comment_topics.parquet")
    th = pd.read_parquet(local / "cmv_thread_topics.parquet").drop_duplicates("thread_id")
    d = base.merge(tops, on="id", how="inner")
    d = d.merge(th.rename(columns={"bits": "thread_bits"}), on="thread_id", how="left")
    d["has_thread"] = d["thread_bits"].notna()
    d["thread_bits"] = d["thread_bits"].fillna(0).astype(np.int64)
    rem = d["group"].eq("rule2").to_numpy()
    long_ = (d["words"] >= args.min_words).to_numpy()
    b, tb = d["bits"].to_numpy(np.int64), d["thread_bits"].to_numpy(np.int64)
    cb, tcb = cat_bits(b, info, cats), cat_bits(tb, info, cats)
    print(f"r/CMV: {len(d):,} readable comments, {rem.sum():,} Rule 2 removals")

    rows_n.append(n_topics_dist(b, "r/CMV comments"))
    rows_n.append(n_topics_dist(th["bits"].to_numpy(), "r/CMV threads"))

    # 1: category overlap
    ov = pd.DataFrame(index=cats, columns=cats, dtype=float)
    n_by_cat = {}
    for i, ci in enumerate(cats):
        mi = has(cb, i)
        n_by_cat[ci] = int(mi.sum())
        for j, cj in enumerate(cats):
            ov.loc[ci, cj] = (100 * (mi & (cb == (1 << i))).sum() / mi.sum() if i == j else
                              100 * (mi & has(cb, j)).sum() / mi.sum()) if mi.sum() else np.nan
    ov.round(1).to_csv(desc / "1_category_overlap.csv")
    counts = pd.DataFrame({ci: [int((has(cb, i) & has(cb, j)).sum()) for j in range(len(cats))]
                           for i, ci in enumerate(cats)}, index=cats).T
    counts.to_csv(desc / "1_category_overlap_counts.csv")
    chart_overlap(ov, figs / "1_category_overlap.png", n_by_cat)

    # 7: by topic
    topic_masks = [has(b, i) for i in range(len(info))] + [b == 0]
    labels = info["topic"].tolist() + [NO_TOPIC]
    t7 = rate_rows(labels, topic_masks, rem)
    t7_long = rate_rows(labels, [m & long_ for m in topic_masks], rem)
    t7_thr = rate_rows(labels, [has(tb, i) & d["has_thread"].to_numpy() for i in range(len(info))] +
                       [(tb == 0) & d["has_thread"].to_numpy()], rem)
    t7 = t7.assign(topic_id=info["topic_id"].tolist() + ["none"],
                   category=info["category"].tolist() + [NO_TOPIC],
                   category_rank=info["category_rank"].tolist() + [""])
    t7 = t7.join(t7_long[["comments", "rule2", "rule2_pct"]].add_suffix(f"_{args.min_words}plus_words"))
    t7 = t7.join(t7_thr[["comments", "rule2", "rule2_pct"]].add_prefix("by_thread_topic_"))
    allrow = {"label": "All comments", "topic_id": "all", "category": "", "category_rank": "",
              "comments": len(d), "rule2": int(rem.sum()), "rule2_pct": round(100 * rem.mean(), 2)}
    t7 = pd.concat([t7, pd.DataFrame([allrow])], ignore_index=True).rename(columns={"label": "topic"})
    for col in t7.columns:
        if col.endswith("comments") or col.endswith("rule2") or col.endswith("rule2_20plus_words") or \
                col.startswith("comments_") or col == "by_thread_topic_rule2":
            t7[col] = t7[col].astype("Int64")
    first = ["topic_id", "topic", "category", "category_rank"]
    t7[first + [c for c in t7.columns if c not in first]].to_csv(desc / "7_rule2_rate_by_topic.csv", index=False)

    # 8: by category
    cat_masks = [has(cb, i) for i in range(len(cats))] + [cb == 0]
    clabels = cats + [NO_TOPIC]
    t8 = rate_rows(clabels, cat_masks, rem)
    t8 = t8.join(rate_rows(clabels, [m & long_ for m in cat_masks], rem)[["comments", "rule2", "rule2_pct"]]
                 .add_suffix(f"_{args.min_words}plus_words"))
    t8 = t8.join(rate_rows(clabels, [has(tcb, i) & d["has_thread"].to_numpy() for i in range(len(cats))] +
                           [(tcb == 0) & d["has_thread"].to_numpy()], rem)[["comments", "rule2", "rule2_pct"]]
                 .add_prefix("by_thread_category_"))
    t8.rename(columns={"label": "category"}).to_csv(desc / "8_rule2_rate_by_category.csv", index=False)
    chart_rate_by_category(t8, 100 * rem.mean(), figs / "8_rule2_rate_by_category.png",
                           f"Rule 2 removal rate by category, r/CMV {args.start} to {args.end}")

    # 9: share of removals vs share of comments
    def shares(tab: pd.DataFrame) -> pd.DataFrame:
        out = tab[["label", "comments", "rule2"]].copy()
        out["pct_of_comments"] = (100 * out["comments"] / len(d)).round(2)
        out["pct_of_rule2"] = (100 * out["rule2"] / rem.sum()).round(2)
        out["ratio"] = (out["pct_of_rule2"] / out["pct_of_comments"]).round(2)
        return out
    s9t = shares(t7[t7["topic_id"] != "all"].rename(columns={"topic": "label"}))
    s9t.insert(1, "category", t7.loc[t7["topic_id"] != "all", "category"].to_numpy())
    s9t = s9t.sort_values("pct_of_rule2", ascending=False)
    s9t.rename(columns={"label": "topic"}).to_csv(desc / "9_share_of_removals_topics.csv", index=False)
    top10 = s9t[s9t["label"] != NO_TOPIC].head(10)
    chart_shares(top10, figs / "9_share_of_removals_topics.png",
                 "The 10 topics with the largest share of Rule 2 removals, against their share of comments",
                 lambda r: CAT_COLOURS.get(r["category"], "#666666"))
    s9c = shares(t8)
    s9c.rename(columns={"label": "category"}).to_csv(desc / "9_share_of_removals_categories.csv", index=False)
    chart_shares(s9c, figs / "9_share_of_removals_categories.png",
                 "Share of Rule 2 removals against share of comments, by category",
                 lambda r: CAT_COLOURS.get(r["label"], "#666666"))

    # 10: by quarter
    q = pd.PeriodIndex(d["month"], freq="M").asfreq("Q").astype(str).to_numpy()
    rows = []
    for qq in sorted(set(q)):
        inq = q == qq
        for lab, mk in zip(clabels, cat_masks):
            n, k = int((mk & inq).sum()), int((mk & inq & rem).sum())
            rows.append({"quarter": qq, "category": lab, "comments": n, "rule2": k,
                         "rule2_pct": round(100 * k / n, 2) if n else np.nan})
    t10 = pd.DataFrame(rows)
    t10["pct_of_quarter_rule2_tags"] = (100 * t10["rule2"] / t10.groupby("quarter")["rule2"].transform("sum")).round(1)
    t10.to_csv(desc / "10_rule2_by_category_quarter.csv", index=False)
    sh = t10.pivot(index="quarter", columns="category", values="pct_of_quarter_rule2_tags")[clabels]
    months_in_q = pd.Series(pd.PeriodIndex(d["month"].unique(), freq="M").asfreq("Q").astype(str)).value_counts()
    chart_quarters(sh, set(months_in_q[months_in_q < 3].index), figs / "10_rule2_by_category_quarter.png")

    # 13: thread vs comment
    hm = d["has_thread"].to_numpy()
    rows_13 += thread_match("r/CMV", "topic", b[hm], tb[hm]) + thread_match("r/CMV", "category", cb[hm], tcb[hm])


def thread_match(source: str, level: str, own: np.ndarray, thr: np.ndarray) -> list[dict]:
    n = len(own)
    has_own, has_thr = own != 0, thr != 0
    share = (own & thr) != 0
    within = has_own & ((own & ~thr) == 0)
    return [{"source": source, "level": level, "comments": n,
             "pct_comments_with_own_topic": round(100 * has_own.mean(), 1),
             "pct_threads_tagged_of_comments": round(100 * has_thr.mean(), 1),
             "of_tagged_comments_pct_sharing_any_with_thread": round(100 * share[has_own].mean(), 1) if has_own.any() else np.nan,
             "of_tagged_comments_pct_all_within_thread": round(100 * within[has_own].mean(), 1) if has_own.any() else np.nan,
             "of_tagged_comments_pct_none_shared": round(100 * (~share[has_own]).mean(), 1) if has_own.any() else np.nan,
             "pct_untagged_comments_in_tagged_threads": round(100 * (~has_own & has_thr).sum() / max((~has_own).sum(), 1), 1)}]


# --------------------------------------------------------------------------- CGA
def run_cga(args, info, cats, desc: Path, rows_n: list, rows_13: list) -> None:
    import pyreadr
    meas = REPO / "measures"
    topics = info["topic_id"].tolist()
    ct = pd.read_csv(meas / "topics_keywords_cga_comments_v0.csv", dtype={"comment_id": str})
    tt = pd.read_csv(meas / "topics_keywords_cga_threads_v0.csv", dtype={"post_id": str})
    prepped = Path(args.prepped)
    text = pyreadr.read_r(prepped / "comments_text_clean.rds")[None][["comment_id", "conversation_id", "pair_key", "thread_depth"]]
    enr = pyreadr.read_r(prepped / "comments_enriched.rds")[None][["comment_id", "is_removed_comment", "post_id", "has_post_id"]]
    df = text.merge(enr, on="comment_id", validate="one_to_one").merge(ct, on="comment_id", how="left")
    df["bits"] = names_to_bits(df["topics"], topics)
    rows_n.append(n_topics_dist(df["bits"].to_numpy(), "CGA comments"))
    rows_n.append(n_topics_dist(names_to_bits(tt["topics"], topics), "CGA threads (post-ID sample)"))

    # 12: final comments within pairs
    fin = df[df["thread_depth"] == df.groupby("conversation_id")["thread_depth"].transform("max")].copy()
    rank_of_bit = [float(r) if r == r else np.nan for r in info["rank"]]

    def top_rank(bits: int) -> float:
        rs = [rank_of_bit[i] for i in range(len(topics)) if bits >> i & 1 and not np.isnan(rank_of_bit[i])]
        return min(rs) if rs else np.nan
    fin["top_rank"] = [top_rank(int(x)) for x in fin["bits"]]
    fin["removed"] = fin["is_removed_comment"].astype(bool)
    pairs = fin.groupby("pair_key").filter(lambda g: len(g) == 2 and g["removed"].sum() == 1)
    r = pairs[pairs["removed"]].set_index("pair_key")
    o = pairs[~pairs["removed"]].set_index("pair_key")
    pr = pd.DataFrame({"removed_rank": r["top_rank"], "ontrack_rank": o["top_rank"]}).dropna(how="all")
    lab = {float(k): f"{int(k)} {c}" for k, c in info.dropna(subset=["rank"]).drop_duplicates("rank")[["rank", "category"]].values}
    mat = pd.crosstab(pr["removed_rank"].map(lab).fillna("none ranked"), pr["ontrack_rank"].map(lab).fillna("none ranked"))
    both = pr.dropna()
    diff = both[both["removed_rank"] != both["ontrack_rank"]]
    with open(desc / "12_cga_within_pair.csv", "w", encoding="utf-8", newline="") as fh:
        fh.write(f"# Pairs with both finals in a ranked category: {len(both):,}; of these, in different categories: "
                 f"{len(diff):,}; removed final in the higher-ranked (more political) category: "
                 f"{(diff['removed_rank'] < diff['ontrack_rank']).sum():,} "
                 f"({100 * (diff['removed_rank'] < diff['ontrack_rank']).mean():.1f}%)\n")
        fh.write("# Rows: the removed final's highest-ranked category; columns: the on-track final's\n")
        mat.to_csv(fh)
    pf = fin[fin["pair_key"].isin(pairs["pair_key"])].copy()
    pf["cbits"] = cat_bits(pf["bits"].to_numpy(), info, cats)
    rows = []
    for i, c in enumerate(cats):
        g = pf.assign(h=has(pf["cbits"], i)).groupby("pair_key")
        one = g.filter(lambda x: x["h"].sum() == 1)
        k = int((one["h"] & one["removed"]).sum())
        n = int(one["h"].sum())
        rows.append({"category": c, "pairs_where_only_one_final_has_it": n, "of_which_it_is_the_removed_one": k,
                     "pct": round(100 * k / n, 1) if n else np.nan})
    pd.DataFrame(rows).to_csv(desc / "12_cga_within_pair_by_category.csv", index=False)

    # 13: thread vs comment (post-ID sample)
    tmap = dict(zip(tt["post_id"], names_to_bits(tt["topics"], topics)))
    sub = df[df["has_post_id"].astype(bool) & df["post_id"].astype(str).isin(tmap)]
    own = sub["bits"].to_numpy(np.int64)
    thr = np.array([tmap[p] for p in sub["post_id"].astype(str)], dtype=np.int64)
    rows_13 += thread_match("CGA", "topic", own, thr) + \
        thread_match("CGA", "category", cat_bits(own, info, cats), cat_bits(thr, info, cats))
    print(f"CGA: {len(pairs) // 2:,} pairs; {len(sub):,} comments with a tagged-or-untagged thread")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--keywords", default=str(KEYWORDS))
    ap.add_argument("--local", default=str(REPO / "measures" / "local"))
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"))
    ap.add_argument("--start", default="2023-11")
    ap.add_argument("--end", default="2026-10")
    ap.add_argument("--min-words", type=int, default=20, help="threshold for the 'longer comments' columns")
    ap.add_argument("--skip-cmv", action="store_true")
    ap.add_argument("--skip-cga", action="store_true")
    args = ap.parse_args()

    info, cats, _ = load_info(Path(args.keywords))
    desc = REPO / "descriptive_results" / "moderation_by_topic"
    figs = REPO / "graphical_output" / "moderation_by_topic"
    desc.mkdir(parents=True, exist_ok=True)
    figs.mkdir(parents=True, exist_ok=True)
    style()
    rows_n, rows_13 = [], []
    if not args.skip_cmv:
        run_cmv(args, info, cats, desc, figs, rows_n, rows_13)
    if not args.skip_cga:
        run_cga(args, info, cats, desc, rows_n, rows_13)
    pd.DataFrame(rows_n).to_csv(desc / "1_topics_per_text.csv", index=False)
    pd.DataFrame(rows_13).to_csv(desc / "13_thread_vs_comment.csv", index=False)
    print(f"Tables -> {desc}; charts -> {figs}")


if __name__ == "__main__":
    main()
