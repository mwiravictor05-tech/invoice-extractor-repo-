#!/usr/bin/env python3
"""Build train/val/eval JSONL for invoice extraction from synthetic + CORD sources.

Run from this data/ folder:
  python make_dataset.py --synthetic 1000 --out .
  python make_dataset.py --synthetic 800 --cord 400 --out .

Outputs train.jsonl, val.jsonl (chat format) and eval.jsonl (doc/expected), each row
validated against ../schema/invoice.schema.json (validation is skipped if jsonschema
isn't installed). Replace the synthetic eval.jsonl with ~50 hand-written hard cases
before you trust the scoreboard.
"""
import argparse
import json
import os
import random
import sys

from common import load_schema, to_chat_row, to_eval_row, validate_record
from gen_synthetic import generate


def _maybe_load_cord(n):
    if n <= 0:
        return []
    try:
        from load_cord import load_cord
        return load_cord(n)
    except Exception as e:
        print(f"[warn] CORD load skipped ({e}); continuing with synthetic only.", file=sys.stderr)
        return []


def _write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", type=int, default=1000)
    ap.add_argument("--cord", type=int, default=0)
    ap.add_argument("--out", default=".")
    ap.add_argument("--schema", default="../schema/invoice.schema.json")
    ap.add_argument("--eval-size", type=int, default=50)
    ap.add_argument("--val-frac", type=float, default=0.05)
    ap.add_argument("--noise", type=float, default=0.0, help="0..~0.03 mild OCR-style corruption")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    random.seed(a.seed)

    pairs = generate(a.synthetic, seed=a.seed, noise=a.noise) + _maybe_load_cord(a.cord)
    random.shuffle(pairs)

    schema = load_schema(a.schema)
    good, dropped = [], 0
    for doc, rec in pairs:
        ok, _msg = validate_record(rec, schema)
        if ok:
            good.append((doc, rec))
        else:
            dropped += 1
    if dropped:
        print(f"[warn] dropped {dropped} records that failed schema validation", file=sys.stderr)

    n_eval = min(a.eval_size, len(good) // 5)
    eval_pairs = good[:n_eval]
    rest = good[n_eval:]
    n_val = int(len(rest) * a.val_frac)
    val_pairs, train_pairs = rest[:n_val], rest[n_val:]

    os.makedirs(a.out, exist_ok=True)
    _write_jsonl(os.path.join(a.out, "train.jsonl"), [to_chat_row(d, r) for d, r in train_pairs])
    _write_jsonl(os.path.join(a.out, "val.jsonl"), [to_chat_row(d, r) for d, r in val_pairs])
    _write_jsonl(os.path.join(a.out, "eval.jsonl"), [to_eval_row(d, r) for d, r in eval_pairs])

    print(f"train={len(train_pairs)} val={len(val_pairs)} eval={len(eval_pairs)} "
          f"(synthetic={a.synthetic}, cord={a.cord}, dropped={dropped})")
    print("NOTE: replace eval.jsonl with ~50 hand-written hard cases before trusting the scoreboard.")


if __name__ == "__main__":
    main()
