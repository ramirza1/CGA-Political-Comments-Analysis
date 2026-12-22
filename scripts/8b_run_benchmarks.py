"""8b_run_benchmarks.py: off-the-shelf benchmark classifiers for the incivility paper.

Scores each text in the input CSV (columns: comment_id, text) with one or more of:
  debate     Political DEBATE (Burnham et al.): entailment probability for each
             hypothesis in config/benchmarks/debate_hypotheses_v1.csv           CPU or laptop GPU
  goemotions GoEmotions classifier (SamLowe/roberta-base-go_emotions): 28 emotion
             probabilities. Contempt is read from `disgust`, as in paper 1.  CPU
  detoxify   Detoxify 'unbiased' (trained on Civil Comments with identity-bias
             mitigation): toxicity, insult, threat, identity attack, ...    CPU
  cope       Zentropi CoPE-B-A4B with the Rule 2 policy: probability of a violation,
             from the logprobs of the single output token.   Needs an ~80 GB GPU (vLLM)

Each model writes <outdir>/<model>_scores.csv plus <model>_run.json (model id,
revision, settings, hash of the policy or hypotheses, date, counts). Runs resume:
comment_ids already scored are skipped. Use a new --outdir when the policy or hypotheses change.

Usage:
  python scripts/8b_run_benchmarks.py --input measures/cga_texts_v0.csv --outdir measures/benchmarks_v1 \
      --models detoxify goemotions debate --roles final [--limit 200] [--device cuda|mps|cpu]
  python scripts/8b_run_benchmarks.py ... --models cope            # on a GPU machine with vLLM
  python scripts/8b_run_benchmarks.py ... --dry-run                # checks inputs and config only

Needs: pandas; torch + transformers (debate, goemotions); detoxify; vllm (cope).
STATUS: detoxify, goemotions and debate ran on 200 comments on a Windows laptop's CPU, 22 Dec 2026 (3, 2 and
33 minutes, before texts were sorted by length). cope has not been run.
"""
import argparse
import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DEBATE_DEFAULT = "mlburnham/Political_DEBATE_ModernBERT_large_v1.0"
GOEMO_DEFAULT = "SamLowe/roberta-base-go_emotions"
COPE_DEFAULT = "zentropi-ai/cope-b-a4b"

# From the CoPE-B-A4B model card (checked 18 Dec 2026 via a stored copy): the instruction line,
# then POLICY and CONTENT sections, each heading underlined with "=", sent as one user turn
# through the Gemma chat template with the generation prompt; no INSTRUCTIONS header or ANSWER
# footer. TODO: compare character by character with Zentropi's Colab before the real run.
COPE_TEMPLATE = (
    "Examine the given POLICY and determine if the given CONTENT meets the criteria for ANY of "
    "the LABELS. Answer \"1\" if yes, and \"0\" if no.\n\n"
    "POLICY\n======\n\n{policy}\n\n"
    "CONTENT\n=======\n\n{content}\n"
)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def pick_device(requested: str | None) -> str:
    if requested:
        return requested
    import torch
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def todo_rows(df: pd.DataFrame, out_csv: Path) -> pd.DataFrame:
    if out_csv.exists():
        done = set(pd.read_csv(out_csv, usecols=["comment_id"])["comment_id"])
        return df[~df["comment_id"].isin(done)]
    return df


def append(out_csv: Path, rows: pd.DataFrame) -> None:
    rows.to_csv(out_csv, mode="a", header=not out_csv.exists(), index=False)


def write_meta(outdir: Path, model: str, meta: dict) -> None:
    meta = {"model_key": model, "finished_utc": datetime.now(timezone.utc).isoformat(), **meta}
    (outdir / f"{model}_run.json").write_text(json.dumps(meta, indent=2))


def batches(df: pd.DataFrame, size: int):
    """Longest texts first, so that each batch holds texts of similar length and little is spent on padding.
    Prints progress; time left is judged by words, not texts, since long texts take longer."""
    words = df["text"].fillna("").str.split().str.len() + 10
    df = df.loc[words.sort_values(ascending=False, kind="stable").index]
    total, seen, t0, shown = float(words.sum()), 0.0, time.time(), 0.0
    for i in range(0, len(df), size):
        chunk = df.iloc[i:i + size]
        yield chunk
        seen += float(words.loc[chunk.index].sum())
        if time.time() - shown > 30 or i + size >= len(df):
            shown = time.time()
            left = (shown - t0) * (total - seen) / seen / 60
            print(f"\r   {min(i + size, len(df)):,}/{len(df):,} texts, about {left:,.0f} min left   ", end="", flush=True)
    print()


