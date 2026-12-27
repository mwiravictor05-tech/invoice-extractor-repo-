"""Shared, dependency-free scoring for invoice extraction.

Used by both eval/evaluate.py (batch scoreboard) and app/server.py (live demo), so the
number on screen matches the number in your eval. Pure stdlib (json, re).
"""
import json
import re


def extract_json(text):
    """Best-effort: strip code fences, grab the outermost {...}, parse. None on failure."""
    if not text:
        return None
    text = re.sub(r"```(?:json)?", "", text).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1 or end < start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None


def norm(v):
    if v is None:
        return ""
    return re.sub(r"\s+", " ", str(v).strip().lower()).rstrip(".")


def to_number(x):
    """Parse to float if numeric (handles $, commas, EU 1.234,56); else None."""
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if x is None:
        return None
    s = re.sub(r"[^\d,.\-]", "", str(x).strip())
    if not s or s in {"-", ".", ","}:
        return None
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".") if len(s.rsplit(",", 1)[-1]) == 2 else s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def values_match(a, b):
    na, nb = to_number(a), to_number(b)
    if na is not None and nb is not None:
        return abs(na - nb) < 0.01
    return norm(a) == norm(b)


def flatten(obj, prefix=""):
    """Flatten nested dicts (skip line_items — scored separately) into dotted keys."""
    out = {}
    for k, val in obj.items():
        if k == "line_items":
            continue
        key = f"{prefix}{k}"
        if isinstance(val, dict):
            out.update(flatten(val, prefix=key + "."))
        else:
            out[key] = val
    return out


def score_fields(pred, expected):
    """Return (correct, total) over flat fields + line items (numeric-aware)."""
    correct = total = 0
    exp_flat = flatten(expected)
    pred_flat = flatten(pred) if isinstance(pred, dict) else {}
    for k, exp_val in exp_flat.items():
        total += 1
        if values_match(pred_flat.get(k), exp_val):
            correct += 1

    exp_items = expected.get("line_items") or []
    pred_items = (pred or {}).get("line_items") or []
    total += 1  # "right number of line items" counts as one scored field
    if len(pred_items) == len(exp_items):
        correct += 1
    for i, exp_row in enumerate(exp_items):
        pred_row = pred_items[i] if i < len(pred_items) and isinstance(pred_items[i], dict) else {}
        for k, exp_val in exp_row.items():
            total += 1
            if values_match(pred_row.get(k), exp_val):
                correct += 1
    return correct, total


def score_pair(pred, expected):
    c, t = score_fields(pred, expected)
    return {"correct": c, "total": t, "field_accuracy": c / t if t else 0.0}
