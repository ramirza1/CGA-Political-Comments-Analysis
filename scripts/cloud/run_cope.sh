#!/usr/bin/env bash
# Score CGA with CoPE on a rented GPU machine. Guide: docs/cope_gpu_run.md
# Usage, from the repo root on the rented machine:
#   bash scripts/cloud/run_cope.sh pilot            # 200 final comments, times the run
#   bash scripts/cloud/run_cope.sh full             # every final comment, opener and parent
#   bash scripts/cloud/run_cope.sh debate           # optional: DEBATE for the same comments, while the GPU is there
# Runs resume where they stopped. Only CGA is used: it is public and already in this repo.
set -euo pipefail

STEP="${1:-}"
case "$STEP" in pilot|full|debate) ;; *) echo "Usage: bash scripts/cloud/run_cope.sh pilot|full|debate"; exit 1 ;; esac
[ -f scripts/8b_run_benchmarks.py ] || { echo "Run this from the repo root."; exit 1; }

command -v nvidia-smi >/dev/null || { echo "No NVIDIA GPU found."; exit 1; }
MEM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | sort -n | tail -1)
FREE=$(df -BG --output=avail . | tail -1 | tr -dc '0-9')
echo "GPU memory: ${MEM} MiB; free disk: ${FREE} GB"
if [ "$STEP" != debate ] && [ "$MEM" -lt 75000 ]; then echo "CoPE needs one GPU with 80 GB (A100 or H100)."; exit 1; fi
if [ "$FREE" -lt 90 ]; then echo "Needs about 90 GB of free disk for the packages and the 52 GB model."; exit 1; fi

export HF_HOME="${HF_HOME:-$PWD/.hf_cache}"
if [ ! -d .venv_cope ]; then
  python3 -m venv .venv_cope
  .venv_cope/bin/pip install -q --upgrade pip
  .venv_cope/bin/pip install -q "vllm>=0.20.2" pandas pyreadr
fi
PY=.venv_cope/bin/python

TEXTS=measures/cga_texts_v0.csv
[ -f "$TEXTS" ] || $PY scripts/8a_export_cga_texts.py --out "$TEXTS"

START=$(date +%s)
case "$STEP" in
  pilot)  $PY scripts/8b_run_benchmarks.py --input "$TEXTS" --outdir measures/cope_pilot --models cope --roles final --limit 200 --batch-size 2000 ;;
  full)   $PY scripts/8b_run_benchmarks.py --input "$TEXTS" --outdir measures/benchmarks_v1 --models cope --batch-size 2000 ;;
  debate) $PY scripts/8b_run_benchmarks.py --input "$TEXTS" --outdir measures/benchmarks_v1_gpu --models debate --batch-size 64 ;;
esac
echo "Finished '$STEP' in $(( ($(date +%s) - START) / 60 )) minutes."

case "$STEP" in
  pilot) $PY - <<'PYEOF'
import pandas as pd
d = pd.read_csv("measures/cope_pilot/cope_scores.csv", dtype={"cope_label": str})
p = d["cope_p_violation"]
print(f"{len(d)} comments; labels other than 0 or 1: {(~d['cope_label'].isin(['0', '1'])).sum()}; missing scores: {p.isna().sum()}")
print(f"scores strictly between 0.01 and 0.99: {p.between(0.01, 0.99).mean():.0%}")
print("Both of the first two counts should be 0. If not, compare COPE_TEMPLATE in 8b with the model card before the full run.")
PYEOF
  ;;
  # shellcheck disable=SC2046
  *) tar czf cope_results.tar.gz $(ls measures/benchmarks_v1/cope_* measures/benchmarks_v1_gpu/debate_* 2>/dev/null)
     echo "Download cope_results.tar.gz, check that it opens, THEN shut the machine down (billing runs until you do)." ;;
esac
