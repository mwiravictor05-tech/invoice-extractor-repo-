# Invoice → JSON extraction specialist (Nebius AI Builder Hackathon)

A small open model, **fine-tuned on Nebius AI Cloud GPUs** and **served via Nebius Token Factory**,
that turns messy invoice/receipt text into clean, schema-valid JSON — and beats the base model on an
objective, held-out eval.

## Why it scores
- **Uses both Nebius products for real:** AI Cloud GPUs train (QLoRA); Token Factory serves (base + tuned).
- **Objective demo:** valid-JSON rate and field-level accuracy, base vs. tuned, side by side.

## Repo layout
```
invoice-extractor/
├─ schema/invoice.schema.json   # the extraction target (JSON Schema)
├─ data/
│  ├─ README.md                 # where to get data + how to build train/val/eval
│  └─ sample.train.jsonl        # 3 example training rows (chat format)
├─ finetune/
│  ├─ qlora.yml                 # Axolotl QLoRA config (Qwen2.5-7B-Instruct)
│  └─ requirements.txt
├─ eval/
│  ├─ evaluate.py               # base vs. tuned scorer → results.json + md table
│  └─ requirements.txt
├─ app/
│  ├─ server.py                 # FastAPI: proxies base+tuned calls, scores, serves the UI
│  ├─ static/index.html         # side-by-side demo UI
│  ├─ examples.json             # bundled sample invoices
│  └─ requirements.txt
├─ scoring.py                   # shared scoring used by eval/ and app/
├─ .env.example
└─ LICENSE                      # MIT (OSI-approved — required at repo root)
```

## Quickstart
1. **Credits:** join the Nebius Builder Program and claim Token Factory + AI Cloud credits (approval up to 2 business days).
2. **Env:** `cp .env.example .env` and fill in your Token Factory key + base URL (confirm the URL in the Token Factory docs).
3. **Baseline first:** run `eval/evaluate.py` with the *same* model id for `--base` and `--tuned` to prove the harness works against Token Factory before you train anything.
4. **Data:** follow `data/README.md` to build `data/train.jsonl`, `data/val.jsonl`, `data/eval.jsonl`.
5. **Train:** on a Nebius AI Cloud GPU VM — full step-by-step in [finetune/RUNBOOK.md](finetune/RUNBOOK.md).
6. **Serve the tuned weights** on Token Factory, then re-run `eval/evaluate.py` with the tuned model id.

## Try it — the demo app
Paste an invoice, see **base vs. tuned** JSON side by side with live valid-JSON and field-accuracy
badges. This is your hosted "try it" deliverable and the centerpiece of the demo video.
```powershell
cd app
pip install -r requirements.txt
# set NEBIUS_API_KEY / NEBIUS_BASE_URL / BASE_MODEL / TUNED_MODEL (see ../.env.example)
uvicorn server:app --port 8000
```
Open http://localhost:8000. Before training, leave `TUNED_MODEL` unset (it defaults to the base
model) and the app still runs. The API key stays **server-side** — the browser never sees it, and
the server calls Token Factory directly. Deploy on any host (Render/Railway/a Nebius VM) for the URL.

## Submission
Ready-to-use drafts in [submission/](submission/): a shot-by-shot [demo-video script](submission/DEMO_VIDEO_SCRIPT.md)
(timed to ≤3 min) and the [Devpost project description](submission/PROJECT_DESCRIPTION.md) (fill in the
`[bracketed]` numbers/links before submitting).

## Submission checklist (per hackathon rules)
- [ ] Core AI workload on Nebius (train = AI Cloud, serve = Token Factory, called **directly**)
- [ ] This MIT `LICENSE` at repo root (visible in GitHub About)
- [ ] This README with setup + run steps
- [ ] Hosted "try it" URL (side-by-side app) or clear local run steps
- [ ] ≤3-min public YouTube demo that *says* how it uses the Nebius products
- [ ] Written description + partner-tool selections + feedback answers

_License: MIT. Replace `<YOUR NAME>` in LICENSE before publishing._
