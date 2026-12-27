# GPU training runbook — fine-tune on Nebius AI Cloud

End-to-end: provision a GPU VM → train the QLoRA adapter → serve the tuned model → prove the
quality jump with the eval scoreboard → shut it all down. Steps marked **(docs)** have an exact
form that depends on the current Nebius console/CLI — confirm those in the Nebius docs; everything
else is copy-paste.

> **Cost discipline (read first):** GPU VMs bill for every hour (or second) they are *running*.
> A 7B QLoRA run here is short (minutes, not hours). **Stop or delete the VM the moment you're done.**
> See [Step 9](#step-9--shut-down-cost-control).

---

## Prerequisites
- Nebius Builder Program approved; **AI Cloud** credits available (approval can take up to 2 business days).
- An SSH public key ready to attach to the VM.
- Your dataset built locally: `data/train.jsonl`, `data/val.jsonl`, `data/eval.jsonl`
  (see [`../data/README.md`](../data/README.md)). You can build this while you wait for credits.

## What you'll produce
- `out-invoice-qlora/` — the trained LoRA adapter.
- A served **tuned** endpoint (Token Factory *or* self-hosted vLLM), both OpenAI-compatible.
- `results.json` + a markdown table: base vs. tuned on your held-out eval.

---

## Step 1 — Provision the GPU VM **(docs)**
In the Nebius AI Cloud console (or via the `nebius` CLI / Terraform):
- **GPU:** 1× **H100 80GB** (recommended) or 1× **L40S 48GB** — either handles 7B QLoRA comfortably.
- **Image:** an Ubuntu image with recent **NVIDIA driver + CUDA** preinstalled (a "CUDA" / "ML" base image), else you'll install drivers yourself.
- **Disk:** ~150–200 GB (base model weights + checkpoints).
- **SSH key:** attach yours so you can connect.

Note the VM's public IP.

## Step 2 — Connect and sanity-check the GPU
```bash
ssh ubuntu@<VM_IP>
nvidia-smi                 # must list your GPU + a CUDA version. If this fails, fix drivers before anything else.
python3 --version          # expect 3.10–3.11
```

## Step 3 — Set up the environment
```bash
# isolated env
python3 -m venv ~/venv && source ~/venv/bin/activate
pip install --upgrade pip

# PyTorch matching the VM's CUDA (see pytorch.org for the exact index-url for your CUDA) (docs)
pip install torch --index-url https://download.pytorch.org/whl/cu121

# Axolotl + training deps (follow Axolotl's current install notes; it pins compatible versions)
pip install "axolotl[flash-attn,deepspeed]" bitsandbytes accelerate datasets peft

python -c "import torch; print('CUDA ok:', torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```
If `flash-attn` fails to build, drop it from the install and set `flash_attention: false` in `qlora.yml`
(training still works, just a bit slower).

## Step 4 — Get your code + data onto the VM
```bash
# option A: clone your repo
git clone <YOUR_REPO_URL> invoice-extractor && cd invoice-extractor

# option B: copy just what training needs, from your laptop:
#   scp -r finetune data schema ubuntu@<VM_IP>:~/invoice-extractor/
```
Confirm `data/train.jsonl` is present and non-empty: `wc -l data/*.jsonl`.

## Step 5 — Preflight (a cheap 10-step dry run)
Catch config/data errors before you pay for a full run. Either set `max_steps: 10` temporarily in
`finetune/qlora.yml`, or (if your Axolotl supports CLI overrides) pass it:
```bash
cd finetune
accelerate launch -m axolotl.cli.train qlora.yml --max_steps 10 --output_dir ./out-dryrun
```
Expect: data loads, loss prints, no OOM. Delete `out-dryrun/` afterward. Then remove `max_steps`.

## Step 6 — Train
```bash
cd ~/invoice-extractor/finetune
tmux new -s train            # so the run survives an SSH drop; reattach with: tmux attach -t train
accelerate launch -m axolotl.cli.train qlora.yml
```
Or just run `bash run_training.sh` (does the sanity check, dry run, and full train in order).

**Watch, in a second shell:**
```bash
watch -n 5 nvidia-smi        # GPU should be busy; VRAM well under capacity
```
**What good looks like:** training loss trends down and **eval loss** (printed `evals_per_epoch: 2`)
drops over the 3 epochs without climbing back up (climbing = overfitting → fewer epochs or more data).
A 7B QLoRA on ~1k packed examples is typically **minutes to ~30 min** on an H100.

## Step 7 — Serve the tuned model
Two valid paths — **both keep your workload on Nebius** and are OpenAI-compatible, so
`eval/evaluate.py` and the demo app work unchanged.

### Path A — Nebius Token Factory (preferred for the "served on Token Factory" story) **(docs)**
Check whether Token Factory supports **deploying your fine-tuned weights / LoRA adapter** (and/or
managed fine-tuning). If so, upload/deploy per its docs, note the served **model id**, and point:
```
NEBIUS_BASE_URL = <Token Factory base URL>
TUNED_MODEL     = <your deployed model id>
BASE_MODEL      = Qwen/Qwen2.5-7B-Instruct
```

### Path B — Self-host on this AI Cloud GPU with vLLM (no merge needed)
Serve the base model **and** your LoRA adapter from one server — it exposes both as separate model
ids, so base vs. tuned share one endpoint:
```bash
bash serve_vllm.sh            # see the script; serves base as "qwen-base", adapter as "invoice-tuned"
```
Then point the eval/app at the VM:
```
NEBIUS_BASE_URL = http://<VM_IP>:8001/v1
NEBIUS_API_KEY  = any-nonempty-string      # vLLM doesn't check it by default
BASE_MODEL      = qwen-base
TUNED_MODEL     = invoice-tuned
```
(To produce standalone merged weights instead — e.g. for upload — run
`accelerate launch -m axolotl.cli.merge_lora qlora.yml --lora_model_dir ./out-invoice-qlora`.)

## Step 8 — Score it (your money table)
From your machine or the VM, with the env above set:
```bash
cd eval
pip install -r requirements.txt
python evaluate.py --eval ../data/eval.jsonl --base "$BASE_MODEL" --tuned "$TUNED_MODEL"
```
Prints the base-vs-tuned table and writes `results.json`. **Screenshot this for the video.**

## Step 9 — Shut down (cost control)
```bash
# stop training/serving first (Ctrl-C in the tmux panes), then in the Nebius console/CLI:  (docs)
#   STOP the VM if you'll reuse it soon, or DELETE it if you're done.
```
Deleting the VM also frees its disk. Don't leave a GPU idling overnight.

---

## Troubleshooting
| Symptom | Fix |
|---|---|
| **CUDA out of memory** | In `qlora.yml`: lower `micro_batch_size` to 1, then `sequence_len` to 2048; keep `gradient_checkpointing: true`; try `sample_packing: false`. |
| **`flash-attn` won't build** | Remove it from the pip install and set `flash_attention: false`. |
| **Training uses CPU / very slow** | `torch.cuda.is_available()` is False → PyTorch/CUDA mismatch (reinstall torch for the VM's CUDA). |
| **Loss is NaN / won't drop** | Lower `learning_rate` to `1e-4`; confirm chat template matches the base model (`chat_template: qwen` for Qwen). |
| **Tuned ≈ base on eval** | Data too easy/small or too few epochs → add harder examples, raise `num_epochs` to 4–5, verify `data/eval.jsonl` is genuinely held out. |
| **Model emits prose, not JSON** | Keep the strict system prompt; add more examples; consider constrained/JSON decoding at serve time. |
| **vLLM: adapter not found** | Check `--lora-modules name=path` points at the adapter dir containing `adapter_config.json`. |
