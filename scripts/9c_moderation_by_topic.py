"""9c_moderation_by_topic.py: Rule 2 removals by keyword topic and category, before any hypothesis test.

Reads 9a's removal table and 9b's keyword topics. A comment counts once in every topic (and category) it carries,
so topic and category totals add up to more than the number of comments. "No topic" holds comments with none.
Rates use readable comments only (topics need text); 9a's 5_monthly_counts.csv has the unreadable ones.

Outputs, in descriptive_results/moderation_by_topic/ and graphical_output/moderation_by_topic/. Each run is kept in
runs/<id>/ and copied to latest/ (see results_io.py):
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
Charts: 1_topics_per_text, 1_category_overlap, 8, 9 (topics, categories), 10, 12_cga_within_pair. Each has a
footnote saying how it is built; every chart is drawn from the saved tables, so --charts-only redraws them.

Usage (from the repo root, after 9a and 9b):
  python scripts/9c_moderation_by_topic.py
  python scripts/9c_moderation_by_topic.py --charts-only  # redraw the charts from the saved tables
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

import results_io

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
KEYWORDS = REPO / "config" / "topics" / "topic_keywords_v1.csv"
NO_TOPIC = "No topic"
ANY_CAT = "Any category"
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


def fmt_n(n) -> str:
    n = float(n)
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e4 else f"{n / 1e3:.1f}k" if n >= 1e3 else f"{n:.0f}"


def footnote(fig, text: str, width: int = 135) -> None:
    """Footnote under everything already drawn (axis labels, legends), left-aligned with the figure's content."""
    import textwrap
    lines = []
    for para in text.split("\n"):
        lines += textwrap.wrap(para, width) or [""]
    fig.canvas.draw()
    bb = fig.get_tightbbox(fig.canvas.get_renderer())
    y = bb.y0 / fig.get_figheight() - 0.03
    x = bb.x0 / fig.get_figwidth()
    fig.text(x, y, "\n".join(lines), ha="left", va="top", fontsize=7, color="#444444")


def save(fig, path: Path) -> None:
    import matplotlib.pyplot as plt
    fig.savefig(path)
    plt.close(fig)


# --------------------------------------------------------------------------- charts (drawn from the saved tables)
def set_key(info: pd.DataFrame, cats: list[str], path: Path) -> None:
    """First sentence of every footnote; follows the dictionary in use."""
    global KEY, N_TOPICS
    N_TOPICS = len(info)
    KEY = (f"Topics: {N_TOPICS} keyword topics (config/topics/{path.name}), grouped into {len(cats)} categories "
           "(docs/topic_categories_v1.md). ")


KEY, N_TOPICS = "", 0


def chart_topics_per_text(desc: Path, figs: Path) -> None:
    import matplotlib.pyplot as plt
    t = pd.read_csv(desc / "1_topics_per_text.csv").iloc[::-1]
    cols = ["pct_0_topics", "pct_1_topics", "pct_2_topics", "pct_3+_topics"]
    names = ["No topic", "1 topic", "2 topics", "3 or more"]
    colours = ["#D9D9D9", "#9ECAE1", "#4292C6", "#08306B"]
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    y = np.arange(len(t))
    left = np.zeros(len(t))
    for c, nm, col in zip(cols, names, colours):
        v = t[c].to_numpy(float)
        ax.barh(y, v, left=left, color=col, height=0.62, label=nm, edgecolor="white", lw=0.5)
        for yi, l, vi in zip(y, left, v):
            if vi >= 5:
                ax.text(l + vi / 2, yi, f"{vi:.0f}%", ha="center", va="center", fontsize=7,
                        color="white" if col in ("#4292C6", "#08306B") else "black")
        left += v
    ax.set_yticks(y, [f"{u} (n = {fmt_n(n)})" for u, n in zip(t["unit"], t["texts"])])
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of texts")
    ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(0, 1.0))
    ax.set_title("How many keyword topics each comment and thread carries", pad=22)
    footnote(fig, KEY + "A topic is tagged on one strong term or two different weak terms. r/CMV: readable human "
             "comments, Nov 2023 to Oct 2026, and threads (title and post) started from 60 days before. CGA: all "
             "comments, and threads with a post ID (text from the archive where found, else the URL slug). Threads "
             "carry more topics because a post is longer than a comment.")
    save(fig, figs / "1_topics_per_text.png")


