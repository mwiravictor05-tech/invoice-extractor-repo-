# Demo video script (≤ 3:00)

A public YouTube video of **three minutes or less** that shows the project working, and whose audio
explains how it uses Nebius. Below: a shot list, exact narration, and a recording checklist.

> **Must-say line (a judging requirement) — say it clearly, on camera:**
> *"The model is fine-tuned on Nebius AI Cloud GPUs and served through the Nebius Token Factory API."*

## Shot list

| Time | On screen | Say (narration) |
|---|---|---|
| **0:00–0:18** | The demo app. Paste a messy real invoice. Click Extract. The **base** panel returns wrong/!invalid JSON (bad date, missing line item). | "Every business drowns in invoices. A general-purpose LLM looks like it can read them — until you check the details. Watch the base model get this one wrong." |
| **0:18–0:38** | Title card: project name + one-liner. Cut back to the two-panel app. | "So we built a specialist: a small open model that turns any invoice into clean, schema-valid JSON. **It's fine-tuned on Nebius AI Cloud GPUs and served through the Nebius Token Factory API.**" |
| **0:38–1:35** | Click the **German EUR** example → Extract. Base stumbles on `1.234,56`; **tuned** returns 100% valid, correct JSON. Point at the green **valid JSON** and **fields 100%** badges. Then the **US receipt** example → tuned nails the null fields + totals. | "Same invoice, two models, side by side. The tuned model normalizes European number formats, converts dates to ISO, and gets every line item — the badges score it live against ground truth. Here's a receipt with no invoice number: it correctly returns nulls instead of hallucinating." |
| **1:35–2:15** | Architecture diagram (data → AI Cloud QLoRA → Token Factory → app). Then a terminal running `evaluate.py`; show the base-vs-tuned table and `results.json`. | "Under the hood: we built a dataset, QLoRA-fine-tuned the model on a Nebius AI Cloud H100, and deployed it on Token Factory. On a held-out eval, field accuracy went from **[BASE]% to [TUNED]%**, with valid JSON every time." |
| **2:15–2:42** | Back to the app; extract one more unseen invoice cleanly. | "This is the difference between a demo and something an accounts-payable team can actually run — drop in a document, get structured data you can trust, at a fraction of the cost of a frontier model." |
| **2:42–3:00** | README / GitHub repo with the MIT license and run steps. End card: repo URL + 'try it' URL. | "It's fully open source under MIT — data pipeline, training config, eval harness, and the app. Links are in the description. Thanks for watching." |

## Recording checklist
- **Length:** keep it under 3:00 — rehearse once; the table above runs ~2:55.
- **Capture:** OBS or Loom, 1080p, 30fps. Record app + terminal; use the browser at a readable zoom.
- **Audio:** record narration over the actions (don't rely on silent screen capture — judges want the explanation).
- **Prep before you hit record:**
  - App running with `TUNED_MODEL` pointed at your deployed tuned model (so the panels actually differ).
  - A few invoices ready: one for the "base gets it wrong" hook, plus the bundled examples.
  - `results.json` already generated so the numbers are real; fill `[BASE]%`/`[TUNED]%` into the narration.
  - Architecture diagram on a slide (reuse the ASCII diagram in the README, or redraw it cleanly).
- **Upload:** YouTube, visibility **Public** (or Unlisted is risky — the rules say public). Put the repo + hosted URL in the description.
- **Captions:** auto-captions are fine; glance over them for the Nebius product names.
