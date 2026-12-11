# EXPERIMENT PLAN — IMKB-Intent

> ARIS `/experiment-bridge` artifact. Every item below is executed by
> `src/run_experiments.py` and written to `results/*.json`.

## 1. Benchmark

- Generator: `src/corpus.py`, deterministic function of `(seed, split)`.
- Test per seed: 400 valid + 400 invalid = 800 intents.
- Dev per seed: 80 + 80 = 160 intents (**rule-coverage sanity check only,
  never used for fitting**).
- Seeds: 0, 1, 2, 3, 4 → 2,000 valid + 2,000 invalid pooled.
- 7 surface-noise types: `clean, synonym, unit_variant, colloquial, typo,
  reorder, numeric_format`.
- 6 violation classes: `V1..V6` (unit legality, physical range, operator
  compatibility, slot completeness, constraint consistency, metric
  membership).
- Gold annotations are emitted by the generator itself; no manual labelling.

## 2. Systems

| Name | Grounding | Verifier |
|---|---|---|
| B1 Regex-only | none | accept-all |
| B2 Keyword-BOW | keyword BOW | accept-all |
| B3 IMKB-parse only | IMKB | all rules disabled |
| Ours (IMKB + verify) | IMKB | V1–V6 enabled |

## 3. Metrics

- Slot P / R / F1 over `{metric, operator, target_value, unit, scope_type}`.
- Exact match (all slots + constraint list).
- Verification P / R / F1 on accept/reject.
- **Unsafe-accept rate**: invalid intents wrongly accepted.
- **Valid-and-correct (V&C)**: valid intents accepted with a fully correct parse.
- Reason accuracy on reason codes.
- By-noise exact match; by-violation rejection recall.
- Paired bootstrap, 2,000 resamples, seed 2026, on V\&C difference
  **Ours − B2 Keyword-BOW** over pooled predictions.

## 4. Ablations

Parser components: `Full`, `w/o synonym grounding`, `w/o unit normalization`,
`w/o fuzzy grounding`.
Rules: `w/o V1`, `w/o V2`, `w/o V3`, `w/o V5`, `w/o verifier`.
Rule-disabling changes only the verifier, leaving parsing untouched — this is
what allows causal attribution of unsafe accepts to individual rules.

## 5. Additional analyses

- **Error analysis**: count false rejects (valid refused) and unsafe accepts
  (invalid admitted), grouped by noise type and reason code.
- **OOD stress**: 200 intents/seed with unchanged gold labels but expressions
  outside IMKB coverage (`double_typo`, `unseen_unit`). Measures whether the
  system fails closed.
- **Efficiency**: wall-clock over 1,000 intents, 3 repetitions, CPU only.
- **Dev rule coverage**: confirms all six rules fire on the dev split.

## 6. Reproducibility protocol

1. `python src/run_experiments.py` → `results/*.json` + `results/raw/seed*.json`.
2. `python src/make_figures.py` → `results/figures/*.png` + `results/tables/*.tex`.
3. `python src/make_pdf.py` → `submit/IMKB-Intent.pdf`.
4. Compile `paper/main.tex` with pdflatex+bibtex (or tectonic) for the official
   CVPR-formatted PDF.

No number is entered manually. All LaTeX tables are generated from JSON.

## 7. Acceptance criteria

| Criterion | Target | Outcome |
|---|---|---|
| Verification F1 of Ours | > 0.95 | 1.000 ✅ |
| Unsafe-accept rate of Ours | < 0.05 | 0.000 ✅ |
| V&C gain over strongest baseline | CI excludes 0 | +0.252, [0.233, 0.272] ✅ |
| Each rule necessary | unsafe > 0 when removed | 0.165–0.168 ✅ |
| Fail-closed under coverage gap | reject rate > 0 | 0.588 / 1.000 ✅ |
| Full result traceability | raw JSON per sample | 5 seeds × 800 ✅ |

## 8. Deviations from the original plan (logged)

- Bootstrap comparator changed from B3 to B2: Ours and B3 share V\&C = 1.000,
  so the original comparison produced a zero effect and an uninformative CI.
- OOD stress set added after the first full run saturated every
  in-distribution metric at 1.000 (reviewer Round 1, major issue M1).
- Error analysis added after reviewer Round 1 (M3).
