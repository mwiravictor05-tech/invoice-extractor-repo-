"""Shared helpers for building invoice-extraction datasets.

A "pair" is (doc_text, record):
  - doc_text: the raw invoice/receipt text the model will see
  - record:   schema-valid ground-truth dict (all schema keys present; absent fields = None)

Training rows use chat format (Axolotl); eval rows use {"doc", "expected"} for eval/evaluate.py.
"""
import json

SYSTEM = (
    "You are an invoice extraction engine. Return ONLY valid minified JSON matching the "
    "schema. No prose, no markdown fences."
)
USER_TMPL = "Extract the invoice fields as JSON.\n\nInvoice text:\n'''\n{doc}\n'''"


def minify(record) -> str:
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"))


def to_chat_row(doc, record) -> dict:
    return {
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": USER_TMPL.format(doc=doc)},
            {"role": "assistant", "content": minify(record)},
        ]
    }


def to_eval_row(doc, record) -> dict:
    return {"doc": doc, "expected": record}


def load_schema(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_record(record, schema):
    """(ok, message). If jsonschema isn't installed, validation is skipped (returns ok=True)."""
    try:
        import jsonschema
    except ImportError:
        return True, None
    try:
        jsonschema.validate(record, schema)
        return True, None
    except jsonschema.ValidationError as e:  # type: ignore
        return False, e.message
