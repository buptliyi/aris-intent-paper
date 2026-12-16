# ARIS Improvement Log — AI Review → Implemented Experiments

> Date: 2026-12-16 · Source review: `review-stage/AI_REVIEW_SCORE.md` (4.5/10, Weak Reject, confidence 4/5)
> Implementation: `src/improve_experiments.py` · Evidence: `results/heldout.json`, `results/ood_expanded.json`, `data/heldout_intents.json`
> Paper updates: `paper/sec/5_results.tex` (Secs. 5.6–5.7, Tables 8–9, Fig. 6), plus abstract, intro, limitations, conclusion.

## 1. Four action items from the AI review

Per the review's score-path (§六) / top weaknesses:

| # | Action item | Reviewer's ask |
|---|---|---|
| A1 | Held-out set beyond the template generator | External / human-authored holdout + annotator agreement; 1.000 in-distribution scores measure consistency, not generalization |
| A2 | Learned parsing baseline | Add a learned parser or LLM zero/few-shot baseline paired with the same evaluation |
| A3 | Expand OOD and quantify fail-closed cost | Add paraphrase / negation / multi-intent; report valid false-reject and invalid unsafe-accept separately |
| A4 | Expand the KB schema | Export a larger schema from 3GPP TS 28.312 / operator docs, report coverage and maintenance cost |

## 2. What `src/improve_experiments.py` implemented (A1–A3; A4 not)

- **A1 — LLM-authored held-out set** (adapted: LLM-authored rather than human, since this machine has no operator logs). Two generation calls (20+20) by the ARIS Executor `Qwen/Qwen3.8-27B` via ModelScope; the model is shown only the public schema (metric names, units, ranges, compatible operators, scopes) and never sees `parser.py`, `verifier.py` or `corpus.py`. Gold labels are written against the public schema, filtered by an independent rule-based consistency check (unit legality, range feasibility, operator polarity, required-slot completeness), then audited by a second independent annotation pass (agreement 1.000).
- **A2 — LLM zero-shot parsing baseline**: on the identical held-out texts, the model emits the structured tuple plus a validity judgement using only language understanding — no IMKB indexes, no parser, no verifier. This is the genuinely learned comparator the main table lacked.
- **A3 — Expanded OOD suite**: 120 intents (3 phenomena × 40, each 20 valid + 20 invalid), surface-only perturbations with gold labels unchanged: `paraphrase` (reworded request), `negation` (leading contrastive/negating phrase), `multi_intent` (two objectives in one utterance). Reports valid false-reject rate, invalid unsafe-accept rate and V&C per phenomenon.
- **A4 — not implemented** (no 3GPP export done in this CPU-only run).

## 3. Measured numbers (exact, from the result JSONs)

### `results/heldout.json` — n = 27 (40 authored, 13 dropped by consistency check; inter-annotator agreement 1.0)

| Metric | Ours (IMKB + verify) | LLM zero-shot baseline |
|---|---|---|
| Slot F1 | 0.934 (P 1.0 / R 0.877) | 0.792 (P 0.792 / R 0.792) |
| Exact match | 0.481 | 0.000 |
| Verification F1 | 0.522 (P 0.375 / R 0.857) | 0.833 (P 1.0 / R 0.714) |
| Unsafe-accept rate | 0.143 | 0.286 |
| V&C | 0.500 | 0.000 |
| Reason accuracy | 0.833 | 0.000 |

Per-violation rejection recall — Ours: V4 1.0 (n=3), V5 0.0 (n=2), V6 1.0 (n=2). LLM baseline: 0.0 on V4/V5/V6.

### `results/ood_expanded.json` — n = 120

| OOD type | n (valid/invalid) | Valid false-reject | Invalid unsafe-accept | V&C | Overall reject rate |
|---|---|---|---|---|---|
| Paraphrase | 40 (20/20) | 0.200 | 0.000 | 0.800 | 0.600 |
| Negation | 40 (20/20) | 0.000 | 0.000 | 1.000 | 0.500 |
| Multi-intent | 40 (20/20) | 0.200 | 0.000 | 0.650 | 0.600 |

## 4. Action items still open

- **A4 (schema expansion)** — KB remains 8 metrics, 4 operator classes, 5 scopes, 6 rules; no 3GPP TS 28.312 export or coverage report. Largest remaining gap.
- **A1 only partially closed** — held-out set is LLM-authored, not human/operator-log authored; small (n=27); gold is checked against the same public schema; no human inter-annotator study.
- Secondary review notes not addressed: CIs/variance on human samples, seeds, independent schema versions (weakness 5); staged latency, warm-up, multi-machine efficiency (weakness 6).