def chart_overlap(desc: Path, figs: Path, n_tagged: int) -> None:
    import matplotlib.pyplot as plt
    ov = pd.read_csv(desc / "1_category_overlap.csv", index_col=0)
    cnt = pd.read_csv(desc / "1_category_overlap_counts.csv", index_col=0)
    labs = ov.index.tolist()
    vals = ov.to_numpy(dtype=float)
    shown = vals.copy()
    np.fill_diagonal(shown, np.nan)
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    cmap = plt.get_cmap("Blues").copy()
    cmap.set_bad("#F2F2F2")
    im = ax.imshow(np.ma.masked_invalid(shown), cmap=cmap, vmin=0, vmax=60)
    for i in range(len(labs)):
        for j in range(len(labs)):
            if i == j:
                ax.text(j, i, "–", ha="center", va="center", fontsize=8, color="#888888")
            else:
                ax.text(j, i, f"{vals[i, j]:.0f}%", ha="center", va="center", fontsize=8,
                        color="white" if vals[i, j] > 40 else "black")
    ax.set_xticks(range(len(labs)), [l.replace(", ", ",\n").replace(" ", "\n", 1) for l in labs], fontsize=7)
    ax.set_yticks(range(len(labs)), [f"{l}\nn = {fmt_n(cnt.loc[l, l])}; {vals[i, i]:.0f}% in no other category"
                                     for i, l in enumerate(labs)], fontsize=8)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(f"Which categories occur together in the same comment\n"
                 f"r/CMV comments with at least one category, n = {fmt_n(n_tagged)}")
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("% of the row's comments that also carry the column's category", fontsize=7)
    cb.ax.tick_params(labelsize=7)
    footnote(fig, KEY + "Read across a row: of the comments in the row's category, the share that also carries the "
             "column's category. Rows need not add to 100%, since a comment can carry several categories. The row "
             "label gives the category's comments and the share of them carrying no other category (the diagonal, "
             "shown there instead). Readable human comments, Nov 2023 to Oct 2026.", width=120)
    save(fig, figs / "1_category_overlap.png")


def chart_rate_by_category(desc: Path, figs: Path, start: str, end: str) -> None:
    import matplotlib.pyplot as plt
    t8 = pd.read_csv(desc / "8_rule2_rate_by_category.csv")
    t7 = pd.read_csv(desc / "7_rule2_rate_by_topic.csv")
    allr = t7[t7["topic_id"] == "all"].iloc[0]
    any_row = t8[t8["category"] == ANY_CAT]
    bars = t8[t8["category"] != ANY_CAT].iloc[::-1]
    panels = [("rule2_pct", "comments", "rule2", "Topics of the comment itself"),
              ("by_thread_category_rule2_pct", "by_thread_category_comments", "by_thread_category_rule2",
               "Topics of the comment's thread")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.9), sharey=True, gridspec_kw={"wspace": 0.12})
    xmax = 1.75 * max(bars[p[0]].max() for p in panels)
    for ax, (rc, nc, kc, ttl) in zip(axes, panels):
        y = np.arange(len(bars))
        ax.barh(y, bars[rc], color=[CAT_COLOURS.get(c, "#666666") for c in bars["category"]], height=0.65)
        for yi, v, n in zip(y, bars[rc], bars[nc]):
            ax.text(v, yi, f" {v:.2f}%  (n = {fmt_n(n)})", va="center", fontsize=7,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.2, alpha=0.8))
        if len(any_row):
            ref = float(any_row[rc].iloc[0])
            ax.axvline(ref, color="#444444", lw=0.8, ls="--")
            ax.text(ref, len(bars) - 0.4, f" any category: {ref:.2f}%", fontsize=7, color="#444444", va="bottom")
        ax.set_xlim(0, xmax)
        ax.set_title(ttl)
        ax.set_xlabel("Removed under Rule 2 (%)")
    axes[0].set_yticks(np.arange(len(bars)), bars["category"])
    fig.suptitle(f"Rule 2 removal rate by category, r/CMV {start} to {end}: {fmt_n(allr['comments'])} readable "
                 f"comments, {fmt_n(allr['rule2'])} removed under Rule 2 ({allr['rule2_pct']:.2f}%)",
                 x=0.0, ha="left", fontsize=9, y=1.02)
    footnote(fig, KEY + "Rate = comments removed under Rule 2 / all comments in the category; a comment counts in "
             "every category it carries. Left: categories found in the comment's own text. Right: categories found "
             "in its thread's title and post, so every comment in a thread shares them. Dashed line: the rate among "
             "comments with at least one category. No topic: no keyword topic found. Readable human comments only; "
             "Rule 2 removals whose text was not archived are left out (cmv_removals/5_monthly_counts.csv has them).")
    save(fig, figs / "8_rule2_rate_by_category.png")


