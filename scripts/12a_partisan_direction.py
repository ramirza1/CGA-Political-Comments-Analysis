"""12a_partisan_direction.py: which side is a partisan comment about, and does it criticize or support it?
(codebook and open choices: docs/partisan_direction/codebook.md)

Three steps, for comments of type `partisan` (10a):
  --hand-sample   150 CGA comments to code by hand first, blind to removal and to the model's codes
  --classify      code comments with a language model (Anthropic API), using the prompt and schema v0
  --agreement     compare the two

--classify sends comment text to an outside service. It is meant for CGA, which is public. For our own r/CMV data, check
the IRB protocol and Reddit's terms first; the script asks for --confirm-text-may-leave with any other input.
The key is read from ANTHROPIC_API_KEY or from .env in the repo root (gitignored). Never paste it anywhere else.

Usage (from the repo root):
  python scripts/12a_partisan_direction.py --hand-sample
  python scripts/12a_partisan_direction.py --classify --only-hand-sample        # the 150, once hand-coded
  python scripts/12a_partisan_direction.py --agreement
  python scripts/12a_partisan_direction.py --classify --roles final [--limit 20] [--dry-run]
Needs: pandas, numpy, pyreadr, requests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import results_io

REPO = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
PROMPT = REPO / "docs" / "partisan_direction" / "LLM_Prompt_partisan_direction_v0.md"
SCHEMA = REPO / "config" / "partisan_direction" / "llm_schema_partisan_direction_v0.json"
LOCAL = REPO / "measures" / "local"
HAND, KEY = LOCAL / "partisan_direction_hand.csv", LOCAL / "partisan_direction_hand_key.csv"
FIELDS = ["left_side", "right_side", "criticized", "labels_user"]
STANCES = ["critical", "supportive", "mixed", "neutral", "not_mentioned"]


def cga_partisan(prepped: Path, types: Path) -> pd.DataFrame:
    """Partisan comments that end or open a path, with the comment they reply to."""
    import pyreadr
    t = pyreadr.read_r(prepped / "comments_text_clean.rds")[None][["comment_id", "conversation_id", "pair_key", "thread_depth", "text_own"]]
    e = pyreadr.read_r(prepped / "comments_enriched.rds")[None][["comment_id", "reply_to"]]
    d = t.merge(e, on="comment_id").merge(pd.read_csv(types, dtype=str, keep_default_na=False), on="comment_id")
    text = dict(zip(d["comment_id"], d["text_own"].fillna("")))
    last = d.groupby("conversation_id")["thread_depth"].transform("max")
    d["role"] = np.where(d["thread_depth"].eq(last), "final", np.where(d["thread_depth"].eq(0), "opener", ""))
    d = d[d["role"].ne("") & d["type"].eq("partisan")].copy()
    d["text"] = d["text_own"].fillna("").str.strip()
    d["parent_text"] = d["reply_to"].map(text).fillna("")
    return d[d["text"].ne("")]


def hand_sample(d: pd.DataFrame, n: int, seed: int) -> None:
    if HAND.exists():
        raise SystemExit(f"{HAND.name} exists and may hold codes: not overwritten.")
    d = d.drop_duplicates("pair_key").copy()
    # spread over how the side is named, so that politicians do not crowd out parties and camps
    d["stratum"] = np.where(d["names"].str.contains("party"), "party", np.where(d["names"].str.contains("camp"), "camp", "politician"))
    s = pd.concat([g.sample(min(n // 3, len(g)), random_state=seed) for _, g in d.groupby("stratum")]).sample(frac=1, random_state=seed)
    HAND.parent.mkdir(parents=True, exist_ok=True)
    s.assign(**{f: "" for f in FIELDS}, note="")[["comment_id", "parent_text", "text", *FIELDS, "note"]].to_csv(HAND, index=False, encoding="utf-8-sig")
    s[["comment_id", "role", "stratum", "names"]].to_csv(KEY, index=False)
    print(f"{len(s)} comments to code -> {HAND}")


def api_key() -> str:
    k = os.environ.get("ANTHROPIC_API_KEY", "")
    env = REPO / ".env"
    if not k and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("ANTHROPIC_API_KEY="):
                k = line.split("=", 1)[1].strip().strip("\"'")
    if not k:
        raise SystemExit("No ANTHROPIC_API_KEY in the environment or in .env (repo root).")
    return k


def parse(content: str) -> dict:
    """The model's JSON, checked against the schema's values."""
    x = json.loads(content)
    props = json.loads(SCHEMA.read_text(encoding="utf-8"))["schema"]["properties"]
    for f in FIELDS:
        ok = isinstance(x[f], bool) if props[f]["type"] == "boolean" else x[f] in props[f]["enum"]
        if not ok:
            raise ValueError(f"{f}: {x[f]!r}")
    return {f: x[f] for f in FIELDS}


def classify(d: pd.DataFrame, args) -> None:
    prompt, schema = PROMPT.read_text(encoding="utf-8"), json.loads(SCHEMA.read_text(encoding="utf-8"))
    version = hashlib.md5((prompt + json.dumps(schema)).encode("utf-8")).hexdigest()[:10]
    out = Path(args.out) if args.out else REPO / "measures" / "partisan_direction_v0" / f"{args.model}_{version}.csv"
    done = set(pd.read_csv(out, usecols=["comment_id"])["comment_id"].astype(str)) if out.exists() else set()
    todo = d[~d["comment_id"].astype(str).isin(done)]
    todo = todo.head(args.limit) if args.limit else todo
    chars = len(prompt) + todo["text"].str.len().mean() + todo["parent_text"].str.len().clip(upper=args.max_parent_chars).mean() if len(todo) else 0
    cost = len(todo) * (chars / 4 * args.price_in + 60 * args.price_out) / 1e6
    print(f"{len(todo):,} comments to code ({len(done):,} done); {args.model}; prompt version {version}; at most about ${cost:.2f}")
    if args.dry_run or todo.empty:
        return
    import requests
    head = {"x-api-key": api_key(), "anthropic-version": "2023-06-01"}

    def one(row) -> dict:
        msg = json.dumps({"text": row.text, "parent_text": row.parent_text[:args.max_parent_chars] or None}, ensure_ascii=False)
        body = {"model": args.model, "max_tokens": 500,
                "system": [{"type": "text", "text": prompt, "cache_control": {"type": "ephemeral"}}],
                "messages": [{"role": "user", "content": msg}],
                "output_config": {"format": {"type": "json_schema", "schema": schema["schema"]}}}
        err = ""
        for i in range(5):
            try:
                r = requests.post("https://api.anthropic.com/v1/messages", headers=head, json=body, timeout=120)
                if r.status_code == 200:
                    b = r.json()
                    return {"comment_id": row.comment_id, **parse("".join(c["text"] for c in b["content"] if c["type"] == "text")), "error": ""}
                err = f"HTTP {r.status_code}: {r.json().get('error', {}).get('message', '')[:150]}"
                if r.status_code not in (408, 429, 500, 502, 503, 504, 529):
                    break
            except (requests.RequestException, ValueError, KeyError) as e:
                err = f"{type(e).__name__}: {e}"[:150]
            time.sleep(min(60, 3 * 2**i))
        return {"comment_id": row.comment_id, "error": err}

    out.parent.mkdir(parents=True, exist_ok=True)
    rows = list(todo.itertuples(index=False))
    first = one(rows[0])  # fail early on a wrong key or model name
    if first["error"]:
        raise SystemExit(f"First request failed: {first['error']}")
    n_err, results = 0, [first]
    with ThreadPoolExecutor(args.workers) as pool:
        for i, x in enumerate(pool.map(one, rows[1:]), start=2):
            results.append(x)
            if len(results) >= 50 or i == len(rows):
                n_err += save(results, out)
                results = []
                print(f"\r  {i:,}/{len(rows):,}", end="", flush=True)
    if results:
        n_err += save(results, out)
    out.with_suffix(".json").write_text(json.dumps({"model": args.model, "prompt": PROMPT.name, "schema": SCHEMA.name, "version": version,
                                                    "finished": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=2))
    print(f"\nCodes -> {out}" + (f"; {n_err} failed, run again to retry them" if n_err else ""))


def save(results: list[dict], out: Path) -> int:
    ok = [x for x in results if not x["error"]]
    if ok:
        pd.DataFrame(ok)[["comment_id", *FIELDS]].to_csv(out, mode="a", header=not out.exists(), index=False)
    return len(results) - len(ok)


def kappa(a: pd.Series, b: pd.Series) -> float:
    p = (a == b).mean()
    e = sum((a == v).mean() * (b == v).mean() for v in set(a) | set(b))
    return (p - e) / (1 - e) if e < 1 else np.nan


def macro_f1(truth: pd.Series, pred: pd.Series) -> float:
    f = []
    for v in sorted(set(truth)):
        tp = ((truth == v) & (pred == v)).sum()
        f.append(2 * tp / ((truth == v).sum() + (pred == v).sum()))
    return float(np.mean(f))


def agreement(codes: Path, label: str) -> None:
    h = pd.read_csv(HAND, encoding="utf-8-sig", dtype=str, keep_default_na=False).set_index("comment_id")
    h[FIELDS] = h[FIELDS].apply(lambda s: s.str.strip().str.lower().str.replace(r"[\s-]+", "_", regex=True))
    h["labels_user"] = h["labels_user"].map({"true": "true", "yes": "true", "y": "true", "false": "false", "no": "false", "n": "false"}).fillna("")
    blank = int((h[FIELDS] == "").any(axis=1).sum())
    odd = sorted(set(h["left_side"]) | set(h["right_side"]) - {""}) if not blank else []
    if blank:
        raise SystemExit(f"{blank} of {len(h)} hand-coded comments have an empty or unknown code. Finish them first.")
    if set(odd) - set(STANCES):
        raise SystemExit(f"Unknown stance codes: {sorted(set(odd) - set(STANCES))}")
    m = pd.read_csv(codes, dtype=str, keep_default_na=False).drop_duplicates("comment_id").set_index("comment_id")
    m["labels_user"] = m["labels_user"].str.lower()
    both = h.index.intersection(m.index)
    if len(both) < len(h):
        print(f"  only {len(both)} of {len(h)} hand-coded comments have model codes")
    rows = []
    for f in FIELDS:
        a, b = h.loc[both, f], m.loc[both, f]
        rows.append({"field": f, "n": len(both), "agreement": (a == b).mean(), "kappa": kappa(a, b), "macro_f1": macro_f1(a, b)})
    crit = {}
    for f in ("left_side", "right_side"):
        a, b = h.loc[both, f].isin(["critical", "mixed"]), m.loc[both, f].isin(["critical", "mixed"])
        crit[f] = (a, b)
        rows.append({"field": f"{f}: criticized or not", "n": len(both), "agreement": (a == b).mean(), "kappa": kappa(a, b),
                     "precision": (a & b).sum() / max(b.sum(), 1), "recall": (a & b).sum() / max(a.sum(), 1)})
    run = results_io.Run("partisan_direction_check", label)
    pd.DataFrame(rows).round(3).to_csv(run.tables / "1_agreement.csv", index=False)
    pd.concat({f: pd.crosstab(h.loc[both, f], m.loc[both, f]) for f in ("left_side", "right_side")}).fillna(0).astype(int).to_csv(run.tables / "2_confusion.csv")
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    run.finish(inputs={"codes": codes, "hand": HAND})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--hand-sample", action="store_true")
    ap.add_argument("--classify", action="store_true")
    ap.add_argument("--agreement", action="store_true")
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--only-hand-sample", action="store_true", help="classify only the hand-coded comments")
    ap.add_argument("--roles", nargs="+", choices=["final", "opener"], default=["final"])
    ap.add_argument("--input", help="CSV with comment_id, text and parent_text, in place of CGA")
    ap.add_argument("--confirm-text-may-leave", action="store_true", help="required with --input: IRB and Reddit terms checked")
    ap.add_argument("--codes", help="--agreement: the model's codes (default: the newest file in measures/partisan_direction_v0)")
    ap.add_argument("--model", default="claude-haiku-5-5", help="the model chosen for the AI discourse project")
    ap.add_argument("--price-in", type=float, default=0.1, help="$ per million input tokens (AI project's table, Dec 2026)")
    ap.add_argument("--price-out", type=float, default=0.5)
    ap.add_argument("--max-parent-chars", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--label", default="")
    ap.add_argument("--prepped", default=str(REPO / "prepped_data_anonymized"))
    ap.add_argument("--types", default=str(REPO / "measures" / "politicization_types_cga_v1.csv"))
    ap.add_argument("--seed", type=int, default=2212)
    args = ap.parse_args()
    if args.hand_sample + args.classify + args.agreement != 1:
        raise SystemExit("Choose one of --hand-sample, --classify, --agreement.")
    if args.agreement:
        found = sorted((REPO / "measures" / "partisan_direction_v0").glob("*.csv"), key=lambda p: p.stat().st_mtime)
        if not args.codes and not found:
            raise SystemExit("No model codes yet: run --classify --only-hand-sample first.")
        return agreement(Path(args.codes) if args.codes else found[-1], args.label)
    if args.input:
        if args.classify and not args.confirm_text_may_leave:
            raise SystemExit("--input is sent to an outside service. Check the IRB protocol and Reddit's terms, then add --confirm-text-may-leave.")
        d = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    else:
        d = cga_partisan(Path(args.prepped), Path(args.types))
    if args.hand_sample:
        return hand_sample(d, args.n, args.seed)
    if args.only_hand_sample:
        h = pd.read_csv(HAND, encoding="utf-8-sig", dtype=str, keep_default_na=False)
        d = d[d["comment_id"].isin(h["comment_id"])]
    elif not args.input:
        d = d[d["role"].isin(args.roles)]
    classify(d, args)


if __name__ == "__main__":
    main()
