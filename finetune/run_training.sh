#!/usr/bin/env bash
# Train the invoice QLoRA adapter on a Nebius AI Cloud GPU VM.
# Untested template — adapt paths/versions to your VM. Run from the finetune/ folder.
set -euo pipefail
cd "$(dirname "$0")"

echo "== GPU sanity check =="
nvidia-smi
python -c "import torch; assert torch.cuda.is_available(), 'CUDA not available'; print('GPU:', torch.cuda.get_device_name(0))"

echo "== Dataset check =="
test -s ../data/train.jsonl || { echo "ERROR: ../data/train.jsonl missing or empty"; exit 1; }
wc -l ../data/*.jsonl

echo "== Preflight: 10-step dry run =="
accelerate launch -m axolotl.cli.train qlora.yml --max_steps 10 --output_dir ./out-dryrun
rm -rf ./out-dryrun

echo "== Full training run =="
accelerate launch -m axolotl.cli.train qlora.yml

echo "== Done. Adapter in ./out-invoice-qlora =="
echo "Next: serve it (serve_vllm.sh or Token Factory), then run ../eval/evaluate.py"
