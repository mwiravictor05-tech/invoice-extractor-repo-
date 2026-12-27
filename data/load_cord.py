#!/usr/bin/env python3
"""Load real receipts from the CORD dataset and map them to our invoice schema.

CORD (naver-clova-ix/cord-v2) ships each example with a `ground_truth` JSON string
containing `gt_parse` (menu lines, subtotal, total) and `valid_line` (OCR words with
positions). We reconstruct the raw text from the OCR words and map gt_parse -> our schema.

CORD receipts are terse (Indonesian retail), so many header fields are absent -> None.
That's fine: CORD is here to teach *line-item* extraction; synthetic data covers the rest.

Requires:  pip install datasets
Verify field names against the live dataset the first time — CORD's `gt_parse` layout can
vary by version; this loader is defensive and skips rows it can't parse.
"""
import json
import sys


def _num(x):
    if x is None:
        return None
    s = str(x).strip().replace(" ", "")
    s = "".join(c for c in s if c.isdigit() or c in ".,-")
    if not s or s in {"-", ".", ","}:
        return None
    if "," in s and "." in s:  # keep the rightmost separator as decimal
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".") if len(s.rsplit(",", 1)[-1]) == 2 else s.replace(",", "")
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def _as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def _reconstruct_text(gt):
    lines = []
    for vl in gt.get("valid_line", []):
        words = [w.get("text", "") for w in vl.get("words", [])]
        line = " ".join(w for w in words if w)
        if line:
            lines.append(line)
    return "\n".join(lines)


def _to_record(gt):
    parse = gt.get("gt_parse", {}) or {}
    rec = {
        "invoice_number": None, "invoice_date": None, "due_date": None, "currency": None,
        "vendor": {"name": None, "address": None, "tax_id": None},
        "bill_to": {"name": None, "address": None},
        "line_items": [], "subtotal": None, "tax": None, "total": None, "payment_terms": None,
    }
    for m in _as_list(parse.get("menu")):
        if not isinstance(m, dict):
            continue
        rec["line_items"].append({
            "description": m.get("nm"),
            "quantity": _num(m.get("cnt")),
            "unit_price": _num(m.get("unitprice")),
            "amount": _num(m.get("price")),
        })
    sub = parse.get("sub_total") or {}
    tot = parse.get("total") or {}
    rec["subtotal"] = _num(sub.get("subtotal_price"))
    rec["tax"] = _num(sub.get("tax_price"))
    rec["total"] = _num(tot.get("total_price"))
    return rec


def load_cord(n, split="train"):
    """Return up to n (doc, record) pairs. Raises if `datasets` is unavailable."""
    from datasets import load_dataset  # imported lazily so synthetic-only runs need no deps

    ds = load_dataset("naver-clova-ix/cord-v2", split=split)
    pairs = []
    for ex in ds:
        if len(pairs) >= n:
            break
        try:
            gt = json.loads(ex["ground_truth"])
            doc = _reconstruct_text(gt)
            rec = _to_record(gt)
            if doc and rec["line_items"]:
                pairs.append((doc, rec))
        except Exception:
            continue
    return pairs


if __name__ == "__main__":
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    for doc, rec in load_cord(k):
        print("=" * 60)
        print(doc)
        print("-> ", json.dumps(rec, ensure_ascii=False))
