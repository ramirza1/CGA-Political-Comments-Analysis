"""10d_figures_tables.py: figures and LaTeX tables for Tests 0, 1 and 2, drawn from the newest runs of 10b and 10c.

Figures (graphical_output/tests_cga_figures/latest/ and runs/<id>/):
  1_enforcement_gap.png    Tests 1 and 2, main model: odds of removal (or derailment) by type, against non-political
  2_measure_lean.png       Test 0: how much harsher each incivility measure scores each type
  3_model_steps.png        Test 1: the gap as score, length, speakers and emotions are added
  4_measurement_error.png  Test 1: the gap left after correcting for a noisy measure, by assumed reliability
LaTeX (tex_outputs/, picked up by sync_overleaf.R; conventions of tex_helpers.R):
  numbers_tests.tex        \\newcommand macros for the numbers cited in text
  tables/tests_main.tex, tables/tests_steps.tex   booktabs tabular bodies

It only draws what 10b and 10c have already written, so it can show no result before those scripts open.
--shuffle draws from their scrambled output into measures/local/, with "scrambled data" on every figure.

Usage (from the repo root):
  python scripts/10d_figures_tables.py --shuffle
  python scripts/10d_figures_tables.py
Needs: pandas, numpy, matplotlib.
"""
from __future__ import annotations

import argparse
import math
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd

import results_io

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
TYPES = [("partisan", "Partisan"), ("elections", "Elections and institutions"), ("international", "International"),
         ("identity", "Politicized identity"), ("policy", "Policy"), ("cultural", "Cultural"),
         ("speech", "Speech and media"), ("no_topic", "No topic")]
LABEL = dict(TYPES)
# colour AND marker per standard, the same in every figure
LOOK = {"Detoxify toxicity": ("#0072B2", "o"), "CoPE Rule 2": ("#D55E00", "s"), "Detoxify insult": ("#56B4E9", "^"),
        "none": ("#6B6B6B", "D")}
STEPS = [("M0", "Type only"), ("M1", "+ score, length"), ("M2", "+ speakers"), ("M3", "+ emotions")]
NOTE = ("Types come from keywords; reference: clearly non-political comments (sport, entertainment, education). Conditional logit within "
        "matched pairs from the same thread. Bars: 95% confidence intervals.")


def style() -> None:
    import matplotlib as mpl
    mpl.use("Agg")
    mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
                         "xtick.labelsize": 7, "ytick.labelsize": 8, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight"})


def finish(fig, path: Path, note: str, scrambled: bool) -> None:
    """Footnote below everything drawn; a plain warning when the data are scrambled."""
    import matplotlib.pyplot as plt
    fig.canvas.draw()
    bb = fig.get_tightbbox(fig.canvas.get_renderer())
    w, h = fig.get_size_inches()
    text = ("SCRAMBLED DATA: a test of the script, not a result.\n" if scrambled else "") + textwrap.fill(note, 125)
    fig.text(bb.x0 / w, bb.y0 / h - 0.02, text, ha="left", va="top", fontsize=7, color="#444444")
    fig.savefig(path)
    plt.close(fig)


def ratio_axis(ax, lo: float, hi: float) -> None:
    from matplotlib.ticker import NullLocator
    ax.set_xscale("log")
    lo, hi = max(lo, 0.2) / 1.06, min(hi, 5) * 1.06
    ax.set_xlim(lo, hi)
    ticks = [t for t in (0.25, 0.33, 0.5, 0.67, 0.8, 1, 1.25, 1.5, 2, 3, 4) if lo <= t <= hi]
    if len(ticks) > 7:
        ticks = [t for t in ticks if t in (0.25, 0.5, 1, 2, 4) or t in (0.67, 1.5)]
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.axvline(1, color="#999999", lw=0.8, zorder=0)


def forest(ax, d: pd.DataFrame, standards: list[str], expo: bool) -> None:
    """One row per type, one mark per standard."""
    gap = 0.22
    for j, s in enumerate(standards):
        c, mk = LOOK[s]
        g = d[d["standard"] == s].set_index("term").reindex([t for t, _ in TYPES])
        y = np.arange(len(TYPES)) + (j - (len(standards) - 1) / 2) * gap
        f = np.exp if expo else (lambda v: v)
        x, lo, hi = f(g["coef"]), f(g["ci_low"]), f(g["ci_high"])
        ax.hlines(y, lo, hi, color=c, lw=1.3)
        ax.plot(x, y, mk, color=c, ms=4.5, label=s, ls="none")
    ax.set_yticks(np.arange(len(TYPES)), [n for _, n in TYPES])
    ax.set_ylim(len(TYPES) - 0.5, -0.5)
    ax.grid(axis="y", color="#EEEEEE", lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)


