#!/usr/bin/env python3
"""FastAPI backend for the invoice-extraction demo.

- Keeps NEBIUS_API_KEY server-side; the browser never sees it.
- Calls Nebius Token Factory DIRECTLY (OpenAI-compatible API) for base + tuned models.
- Scores each output with the shared scoring module when ground truth is provided.

Run from this app/ folder:
  pip install -r requirements.txt
  uvicorn server:app --port 8000
Then open http://localhost:8000

Env: NEBIUS_API_KEY, NEBIUS_BASE_URL, BASE_MODEL, TUNED_MODEL (see ../.env.example).
If TUNED_MODEL is unset it defaults to BASE_MODEL, so the app runs before you've trained.
"""
import json
import os
import sys
import time
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from openai import OpenAI

# shared scoring lives at repo root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scoring import extract_json, score_pair  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(HERE, "..", "schema", "invoice.schema.json")
SYSTEM = (
    "You are an invoice extraction engine. Return ONLY valid minified JSON matching the "
    "requested schema. No prose, no markdown fences."
)
BASE_MODEL = os.environ.get("BASE_MODEL", "Qwen/Qwen2.5-7B-Instruct")
TUNED_MODEL = os.environ.get("TUNED_MODEL", BASE_MODEL)

with open(SCHEMA_PATH, encoding="utf-8") as f:
    SCHEMA_STR = f.read()


def make_client():
    key = os.environ.get("NEBIUS_API_KEY")
    if not key:
        raise RuntimeError("NEBIUS_API_KEY is not set in the server environment.")
    return OpenAI(
        api_key=key,
        base_url=os.environ.get("NEBIUS_BASE_URL", "https://api.studio.nebius.com/v1"),
    )


def build_prompt(doc):
    return (
        f"Extract the invoice fields as JSON matching this JSON Schema:\n{SCHEMA_STR}\n\n"
        f"Invoice text:\n'''\n{doc}\n'''\n\nReturn only the JSON object."
    )


def run(client, model, doc):
    t0 = time.time()
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": build_prompt(doc)},
        ],
    )
    raw = resp.choices[0].message.content
    pred = extract_json(raw)
    return {
        "model": model,
        "raw": raw,
        "json": pred,
        "valid": pred is not None,
        "latency_ms": int((time.time() - t0) * 1000),
    }


app = FastAPI(title="Invoice Extractor — base vs. tuned")


class ExtractReq(BaseModel):
    doc: str
    expected: Optional[dict] = None


@app.post("/api/extract")
def extract(req: ExtractReq):
    try:
        client = make_client()
    except RuntimeError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

    out = {"same_model": BASE_MODEL == TUNED_MODEL}
    for label, model in (("base", BASE_MODEL), ("tuned", TUNED_MODEL)):
        try:
            r = run(client, model, req.doc)
        except Exception as e:
            r = {"model": model, "raw": "", "json": None, "valid": False,
                 "latency_ms": 0, "error": str(e)}
        if req.expected is not None and r.get("json") is not None:
            r["score"] = score_pair(r["json"], req.expected)
        out[label] = r
    return out


@app.get("/api/examples")
def examples():
    with open(os.path.join(HERE, "examples.json"), encoding="utf-8") as fh:
        return json.load(fh)


@app.get("/api/config")
def config():
    return {"base_model": BASE_MODEL, "tuned_model": TUNED_MODEL,
            "same_model": BASE_MODEL == TUNED_MODEL}


@app.get("/")
def index():
    return FileResponse(os.path.join(HERE, "static", "index.html"))


app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")), name="static")