def model_revision(model) -> str | None:
    return getattr(getattr(model, "config", None), "_commit_hash", None)


# ---------------------------------------------------------------- Political DEBATE
def run_debate(df, outdir, args):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    hyps = pd.read_csv(args.hypotheses)
    out_csv = outdir / "debate_scores.csv"
    todo = todo_rows(df, out_csv)
    device = pick_device(args.device)
    tok = AutoTokenizer.from_pretrained(args.debate_model)
    model = AutoModelForSequenceClassification.from_pretrained(args.debate_model).to(device).eval()
    label2id = {k.lower(): v for k, v in model.config.label2id.items()}
    ent = next((v for k, v in label2id.items() if k.startswith("entail")), None)
    if ent is None:
        raise SystemExit(f"No entailment label in {args.debate_model}: {model.config.label2id}")

    n_trunc = 0
    for chunk in batches(todo, args.batch_size):
        texts = chunk["text"].fillna("").tolist()
        res = {"comment_id": chunk["comment_id"].tolist()}
        for _, h in hyps.iterrows():
            enc = tok(texts, [h["hypothesis"]] * len(texts), truncation="only_first",
                      max_length=args.debate_max_len, padding=True, return_tensors="pt").to(device)
            with torch.no_grad():
                probs = torch.softmax(model(**enc).logits.float(), dim=-1)[:, ent]
            res[f"debate_{h['hypothesis_id']}"] = probs.cpu().numpy().round(5)
        n_trunc += sum(len(tok(t, verbose=False)["input_ids"]) > args.debate_max_len for t in texts)
        append(out_csv, pd.DataFrame(res))
    write_meta(outdir, "debate", {
        "model": args.debate_model, "revision": model_revision(model), "device": device,
        "max_len": args.debate_max_len, "hypotheses_file": str(args.hypotheses),
        "hypotheses_sha": sha(Path(args.hypotheses).read_text()), "n_scored_this_run": len(todo),
        "n_truncated_this_run": int(n_trunc), "score": "softmax probability of the entailment label"})


# ---------------------------------------------------------------- GoEmotions
def run_goemotions(df, outdir, args):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    out_csv = outdir / "goemotions_scores.csv"
    todo = todo_rows(df, out_csv)
    device = pick_device(args.device)
    tok = AutoTokenizer.from_pretrained(args.goemo_model)
    model = AutoModelForSequenceClassification.from_pretrained(args.goemo_model).to(device).eval()
    labels = [model.config.id2label[i] for i in range(model.config.num_labels)]
    for chunk in batches(todo, args.batch_size):
        enc = tok(chunk["text"].fillna("").tolist(), truncation=True, max_length=512,
                  padding=True, return_tensors="pt").to(device)
        with torch.no_grad():
            probs = torch.sigmoid(model(**enc).logits.float()).cpu().numpy().round(5)
        rows = pd.DataFrame(probs, columns=[f"ge_{l}" for l in labels])
        rows.insert(0, "comment_id", chunk["comment_id"].tolist())
        append(out_csv, rows)
    write_meta(outdir, "goemotions", {
        "model": args.goemo_model, "revision": model_revision(model), "device": device,
        "n_scored_this_run": len(todo), "score": "sigmoid probability per label (multi-label)",
        "note": "Contempt is coded as disgust (ge_disgust), as in paper 1. Use per-label thresholds "
                "from the model card; never read probabilities as intensity."})


# ---------------------------------------------------------------- Detoxify
def run_detoxify(df, outdir, args):
    from detoxify import Detoxify

    out_csv = outdir / "detoxify_scores.csv"
    todo = todo_rows(df, out_csv)
    device = pick_device(args.device)
    model = Detoxify(args.detoxify_variant, device=device)
    for chunk in batches(todo, args.batch_size):
        preds = model.predict(chunk["text"].fillna("").tolist())
        rows = pd.DataFrame({f"tox_{k}": [round(float(x), 5) for x in v] for k, v in preds.items()})
        rows.insert(0, "comment_id", chunk["comment_id"].tolist())
        append(out_csv, rows)
    write_meta(outdir, "detoxify", {"model": f"detoxify-{args.detoxify_variant}", "device": device,
                                    "n_scored_this_run": len(todo)})