def limits(*frames) -> tuple[float, float]:
    d = pd.concat(frames)
    d = d[d["term"].isin(LABEL)]
    return float(np.exp(d["ci_low"].min())), float(np.exp(d["ci_high"].max()))


def present(*frames) -> list[str]:
    seen = {s for f in frames for s in f["standard"].unique()}
    return [s for s in ("Detoxify toxicity", "CoPE Rule 2") if s in seen]


def fig_gap(t1, t2, path: Path, scrambled: bool) -> None:
    import matplotlib.pyplot as plt
    a, b = t1[t1["model"] == "M1"], t2[t2["model"] == "M1"]
    st = present(a, b)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.7), sharey=True, gridspec_kw={"wspace": 0.14})
    lo, hi = limits(a[a["standard"].isin(st)], b[b["standard"].isin(st)])
    for ax, d, ttl, xl in ((axes[0], a, "Test 1: final comment removed", "Odds ratio of removal"),
                           (axes[1], b, "Test 2: opener's path derails", "Odds ratio of derailment")):
        forest(ax, d, [s for s in st if s in set(d["standard"])], expo=True)
        ratio_axis(ax, lo, hi)
        n = f" ({int(d['pairs'].max()):,} pairs)" if len(d) else ""
        ax.set_title(ttl + n)
        ax.set_xlabel(xl)
    h = {l: x for ax in axes for x, l in zip(*ax.get_legend_handles_labels())}
    fig.legend(h.values(), h.keys(), title="Incivility held equal using", title_fontsize=8, loc="lower center",
               bbox_to_anchor=(0.5, 0.95), ncol=len(h))
    finish(fig, path, NOTE + " Above 1: more likely to be removed than a non-political comment with the same incivility score and length. "
           "A gap here can still come from noise in the score: see figure 4.", scrambled)


def fig_lean(t0, path: Path, scrambled: bool) -> None:
    import matplotlib.pyplot as plt
    st = present(t0)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.7), sharey=True, sharex=True, gridspec_kw={"wspace": 0.08})
    for ax, u, ttl in ((axes[0], "final", "Final comments"), (axes[1], "opener", "Opening comments")):
        d = t0[t0["unit"] == u]
        forest(ax, d, [s for s in st if s in set(d["standard"])], expo=False)
        ax.axvline(0, color="#999999", lw=0.8, zorder=0)
        ax.margins(x=0.06)
        ax.set_title(ttl)
        ax.set_xlabel("Higher incivility score (SD)")
    h = {l: x for ax in axes for x, l in zip(*ax.get_legend_handles_labels())}
    fig.legend(h.values(), h.keys(), title="Measure", title_fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 0.95), ncol=len(h))
    finish(fig, path, "Difference in incivility score between each type and clearly non-political comments of the same length, in standard "
           "deviations. Bars: 95% confidence intervals, clustered by pair. A difference can mean that the type is ruder or that the measure "
           "leans; this figure cannot tell which.", scrambled)


def fig_steps(t1, path: Path, scrambled: bool) -> None:
    import matplotlib.pyplot as plt
    st = present(t1)
    show = ["partisan", "elections", "international", "identity", "policy", "cultural"]
    m = t1[t1["term"].isin(show) & t1["model"].isin([k for k, _ in STEPS])]
    if not st:
        return
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.2), sharex=True, sharey=True, gridspec_kw={"wspace": 0.08, "hspace": 0.28})
    y = np.arange(len(STEPS))
    for ax, ty in zip(axes.flat, show):
        d = m[m["term"] == ty]
        base = d[d["standard"] == "none"].set_index("model").reindex(["M0"])
        ax.hlines([0], np.exp(base["ci_low"]), np.exp(base["ci_high"]), color=LOOK["none"][0], lw=1.3)
        ax.plot(np.exp(base["coef"]), [0], LOOK["none"][1], color=LOOK["none"][0], ms=4.2, ls="none", label="No score")
        for j, s in enumerate(st):
            g = d[d["standard"] == s].set_index("model").reindex([k for k, _ in STEPS])
            yy = y + (j - (len(st) - 1) / 2) * 0.24
            ax.hlines(yy, np.exp(g["ci_low"]), np.exp(g["ci_high"]), color=LOOK[s][0], lw=1.3)
            ax.plot(np.exp(g["coef"]), yy, LOOK[s][1], color=LOOK[s][0], ms=4.2, ls="none", label=s)
        ax.set_title(LABEL[ty])
        ax.set_yticks(y, [n for _, n in STEPS])
        ax.set_ylim(len(STEPS) - 0.5, -0.5)
        ax.tick_params(axis="y", length=0)
    lo, hi = limits(m[m["standard"].isin(st + ["none"])])
    for ax in axes.flat:
        ratio_axis(ax, lo, hi)
    for ax in axes[1]:
        ax.set_xlabel("Odds ratio of removal")
    fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, 0.94), ncol=len(st) + 1)
    finish(fig, path, NOTE + " Each row adds controls to the one above. If the gap shrinks when emotions are added, read that as a possible "
           "mechanism (politics, then anger, then removal), not as a failed check; the emotion scores are provisional.", scrambled)