def chart_shares(df: pd.DataFrame, path: Path, title: str, colour_of, note: str) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    d = df.iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 0.42 * len(d) + 1.3))
    y = np.arange(len(d))
    cols = [colour_of(r) for _, r in d.iterrows()]
    ax.barh(y + 0.19, d["pct_of_rule2"], height=0.36, color=cols)
    ax.barh(y - 0.19, d["pct_of_comments"], height=0.36, facecolor="white", edgecolor=cols, lw=1.2)
    for yi, a, b in zip(y, d["pct_of_rule2"], d["pct_of_comments"]):
        ax.text(a, yi + 0.19, f" {a:.1f}%", va="center", fontsize=7)
        ax.text(b, yi - 0.19, f" {b:.1f}%", va="center", fontsize=7, color="#555555")
    ax.set_yticks(y, d["label"])
    ax.set_xlabel("% of all Rule 2 removals (filled) and of all comments (outline)")
    ax.set_xlim(0, max(d["pct_of_rule2"].max(), d["pct_of_comments"].max()) * 1.18)
    ax.set_title(title, pad=20)
    ax.legend(handles=[Patch(facecolor="#555555", label="share of Rule 2 removals"),
                       Patch(facecolor="white", edgecolor="#555555", label="share of all comments")],
              loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, borderaxespad=0.2)
    footnote(fig, note)
    save(fig, path)


def chart_quarters(desc: Path, figs: Path, start: str, end: str) -> None:
    import matplotlib.pyplot as plt
    t10 = pd.read_csv(desc / "10_rule2_by_category_quarter.csv")
    order = [c for c in CAT_COLOURS if c in set(t10["category"])]
    sh = t10.pivot(index="quarter", columns="category", values="pct_of_quarter_rule2_tags")[order]
    n_q = t10[t10["category"] == NO_TOPIC].set_index("quarter")["comments"]
    partial = {q for q in sh.index if q == sh.index[0] or q == sh.index[-1]}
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
    ax.set_ylabel("% of the quarter's Rule 2\nremovals' category tags")
    ax.set_title(f"What Rule 2 removals are about, by quarter, r/CMV {start} to {end}")
    ax.legend(handles=handles[::-1], loc="center left", bbox_to_anchor=(1.01, 0.5))
    footnote(fig, KEY + "Each bar splits one quarter's readable Rule 2 removals by category; a removal carrying two "
             "categories counts once in each, so the segments are shares of category tags, not of removals. "
             "No topic: removals with no keyword topic. * First and last quarters are partial (the window runs from "
             "November to October).")
    save(fig, figs / "10_rule2_by_category_quarter.png")


