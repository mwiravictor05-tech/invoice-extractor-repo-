#!/usr/bin/env python3
"""
Evaluate base vs. fine-tuned invoice-extraction models served on Nebius Token Factory.

Eval set (JSONL), one object per line:
  {"doc": "<raw invoice text>", "expected": { ...schema-valid ground-truth JSON... }}

Scores each model on valid-JSON rate and field-level accuracy (numeric + line-item aware,
via the shared scoring module). Writes results.json and prints a markdown table.

Usage:
  export NEBIUS_API_KEY=...
  export NEBIUS_BASE_URL=https://api.studio.nebius.com/v1   # confirm in Token Factory docs
  python evaluate.py --eval ../data/eval.jsonl \
      --base  Qwen/Qwen2.5-7B-Instruct \
      --tuned <your-tuned-model-id>
"""
import argparse
import json
import os
import sys
from statistics import mean

from openai import OpenAI

# shared scoring lives at repo root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scoring import extract_json, score_fields  # noqa: E402

SYSTEM = (
    "You are an invoice extraction engine. Return ONLY valid minified JSON matching the "
    "requested schema. No prose, no markdown fences."
)


def build_prompt(doc, schema_str):
    return (
        f"Extract the invoice fields as JSON matching this JSON Schema:\n{schema_str}\n\n"
        f"Invoice text:\n'''\n{doc}\n'''\n\nReturn only the JSON object."
    )


def run_model(client, model, doc, schema_str):
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": build_prompt(doc, schema_str)},
        ],
    )
    return resp.choices[0].message.content


def evaluate(client, model, rows, schema_str):
    valid = 0
    accs = []
    for i, r in enumerate(rows, 1):
        try:
            out = run_model(client, model, r["doc"], schema_str)
        except Exception as e:  # keep going; a failed call scores 0
            print(f"  [{i}] call failed: {e}", file=sys.stderr)
            out = ""
        pred = extract_json(out)
        if pred is not None:
            valid += 1
        c, t = score_fields(pred, r["expected"])
        accs.append(c / t if t else 0.0)
    return {
        "n": len(rows),
        "valid_json_rate": valid / len(rows) if rows else 0.0,
        "field_accuracy": mean(accs) if accs else 0.0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", required=True, help="path to eval.jsonl")
    ap.add_argument("--schema", default="../schema/invoice.schema.json")
    ap.add_argument("--base", required=True, help="base model id on Token Factory")
    ap.add_argument("--tuned", required=True, help="fine-tuned model id on Token Factory")
    args = ap.parse_args()

    client = OpenAI(
        api_key=os.environ["NEBIUS_API_KEY"],
        base_url=os.environ.get("NEBIUS_BASE_URL", "https://api.studio.nebius.com/v1"),
    )
    with open(args.schema, encoding="utf-8") as f:
        schema_str = f.read()
    with open(args.eval, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    results = {}
    for label, model in (("base", args.base), ("tuned", args.tuned)):
        print(f"Evaluating {label}: {model} ...", file=sys.stderr)
        results[label] = evaluate(client, model, rows, schema_str)

    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    b, t = results["base"], results["tuned"]
    print("\n| Metric | Base | Tuned |")
    print("|---|---|---|")
    print(f"| Valid-JSON rate | {b['valid_json_rate']:.0%} | {t['valid_json_rate']:.0%} |")
    print(f"| Field accuracy  | {b['field_accuracy']:.0%} | {t['field_accuracy']:.0%} |")
    print(f"| Eval examples   | {b['n']} | {t['n']} |")


if __name__ == "__main__":
    main()
