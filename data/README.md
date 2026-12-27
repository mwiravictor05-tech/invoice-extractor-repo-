# Data: building train / val / eval

Target: **300–1,500 high-quality pairs**. QLoRA needs surprisingly little if quality is high.
Each row is a chat example: a system message, a user message containing the invoice text, and an
assistant message containing the **exact JSON** (matching `schema/invoice.schema.json`).

## Quick build (scripts in this folder)
```bash
pip install -r requirements.txt            # datasets + jsonschema (synthetic gen needs neither)
# synthetic only — pure stdlib, no downloads, great for a first training run:
python make_dataset.py --synthetic 1000 --out .
# add real receipts from CORD (needs `datasets`):
python make_dataset.py --synthetic 800 --cord 400 --out .
```
Run these **from this `data/` folder**. Output: `train.jsonl`, `val.jsonl`, `eval.jsonl`, validated
against `../schema/invoice.schema.json`. Preview a few synthetic examples with `python gen_synthetic.py 3`.
Replace the synthetic `eval.jsonl` with ~50 hand-written hard cases before you trust the numbers.

## Recommended sources (already have structured ground truth → minimal labeling)
| Dataset | What it is | Why it fits | Watch out |
|---|---|---|---|
| **CORD** | ~1,000 receipts with structured JSON parses (menu lines, prices, totals) | Line-items + totals map almost directly to our schema | Receipts, not full invoices; license CC BY 4.0 — verify |
| **DocILE** | Large invoice KIE + line-item benchmark | Real invoices with key fields and line items | Research license — verify terms before redistributing |
| **SROIE (ICDAR 2019)** | Scanned receipts with company / date / address / total | Clean objective fields for the "flat" part of the schema | No line items |
| **Synthetic** | Generate your own with Faker + an HTML/PDF template, or Token Factory | Unlimited volume, no license worry, you own the ground truth | Keep layouts varied so it generalizes |

**License note:** for a hackathon submission, prefer permissively licensed or synthetic data, and don't
redistribute a dataset in your repo unless its license allows it — link to it and ship a loader script instead.

## Pipeline
1. **Get raw doc text.** Use the dataset's OCR/text field, or run OCR (e.g. Tesseract) on images.
2. **Map ground truth → our schema.** Write a small adapter per dataset that emits the `expected` JSON.
3. **Emit chat rows** in the `sample.train.jsonl` format below.
4. **Split:** ~90% train, ~5% val, and a **hand-written eval set of ~50 hard examples you never train on**.
   The eval set is your demo scoreboard — make it genuinely hard (multi-currency, many line items, noisy OCR).

## Row format
`train.jsonl` / `val.jsonl` — chat format for Axolotl:
```json
{"messages": [
  {"role": "system", "content": "You are an invoice extraction engine. Return ONLY valid minified JSON matching the schema."},
  {"role": "user", "content": "Extract the invoice fields as JSON.\n\nInvoice text:\n'''\n<RAW TEXT>\n'''"},
  {"role": "assistant", "content": "{...schema-valid JSON...}"}
]}
```

`eval.jsonl` — one object per line for `eval/evaluate.py` (note: `doc` + `expected`, not chat):
```json
{"doc": "<RAW TEXT>", "expected": {...schema-valid JSON...}}
```

See `sample.train.jsonl` for concrete examples.