def chart_cga_pairs(desc: Path, figs: Path) -> None:
    import matplotlib.pyplot as plt
    p = desc / "12_cga_within_pair.csv"
    mat = pd.read_csv(p, comment="#", index_col=0)
    keep = [c for c in mat.columns if c != "none ranked"]
    m = mat.loc[[r for r in mat.index if r != "none ranked"], keep]
    v = m.to_numpy(float)
    upper, lower = np.triu(v, 1).sum(), np.tril(v, -1).sum()
    total = v.sum()
    labs = [c.split(" ", 1)[1] for c in keep]
    fig, ax = plt.subplots(figsize=(6.0, 4.9))
    im = ax.imshow(v, cmap="Blues")
    for i in range(len(labs)):
        for j in range(len(labs)):
            ax.text(j, i, f"{v[i, j]:.0f}", ha="center", va="center", fontsize=8,
                    color="white" if v[i, j] > v.max() * 0.55 else "black",
                    fontweight="bold" if i == j else "normal")
    ax.set_xticks(range(len(labs)), [l.replace(" ", "\n", 1) for l in labs], fontsize=7)
    ax.set_yticks(range(len(labs)), labs, fontsize=8)
    ax.set_xlabel("On-track final comment's most political category")
    ax.set_ylabel("Removed final comment's\nmost political category")
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(f"CGA pairs whose two final comments both carry a ranked category (n = {total:,.0f})\n"
                 f"Removed final more political (above the diagonal): {upper:,.0f}; "
                 f"on-track final more political (below): {lower:,.0f}")
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("pairs", fontsize=7)
    cb.ax.tick_params(labelsize=7)
    footnote(fig, KEY + "Each CGA pair holds a derailed path, whose final comment was removed under Rule 2, and an "
             "on-track path from the same thread. Each final comment is placed in the most political of its ranked "
             "categories (1 overtly political ... 5 non-political); speech and media is unranked. Diagonal (bold): "
             "both finals in the same category. Pairs where either final has no ranked category are left out "
             "(see 12_cga_within_pair.csv).", width=105)
    save(fig, figs / "12_cga_within_pair.png")


