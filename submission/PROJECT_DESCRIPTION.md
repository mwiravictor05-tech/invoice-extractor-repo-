# Devpost project description

Paste these into the matching Devpost fields. Fill every `[bracketed]` placeholder with your real
numbers/links before submitting. Keep claims honest — use the actual eval results you recorded.

---

## Name
**[Project name]** — e.g. "LedgerLens" or "InvoiceIQ"

## Tagline (one line)
A fine-tuned open model that turns any invoice or receipt into clean, schema-valid JSON — trained on
Nebius AI Cloud, served on Nebius Token Factory.

## Inspiration
Document data entry is still manual at most companies. General-purpose LLMs *look* capable of reading
an invoice, but in practice they hallucinate totals, mangle European number and date formats, drop
line items, and wrap answers in prose you can't parse. We wanted to show that a **small, specialized,
fine-tuned model** beats a big general one on a narrow task that businesses actually have — and that
you can build the whole thing, training included, on Nebius.

## What it does
You give it the text of an invoice or receipt; it returns a strict, schema-valid JSON object —
vendor, dates (normalized to ISO), currency, line items, subtotals, tax, and total. A side-by-side
web app runs the **base** model and our **fine-tuned** model on the same document and scores both
live against ground truth (valid-JSON rate + field-level accuracy), so the quality difference is
visible, not just claimed.

## How we built it
- **Data:** a dependency-free synthetic invoice generator (varied currencies, locale number formats,
  date formats, layouts, and missing fields) plus real receipts from the CORD dataset, all mapped to
  one JSON Schema. Every row is schema-validated.
- **Training — Nebius AI Cloud:** we QLoRA-fine-tuned **[base model, e.g. Qwen2.5-7B-Instruct]** on a
  single **NVIDIA [H100/L40S] GPU on Nebius AI Cloud** using Axolotl. [N] examples, [E] epochs,
  ~[time] of GPU time.
- **Serving — Nebius Token Factory:** both the base and fine-tuned models are served via the
  **Nebius Token Factory** OpenAI-compatible API, called **directly** from our backend.
- **App + eval:** a FastAPI backend (keeps the API key server-side) with a zero-dependency UI, and a
  shared scoring module so the number in the live demo matches the number in our batch eval.

## How we used Nebius (the core workload)
- **Nebius AI Cloud** ran the fine-tuning — the GPU workload that creates the model.
- **Nebius Token Factory** serves inference for both models, called directly (no third-party router).
Neither product is decorative: the model literally does not exist without AI Cloud, and the app
cannot answer without Token Factory.

## Results
On a held-out eval of [K] invoices the model we never trained on:

| Metric | Base | Fine-tuned |
|---|---|---|
| Valid-JSON rate | [BASE]% | [TUNED]% |
| Field accuracy | [BASE]% | [TUNED]% |

[One sentence on the headline improvement and cost/latency vs. a frontier model, if measured.]

## Challenges we ran into
- Making synthetic data *hard enough* to generalize (locale formats, missing fields, varied layouts).
- Keeping the demo's score honest — we factored scoring into one module shared by the app and the eval.
- [Any real one you hit: OOM and the fix, flash-attn build, data quality, serving the adapter, etc.]

## Accomplishments we're proud of
- A measurable, objective quality jump — not a vibe — on an unseen eval set.
- A fully reproducible pipeline: data → training config → eval → app, all open source.

## What we learned
- For a narrow, structured task, a small fine-tuned model can beat a much larger general model.
- [Your learning about Nebius AI Cloud / Token Factory specifically.]

## What's next
- More document types (contracts, purchase orders) by swapping the schema and data.
- OCR front-end for scanned PDFs/images; constrained JSON decoding at serve time.
- A larger, human-reviewed eval set and per-field error analysis.

## Built with
Python, FastAPI, Axolotl (QLoRA), Hugging Face, vLLM, **Nebius AI Cloud**, **Nebius Token Factory**,
[base model]. Open source under the MIT License.

## Links (fill in before submitting)
- Repo (public, MIT LICENSE at root): [GitHub URL]
- Try it: [hosted app URL]  (or: run locally — see README)
- Demo video (public, ≤3 min): [YouTube URL]

---

## Partner tools (select on the form only what you truly used)
- **NVIDIA:** training ran on NVIDIA GPUs via Nebius. Only select the *Best Use of NVIDIA* category if
  you used NVIDIA-specific software (e.g. TensorRT-LLM / NIM for optimized serving) — running on NVIDIA
  hardware alone is a weak claim. Optional add-on: serve the tuned model with TensorRT-LLM and report the speedup.
- **Tavily / Composio:** not used in this build. (If you later add live vendor lookup via Tavily or
  push results to an accounting tool via Composio, select those and describe them.)

## Feedback questions — prep (adapt to your real experience)
- *Experience building on Token Factory:* [e.g. OpenAI-compatible API made the app and eval trivial; note any friction with model ids / limits.]
- *Experience with AI Cloud:* [e.g. VM provisioning, GPU availability, driver/CUDA image, time-to-first-train.]
- *What would make it better:* [honest, specific suggestions.]