def fig_error(fg, path: Path, scrambled: bool) -> bool:
    import matplotlib.pyplot as plt
    show = ["partisan", "elections", "international", "identity", "policy", "cultural"]
    d = fg[(fg["test"] == "Test 1") & (fg["lean_sd"] == 0) & (fg["shared_cues"] == 0) & fg["type"].isin(show)]
    st = present(d) if len(d) else []
    if not st:
        return False
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.4), sharex=True, sharey=True, gridspec_kw={"wspace": 0.08, "hspace": 0.28})
    for ax, ty in zip(axes.flat, show):
        for s in st:
            g = d[(d["type"] == ty) & (d["standard"] == s)].sort_values("reliability")
            c, mk = LOOK[s]
            ax.fill_between(g["reliability"], np.exp(g["corrected_low"]), np.exp(g["corrected_high"]), color=c, alpha=0.18, lw=0)
            ax.plot(g["reliability"], np.exp(g["corrected_gap"]), color=c, marker=mk, ms=3.5, lw=1.3, label=s)
        ax.set_title(LABEL[ty])
    lo = float(np.exp(d["corrected_low"].min()))
    hi = float(np.exp(d["corrected_high"].max()))
    from matplotlib.ticker import NullLocator
    for ax in axes.flat:
        ax.set_yscale("log")
        ax.set_ylim(max(lo, 0.2) / 1.06, min(hi, 5) * 1.06)
        t = [v for v in (0.25, 0.5, 0.67, 1, 1.5, 2, 3, 4) if max(lo, 0.2) / 1.06 <= v <= min(hi, 5) * 1.06]
        ax.set_yticks(t, [f"{v:g}" for v in t])
        ax.yaxis.set_minor_locator(NullLocator())
        ax.axhline(1, color="#999999", lw=0.8, zorder=0)
        ax.set_xlim(0.27, 1.03)
        ax.set_xticks([0.4, 0.6, 0.8, 1.0])
    for ax in axes[1]:
        ax.set_xlabel("Assumed reliability")
    for ax in axes[:, 0]:
        ax.set_ylabel("Odds ratio, corrected")
    fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, 0.94), ncol=len(st))
    finish(fig, path, "The gap in Test 1 that is left after removing what noise in the incivility score would produce with no enforcement gap. "
           "Reliability 1 is the uncorrected gap. Bands: 95% bootstrap intervals over pairs. Assumes that the measure does not lean on "
           "political content and shares no errors with moderators; 1_false_gap.csv varies both.", scrambled)
    return True


# --------------------------------------------------------------------------- LaTeX
def half_up(x: float, k: int) -> str:
    m = 10**k
    return f"{math.copysign(math.floor(abs(x) * m + 0.5 + 1e-9) / m, x):.{k}f}"


def camel(s: str) -> str:
    return "".join(w.capitalize() for w in "".join(c if c.isalpha() else " " for c in s).split())


