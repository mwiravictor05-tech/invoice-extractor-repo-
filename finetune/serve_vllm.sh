#!/usr/bin/env bash
# Serve base model + the trained LoRA adapter from ONE vLLM server (OpenAI-compatible).
# Exposes two model ids so base vs. tuned share a single endpoint:
#   qwen-base      -> the base model
#   invoice-tuned  -> base + your LoRA adapter
# Untested template — adapt to your vLLM version. Run on the GPU VM from the finetune/ folder.
set -euo pipefail
cd "$(dirname "$0")"

BASE_MODEL="${BASE_MODEL:-Qwen/Qwen2.5-7B-Instruct}"
ADAPTER_DIR="${ADAPTER_DIR:-./out-invoice-qlora}"
PORT="${PORT:-8001}"
MAX_LORA_RANK="${MAX_LORA_RANK:-16}"   # must be >= lora_r in qlora.yml

test -f "$ADAPTER_DIR/adapter_config.json" || {
  echo "ERROR: no adapter_config.json in $ADAPTER_DIR — train first (run_training.sh)"; exit 1; }

pip install "vllm>=0.5" >/dev/null

echo "Serving $BASE_MODEL (as qwen-base) + adapter $ADAPTER_DIR (as invoice-tuned) on :$PORT"
exec python -m vllm.entrypoints.openai.api_server \
  --model "$BASE_MODEL" \
  --served-model-name qwen-base \
  --enable-lora \
  --lora-modules "invoice-tuned=$ADAPTER_DIR" \
  --max-lora-rank "$MAX_LORA_RANK" \
  --max-model-len 4096 \
  --host 0.0.0.0 \
  --port "$PORT"
