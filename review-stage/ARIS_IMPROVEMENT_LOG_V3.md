# ARIS Improvement Log — Round 3 (reviewer-driven)

> Date: 2026-12-17 · Source review: `review-stage/AI_REVIEW_SCORE_V2.md` (5.0/10, Borderline, confidence 4/5)
> Implementation: `src/improve_v3.py` (run `python src/improve_v3.py`), `data/3gpp_provenance.json`, `src/make_figures.py` (new `table_3gpp()`)
> Honesty note: at the time of writing, the v3 run was still in progress (PID 28112, started 2026-12-17 09:17).
> `results/heldout_v3.json` and `results/llm_baseline_main.json` are written by that run; `results/tables/table_3gpp.tex`
> is rendered by the next `python src/make_figures.py` pass. No measured numbers are copied into this log: every value
> must be cited from those files after completion. Nothing in this log is a fabricated result.

## 1. The six remaining weaknesses from the v2 AI review (Section 4)

| # | Weakness (v2, 5.0/10 Borderline) | Reviewer's ask |
|---|---|---|
| W1 | Held-out set too small and not truly external (n=27, LLM-authored, gold schema-checked) | >=300 operator-log/human samples + confidence intervals + qualitative error cases |
| W2 | Learned baseline weak and under-specified (zero-shot only on the 27 held-out texts) | Exact model, prompt, decoding parameters, number of runs; evaluate on the main 4,000-intent benchmark |
| W3 | Main benchmark saturated by construction (the primary weakness) | Demote the synthetic benchmark to a consistency test; main claims depend on external data |
| W4 | IMKB not externally validated (8 metrics/ranges/operators are engineering priors) | Align with 3GPP TS 28.312; document provenance of ranges/aliases |
| W5 | No end-to-end RAN validation — safety claim is structural, not operational | RAN simulator/testbed check of accepted vs rejected intents |
| W6 | Negation limitation vs negation-subset V&C 1.000 contradiction | (Already fixed in the v2 final draft: that subset tests leading contrastive phrases, not semantic negation) |

## 2. The four actions implemented this round

- **A1 (W1) — >=300-intent operator-log-style held-out set + second-pass audit + CIs** (`src/improve_v3.py`, steps 1–3):
  480 operator-log/SON-policy-ticket-style intents authored by the ARIS Executor (Qwen/Qwen3.8-27B via ModelScope,
  12 batches x 40) with NO shared code path with `corpus.py`; the 40 v2 held-out intents are merged and re-filtered;
  all gold labels pass an independent rule-based consistency check (dropped items counted and reported); a second
  independent LLM annotation pass audits a deterministic 120-item random subset (inter-annotator agreement reported);
  paired bootstrap (2,000 resamples, seed 17) 95% CI on valid-and-correct (Ours minus LLM zero-shot); stratified
  breakdown over valid/invalid and violations V1–V6; qualitative error cases (false rejects, unsafe accepts, LLM
  parse mismatches). The file carries an explicit note that the set is LLM-authored operator-log-style, not real logs.
- **A2 (W2) — LLM zero-shot baseline on the MAIN benchmark, fully disclosed** (step 4): the same model parses a
  fixed 100-intent subsample of the main synthetic corpus (seed 0, clean surface, 50 valid / 50 invalid, V1–V6
  balanced) and is compared against Ours on identical texts; the result file records the exact model
  (Qwen/Qwen3.8-27B, ModelScope API-Inference), the zero-shot system/user prompt (5 slots + validity boolean;
  canonical names listed; no IMKB rules, no tools, no examples), decoding (temperature 0.7, max_tokens 8000,
  top_p provider default), number of runs (1) and input access (text only — no parser.py/verifier.py/corpus.py).
- **A3 (W4) — 3GPP provenance for the IMKB schema**: `data/3gpp_provenance.json` maps each of the 8 IMKB metrics
  (name + canonical unit) to a 3GPP performance-measurement family (TS 28.552 / TS 32.425) and the intent
  vocabulary (operator/scope/target) to TS 28.312; rendered as `results/tables/table_3gpp.tex` (tab:3gpp) by the
  new `table_3gpp()` in `src/make_figures.py`; explicitly labelled a traceability annotation, NOT validation
  against measured KPI counters — ranges/operators remain declared closed-world engineering priors.
- **A4 (W3) — re-framing**: the synthetic main benchmark is presented as a *consistency test* (it measures
  parser/verifier agreement over the shared schema, not generalization), and the main empirical claims are
  moved to the external-style evidence: the held-out_v3 evaluation and the disclosed LLM-baseline comparison
  (implemented in the paper's Results/Limitations sections in the paper-writing step of this round).

## 3. Where the measured numbers live

| Artifact | Contents |
|---|---|
| `results/heldout_v3.json` | >=300 held-out: n, n dropped by consistency check, inter-annotator agreement, paired-bootstrap 95% CI, Ours vs LLM zero-shot metrics, stratified by V1–V6, qualitative error cases |
| `results/llm_baseline_main.json` | LLM zero-shot vs Ours on the 100-intent main-benchmark subsample, incl. the full model/prompt/decoding/runs disclosure block |
| `results/tables/table_3gpp.tex` | rendered 3GPP provenance table for the IMKB schema (from `data/3gpp_provenance.json`) |
| `results/scaleup_v3.json`, `data/heldout_v3_intents.json` | compact summary; per-item held-out data (text, gold, baseline, audit) |

## 4. Which weaknesses remain open

- **W1 — partially closed.** The held-out set now targets >=300 intents with CIs and qualitative error cases, but it
  is still LLM-authored "operator-log-style", not real operator logs, and carries no human annotation; the reviewer's
  full ask (human/operator data) is unmet.
- **W2 — partially closed.** The baseline is now fully disclosed and also run on the main benchmark, but it is a single
  zero-shot run of one 27B domestic free model; no fine-tuned/instruction-tuned learned parser was added.
- **W3 — re-framed, underlying gap persists.** Main claims now lean on the external-style evidence, but that evidence
  is still LLM-authored rather than real operator data.
- **W4 — partially closed.** Metric names/units are now 3GPP-traceable (TS 28.552/32.425/28.312), but ranges and
  compatible operators remain engineering priors without measured-KPI or operator-spec validation.
- **W5 — fully open.** No end-to-end RAN/simulator/testbed validation; the safety claim stays structural.
- **W6 — closed in the v2 final draft** (negation wording fixed); no action taken in this round.