# ---------------------------------------------------------------- CoPE (vLLM)
def run_cope(df, outdir, args):
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams

    policy = Path(args.cope_policy).read_text(encoding="utf-8")
    out_csv = outdir / "cope_scores.csv"
    todo = todo_rows(df, out_csv)
    tok = AutoTokenizer.from_pretrained(args.cope_model)
    llm = LLM(model=args.cope_model, dtype="bfloat16", max_model_len=args.cope_max_len)
    params = SamplingParams(max_tokens=1, temperature=0.0, logprobs=20)

    def prompt(text: str) -> str:
        msg = [{"role": "user", "content": COPE_TEMPLATE.format(policy=policy, content=text)}]
        return tok.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)

    for chunk in batches(todo, args.batch_size):
        outs = llm.generate([prompt(t) for t in chunk["text"].fillna("")], params)
        labels, p1s = [], []
        for o in outs:
            comp = o.outputs[0]
            labels.append(comp.text.strip())
            lp = {}  # "1" and " 1" are different tokens but the same answer: add their probabilities
            for lp_obj in comp.logprobs[0].values():
                k = (lp_obj.decoded_token or "").strip()
                if k in ("0", "1"):
                    lp[k] = math.log(math.exp(lp.get(k, -math.inf)) + math.exp(lp_obj.logprob))
            if "0" in lp and "1" in lp:   # renormalise over the two valid answers
                p1s.append(round(math.exp(lp["1"]) / (math.exp(lp["0"]) + math.exp(lp["1"])), 5))
            elif "1" in lp:
                p1s.append(round(math.exp(lp["1"]), 5))
            elif "0" in lp:
                p1s.append(round(1 - math.exp(lp["0"]), 5))
            else:
                p1s.append(float("nan"))
        append(out_csv, pd.DataFrame({"comment_id": chunk["comment_id"].tolist(),
                                      "cope_label": labels, "cope_p_violation": p1s}))
    write_meta(outdir, "cope", {
        "model": args.cope_model, "policy_file": str(args.cope_policy), "policy_sha": sha(policy),
        "template_sha": sha(COPE_TEMPLATE), "n_scored_this_run": len(todo),
        "score": "P('1') renormalised over '0' and '1' from the first token's top-20 logprobs",
        "note": "Thresholds must be calibrated on hand-coded data (model card)."})


RUNNERS = {"debate": run_debate, "goemotions": run_goemotions, "detoxify": run_detoxify, "cope": run_cope}


def main() -> None:
    here = Path(__file__).resolve().parent.parent  # repo root (this script is in scripts/)
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", required=True, help="CSV with comment_id and text (from 8a)")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--models", nargs="+", choices=list(RUNNERS), required=True)
    ap.add_argument("--limit", type=int, help="score only the first N texts (pilot)")
    ap.add_argument("--roles", nargs="+", choices=["final", "opener", "parent"],
                    help="score only comments with these roles (needs 8a's roles column); final is what Test 1 uses")
    ap.add_argument("--device", help="cuda, mps or cpu (default: best available)")
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--hypotheses", default=str(here / "config/benchmarks/debate_hypotheses_v1.csv"))
    ap.add_argument("--debate-model", default=DEBATE_DEFAULT)
    ap.add_argument("--debate-max-len", type=int, default=1024)
    ap.add_argument("--goemo-model", default=GOEMO_DEFAULT)
    ap.add_argument("--detoxify-variant", default="unbiased")
    ap.add_argument("--cope-policy", default=str(here / "config/benchmarks/cope_policy_cmv_rule2_v0.md"))
    ap.add_argument("--cope-model", default=COPE_DEFAULT)
    ap.add_argument("--cope-max-len", type=int, default=16384)
    args = ap.parse_args()

    df = pd.read_csv(args.input, usecols=lambda c: c in {"comment_id", "text", "roles"})
    if not {"comment_id", "text"} <= set(df.columns):
        raise SystemExit("Input needs comment_id and text columns.")
    if df["comment_id"].duplicated().any():
        raise SystemExit("comment_id must be unique.")
    if args.roles:
        if "roles" not in df.columns:
            raise SystemExit("--roles needs the roles column of 8a's output.")
        df = df[[bool(set(str(x).split(";")) & set(args.roles)) for x in df["roles"]]]
    if args.limit:
        df = df.head(args.limit)
    hyps = pd.read_csv(args.hypotheses)
    policy = Path(args.cope_policy).read_text(encoding="utf-8")
    print(f"{len(df):,} texts; models: {', '.join(args.models)}")
    print(f"hypotheses ({sha(Path(args.hypotheses).read_text())}): {', '.join(hyps['hypothesis_id'])}")
    print(f"CoPE policy {Path(args.cope_policy).name} ({sha(policy)}), {len(policy.split()):,} words")
    if args.dry_run:
        return

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for m in args.models:
        t0 = time.time()
        print(f"-> {m}")
        RUNNERS[m](df, outdir, args)
        print(f"   done in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