def write_tex(t1, t2, fg, tex: Path, scrambled: bool) -> None:
    (tex / "tables").mkdir(parents=True, exist_ok=True)
    st = present(t1, t2)
    head = "% Written by scripts/10d_figures_tables.py. Do not edit by hand." + (" SCRAMBLED DATA." if scrambled else "") + "\n"
    out = [head]

    def macro(name, value):
        out.append(f"\\newcommand{{\\{name}}}{{{value}}}\n")
    for tag, t in (("TestOne", t1), ("TestTwo", t2)):
        macro(f"n{tag}Pairs", f"{int(t['pairs'].max()):,}")
        for s in st:
            for _, r in t[(t["model"] == "M1") & (t["standard"] == s) & t["term"].isin(LABEL)].iterrows():
                if r["coef"] != r["coef"]:
                    continue
                k = f"{tag}{camel(s.replace('Rule 2', ''))}{camel(r['term'])}"
                macro(f"or{k}", half_up(math.exp(r["coef"]), 2))
                macro(f"orLow{k}", half_up(math.exp(r["ci_low"]), 2))
                macro(f"orHigh{k}", half_up(math.exp(r["ci_high"]), 2))
    (tex / "numbers_tests.tex").write_text("".join(out), encoding="utf-8")

    def cell(t, model, s, term):
        r = t[(t["model"] == model) & (t["standard"] == s) & (t["term"] == term)]
        if r.empty or r["coef"].isna().all():
            return "--"
        r = r.iloc[0]
        return f"{half_up(math.exp(r['coef']), 2)} [{half_up(math.exp(r['ci_low']), 2)}, {half_up(math.exp(r['ci_high']), 2)}]"

    def tabular(cols, rows, path):
        body = [head, f"\\begin{{tabular}}{{l{'c' * len(cols)}}}\n\\toprule\n", " & " + " & ".join(cols) + " \\\\\n\\midrule\n"]
        body += [" & ".join(r) + " \\\\\n" for r in rows] + ["\\bottomrule\n\\end{tabular}\n"]
        path.write_text("".join(body), encoding="utf-8")
    terms = TYPES + [("score", "Incivility score (SD)"), ("log_words", "Length (log words)")]
    tabular([f"{a}: {s}" for a in ("Test 1", "Test 2") for s in st],
            [[n] + [cell(t, "M1", s, k) for t in (t1, t2) for s in st] for k, n in terms]
            + [["Pairs"] + [f"{int(t.loc[(t['model'] == 'M1') & (t['standard'] == s), 'pairs'].max()):,}"
                            if ((t["model"] == "M1") & (t["standard"] == s)).any() else "--" for t in (t1, t2) for s in st]],
            tex / "tables" / "tests_main.tex")
    if st:
        tabular([n for _, n in STEPS], [[n] + [cell(t1, m, "none" if m == "M0" else st[-1], k) for m, _ in STEPS]
                                        for k, n in TYPES + [("score", f"{st[-1]} (SD)"), ("log_words", "Length (log words)"), ("speakers", "Speakers")]],
                tex / "tables" / "tests_steps.tex")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--shuffle", action="store_true", help="draw from the scrambled output of 10b and 10c")
    ap.add_argument("--tests", help="folder with 10b's tables (default: the newest run)")
    ap.add_argument("--error", help="folder with 10c's tables (default: the newest run)")
    ap.add_argument("--label", default="")
    args = ap.parse_args()
    local, desc = REPO / "measures" / "local", REPO / "descriptive_results"
    tests = Path(args.tests) if args.tests else local / "tests_cga_shuffled" if args.shuffle else desc / "tests_cga" / "latest"
    error = Path(args.error) if args.error else local / "measurement_error_shuffled" if args.shuffle else desc / "measurement_error" / "latest"
    if not (tests / "1_test1.csv").exists():
        raise SystemExit(f"No tables in {tests}: run 10b first" + (" with --shuffle." if args.shuffle else " (it opens once the ratings are done)."))
    t1, t2 = pd.read_csv(tests / "1_test1.csv"), pd.read_csv(tests / "2_test2.csv")
    if not present(t1, t2):
        raise SystemExit("No incivility scores in 10b's tables yet: run 8b, then 10b.")
    run = None
    if args.shuffle:
        figs = tex = local / "tests_figures_shuffled"
        figs.mkdir(parents=True, exist_ok=True)
    else:
        run = results_io.Run("tests_cga_figures", args.label, figures=True)
        figs, tex = run.figures, REPO / "tex_outputs"
    style()
    fig_gap(t1, t2, figs / "1_enforcement_gap.png", args.shuffle)
    if (tests / "0_test0.csv").exists():
        fig_lean(pd.read_csv(tests / "0_test0.csv"), figs / "2_measure_lean.png", args.shuffle)
    fig_steps(t1, figs / "3_model_steps.png", args.shuffle)
    p = error / "1_false_gap.csv"
    fg = pd.read_csv(p) if p.exists() and p.stat().st_size > 5 else pd.DataFrame()
    if fg.empty or not fig_error(fg, figs / "4_measurement_error.png", args.shuffle):
        print("  no figure 4: 10c has no corrected gaps for Test 1")
    write_tex(t1, t2, fg, tex, args.shuffle)
    if run:
        run.finish(inputs={"test1": tests / "1_test1.csv", "test2": tests / "2_test2.csv", "false_gap": p})
    print(f"Figures -> {figs}; LaTeX -> {tex}")


if __name__ == "__main__":
    main()
