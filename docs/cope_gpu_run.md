# Running CoPE on a rented GPU (22 Dec 2026)

CoPE-B-A4B needs one GPU with 80 GB of memory, so it runs on a machine rented by the hour. Everything is in `scripts/cloud/run_cope.sh`. Only CGA is used; it is public and in this repo, so nothing has to be uploaded. **Not yet run.**

## Before you rent (free)

1. **Compare the prompt.** Open the model card (huggingface.co/zentropi-ai/cope-b-a4b) next to `COPE_TEMPLATE` in `scripts/8b_run_benchmarks.py`. The order and headings match (checked 22 Dec); the exact wording and line breaks still need a look by eye.
2. **Read the policy once more:** `config/benchmarks/cope_policy_cmv_rule2_v0.md`. Any change after the full run means paying for the run again. Do not tune it to match the moderators' decisions: those are the outcome.
3. **Finish the 200 hand ratings** before looking at any CoPE score. The run itself can happen earlier, if the files stay closed.

## The run

1. Rent one **H100 or A100 with 80 GB**, on demand, with a recent Ubuntu + CUDA image and **at least 120 GB of disk**. RunPod and Lambda were about $1.40 to $3 an hour in December 2026; check the current price.
2. In the machine's terminal:

   ```bash
   git clone https://github.com/ramirza1/CGA-Political-Comments-Analysis
   cd CGA-Political-Comments-Analysis
   bash scripts/cloud/run_cope.sh pilot
   ```

   The first run also installs packages and downloads 52 GB, which takes 20 to 40 minutes. It ends with a short check: every label should be 0 or 1, and no score missing.
3. If the check is clean: `bash scripts/cloud/run_cope.sh full` (56,430 comments).
4. Optional, while the machine is there: `bash scripts/cloud/run_cope.sh debate` scores the same comments with DEBATE, which takes days on the laptop.
5. **Download `cope_results.tar.gz`, open it to check, then shut the machine down.** Stopping is not always enough: delete it, or the disk keeps costing money.
6. Unpack it in the repo folder on the laptop. Scores land in `measures/benchmarks_v1/`, where `10b` and `10c` find them.

**Cost:** estimated at one to two hours in all, so roughly $5 to $15. Time the pilot before the full run.

## After the run

- For the 200 validation comments, copy the scores to where `8d` looks:

  ```powershell
  python -c "import pandas as pd; k=pd.read_csv('measures/local/validation_cga_key.csv').comment_id; d=pd.read_csv('measures/benchmarks_v1/cope_scores.csv'); d[d.comment_id.isin(k)].to_csv('measures/local/validation_scores/cope_scores.csv', index=False)"
  ```

- **Cross-check with Zentropi's own service:** put some of the same comments through zentropi.ai with the same policy and compare labels. If they often differ, the prompt or settings are off.
- CoPE's scores need calibrating before any cut-off is used; the tests use the graded score, not a cut-off.
- Record the model revision and policy hash from `cope_run.json` in the paper, and send Zentropi the draft first (`measurement_and_analysis_plan.md` §6).

## Study 3

The same script would work for our own r/CMV data, but **the text would leave the laptop**. Check the IRB protocol and Reddit's terms first. The university's CIND cluster, if it has an 80 GB GPU, would avoid the question.