def draw_charts(desc: Path, figs: Path, start: str, end: str, cmv: bool, cga: bool) -> None:
    style()
    if (desc / "1_topics_per_text.csv").exists():
        chart_topics_per_text(desc, figs)
    if cmv:
        t7 = pd.read_csv(desc / "7_rule2_rate_by_topic.csv")
        allr, none = t7[t7["topic_id"] == "all"].iloc[0], t7[t7["topic_id"] == "none"].iloc[0]
        n_tagged = int(allr["comments"] - none["comments"])
        chart_overlap(desc, figs, n_tagged)
        chart_rate_by_category(desc, figs, start, end)
        tot = (f"r/CMV {start} to {end}: {fmt_n(allr['comments'])} readable comments, "
               f"{fmt_n(allr['rule2'])} Rule 2 removals.")
        s9t = pd.read_csv(desc / "9_share_of_removals_topics.csv").rename(columns={"topic": "label"})
        nt = s9t[s9t["label"] == NO_TOPIC].iloc[0]
        notopic = (f"No topic (not shown): {nt['pct_of_rule2']:.1f}% of removals, {nt['pct_of_comments']:.1f}% of "
                   f"comments. ")
        share_note = (KEY + tot + " Share of removals = a topic's Rule 2 removals / all Rule 2 removals; share of "
                      "comments likewise. A comment counts in each of its topics, so shares add up to more than 100%. ")
        chart_shares(s9t[s9t["label"] != NO_TOPIC].head(10), figs / "9_share_of_removals_topics.png",
                     "The 10 topics with the most Rule 2 removals: share of removals against share of comments",
                     lambda r: CAT_COLOURS.get(r["category"], "#666666"),
                     share_note + notopic + f"All {N_TOPICS} topics: 9_share_of_removals_topics.csv.")
        s9c = pd.read_csv(desc / "9_share_of_removals_categories.csv").rename(columns={"category": "label"})
        s9c = s9c[~s9c["label"].isin([ANY_CAT])]
        nc = s9c[s9c["label"] == NO_TOPIC].iloc[0]
        chart_shares(s9c[s9c["label"] != NO_TOPIC], figs / "9_share_of_removals_categories.png",
                     "Share of Rule 2 removals against share of comments, by category",
                     lambda r: CAT_COLOURS.get(r["label"], "#666666"),
                     share_note + f"No topic (not shown): {nc['pct_of_rule2']:.1f}% of removals, "
                     f"{nc['pct_of_comments']:.1f}% of comments.")
        chart_quarters(desc, figs, start, end)
    if cga and (desc / "12_cga_within_pair.csv").exists():
        chart_cga_pairs(desc, figs)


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
    anym, anyt = cb != 0, (tcb != 0) & d["has_thread"].to_numpy()
    t8 = pd.concat([t8, pd.DataFrame([{
        "label": ANY_CAT, "comments": int(anym.sum()), "rule2": int((anym & rem).sum()),
        "rule2_pct": round(100 * (anym & rem).sum() / anym.sum(), 2),
        f"comments_{args.min_words}plus_words": int((anym & long_).sum()),
        f"rule2_{args.min_words}plus_words": int((anym & long_ & rem).sum()),
        f"rule2_pct_{args.min_words}plus_words": round(100 * (anym & long_ & rem).sum() / max((anym & long_).sum(), 1), 2),
        "by_thread_category_comments": int(anyt.sum()), "by_thread_category_rule2": int((anyt & rem).sum()),
        "by_thread_category_rule2_pct": round(100 * (anyt & rem).sum() / max(anyt.sum(), 1), 2)}])], ignore_index=True)
    t8.rename(columns={"label": "category"}).to_csv(desc / "8_rule2_rate_by_category.csv", index=False)
    t8 = t8[t8["label"] != ANY_CAT]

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
    s9c = shares(t8)
    s9c.rename(columns={"label": "category"}).to_csv(desc / "9_share_of_removals_categories.csv", index=False)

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
    ct = pd.read_csv(meas / "topics_keywords_cga_comments_v1.csv", dtype={"comment_id": str})
    tt = pd.read_csv(meas / "topics_keywords_cga_threads_v1.csv", dtype={"post_id": str})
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
    ap.add_argument("--charts-only", action="store_true", help="redraw the newest run's charts from its tables (seconds)")
    ap.add_argument("--label", help="short label for the results folder (default: the dictionary version, e.g. kwv1)")
    args = ap.parse_args()

    info, cats, _ = load_info(Path(args.keywords))
    set_key(info, cats, Path(args.keywords))
    name = "moderation_by_topic"
    if args.charts_only:
        desc = REPO / "descriptive_results" / name / "latest"  # complete even after a partial run
        figs = REPO / "graphical_output" / name / "runs" / results_io.latest_run(name).name
        figs.mkdir(parents=True, exist_ok=True)
    else:
        label = args.label if args.label is not None else "kw" + Path(args.keywords).stem.rsplit("_", 1)[-1]
        run = results_io.Run(name, label, figures=True)
        desc, figs = run.tables, run.figures
        rows_n, rows_13 = [], []
        if not args.skip_cmv:
            run_cmv(args, info, cats, desc, figs, rows_n, rows_13)
        if not args.skip_cga:
            run_cga(args, info, cats, desc, rows_n, rows_13)
        pd.DataFrame(rows_n).to_csv(desc / "1_topics_per_text.csv", index=False)
        pd.DataFrame(rows_13).to_csv(desc / "13_thread_vs_comment.csv", index=False)
    draw_charts(desc, figs, args.start, args.end, cmv=not args.skip_cmv, cga=not args.skip_cga)
    if args.charts_only:
        results_io.refresh(figs, figs.parent.parent / "latest", keep=True)
        print(f"Charts of run {figs.name} redrawn -> {figs.parent.parent / 'latest'}")
    else:
        meas = REPO / "measures"
        run.finish(inputs={"keywords": args.keywords, "cga_comment_topics": meas / "topics_keywords_cga_comments_v1.csv",
                           "cga_thread_topics": meas / "topics_keywords_cga_threads_v1.csv"},
                   partial=args.skip_cmv or args.skip_cga)


if __name__ == "__main__":
    main()
