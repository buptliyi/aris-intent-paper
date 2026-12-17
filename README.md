# IMKB-Intent: Joint Parsing and Verification of RAN Optimization Intents

This repository contains the complete, reproducible artifact for the paper

> **An Intent Meta-Knowledge Base for Joint Parsing and Verification of RAN Optimization Intents**
> CVPR 2026 author-kit format, anonymous submission.

The central idea is an **Intent Meta-Knowledge Base (IMKB)**: one machine-readable
schema that is used *simultaneously* as the grounding lexicon of a training-free
parser and as the constraint set of a rule-based verifier. Because both stages
read the same schema, every accepted structured intent is consistent with the
declared domain by construction, and every rejection carries an auditable
reason code.

---

## 1. Reproduce every number in three commands

Core experiments use **only the Python standard library** (no GPU, no model
weights, no paid API, no training step). Figures and tables need `numpy` and
`matplotlib`; the fallback PDF needs `reportlab`.

```bash
python -m pip install -r requirements.txt
python src/run_experiments.py      # -> results/*.json, results/raw/seed*.json
python src/make_figures.py         # -> results/figures/*.png, results/tables/*.tex
```

All numbers printed in the paper are read from `results/*.json`. No value is
typed by hand: `make_figures.py` renders every table and figure directly from
those JSON files, so the paper and the raw predictions cannot diverge.

To regenerate the dependency-light fallback PDF (no TeX required) and to audit
that every reported number is reproducible from the raw per-sample records:

```bash
python src/make_pdf.py                   # -> submit/IMKB-Intent.pdf
python src/verify_reproducibility.py     # read-only audit, must print AUDIT: PASS
```

The **primary submission PDF is `submit/IMKB-Intent-CVPR2026.pdf`**, compiled
from the official CVPR 2026 author kit (12 pages, 7 figures, 13 tables, clean
BibTeX, zero overfull boxes). `submit/IMKB-Intent.pdf` is a content-equivalent
backup for machines without TeX. Both are built from the same
`results/*.json`.

To compile the official CVPR LaTeX source (see `paper/`), upload `paper/` as a
zip to [Overleaf](https://www.overleaf.com) and set the compiler to
`pdflatex` + `bibtex`, or run a local TeX engine:

```bash
cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
# or: tectonic main.tex
```

`paper/` is self-contained: it includes `cvpr.sty`, `preamble.tex`,
`ieeenat_fullname.bst`, `main.bib`, `sec/*.tex`, `tables/*.tex` and
`figures/*.png`.

---

## 2. Headline results

Mean over 5 seeds, 800 test intents per seed (400 valid + 400 invalid).
V&C = valid-and-correct; Unsafe = fraction of invalid intents wrongly accepted.

| System | Slot F1 | Exact | Ver. F1 | Unsafe ↓ | V&C ↑ | Reason Acc. |
|---|---|---|---|---|---|---|
| B1 Regex-only | 0.864 | 0.194 | 0.000 | 1.000 | 0.193 | 0.000 |
| B2 Keyword-BOW | 0.966 | 0.794 | 0.000 | 1.000 | 0.748 | 0.000 |
| B3 IMKB-parse only | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.000 |
| **Ours (IMKB + verify)** | **1.000** | **1.000** | **1.000** | **0.000** | **1.000** | **1.000** |

- Paired bootstrap (Ours − B2 on V&C): **+0.252**, 95% CI **[0.233, 0.272]**, 2,000 resamples.
- Per-rule rejection recall V1–V6: **1.000 / 1.000 / 1.000 / 1.000 / 1.000 / 1.000**.
- Error analysis over 5 × 800 pooled test intents: **0 false rejects, 0 unsafe accepts**.
- OOD stress (fail-closed): double-typo exact 0.412 / reject 0.588; unseen-unit exact 0.000 / reject 1.000.
- Efficiency (CPU-only): 0.293 ms/intent, ≈3,410 intents/s.

The in-distribution scores are saturated **by construction** because the
benchmark is generated from the same schema the system reads. The paper states
this explicitly and includes the OOD stress test to characterize the
coverage–safety trade-off. See `paper/sec/5_results.tex` §5.9.

### 2b. Reviewer-driven generalization probes (v2)

Added in response to the AI review (4.5/10, Weak Reject), implemented by
`src/improve_experiments.py` with the ARIS Executor model (ModelScope free Qwen):

- **LLM-authored held-out set**: 40 operator-style intents written by an
  independent LLM with no shared code path with `corpus.py`; gold labels
  filtered by a rule-based consistency check (**27 retained**, 13 discarded)
  and audited by a second independent pass (agreement **1.000**).
- **Learned baseline**: LLM zero-shot parsing on the identical texts.

| System | Slot F1 | Exact | Ver. F1 | Unsafe ↓ | V&C ↑ |
|---|---|---|---|---|---|
| **Ours (IMKB + verify)** | **0.934** | **0.481** | 0.522 | **0.143** | **0.500** |
| LLM zero-shot baseline | 0.792 | 0.000 | **0.833** | 0.286 | 0.000 |

The system is **no longer saturated** on independent text (exact 1.000 → 0.481),
which makes the result falsifiable while retaining a clear V&C advantage over a
learned comparator. Expanded OOD (`results/ood_expanded.json`) reports the
fail-closed cost separately: valid false-reject 0.200 / 0.000 / 0.200 and
invalid unsafe-accept **0.000 / 0.000 / 0.000** for paraphrase / negation /
multi-intent, with V&C 0.800 / 1.000 / 0.650.

### 2c. Third reviewer-driven round (v3)

Responding to the six remaining weaknesses of the v2 review (`review-stage/AI_REVIEW_SCORE_V2.md`),
implemented by `src/improve_v3.py` with the ARIS Executor model (ModelScope free Qwen)
and an ARIS agent run recorded in `review-stage/ARIS_IMPROVEMENT_LOG_V3.md`:

- **Large-scale held-out set**: 507 operator trouble-ticket / shift-handover /
  SON-policy-log style intents authored in independent batches, 138 discarded by
  the independent rule-based gold check, **369 retained**, and 120 audited
  by a second independent annotation pass (agreement 1.000).
- **Fully disclosed learned comparator** on both the held-out set and a fixed
  100-intent subsample of the main benchmark (model, prompt, temperature,
  max tokens, number of calls and runs recorded in `results/llm_baseline_main.json`).
- **3GPP provenance** for all eight metrics (`data/3gpp_provenance.json`), explicitly
  labelled traceability rather than validation against measured KPI counters.
- **Re-framing**: the saturated main benchmark is demoted to a consistency test;
  the large held-out evaluation is the primary generalization evidence.

| System (n=369) | Slot F1 | Exact | Ver. F1 | Unsafe ↓ | V&C ↑ |
|---|---|---|---|---|---|
| **Ours (IMKB + verify)** | 0.973 | 0.805 | 0.820 | 0.165 | 0.915 |
| LLM zero-shot baseline | 0.896 | 0.507 | 0.802 | 0.330 | 0.531 |

Paired bootstrap on V&C over 260 gold-valid intents: **+0.384**,
95% CI [0.319, 0.450]. On the main benchmark the LLM baseline reaches
0.050 exact match vs 1.000 for the symbolic system. These texts
are **LLM-authored in operator-log style, not real operator logs**; the paper
states this explicitly.

---

## 3. Repository layout

```
.
├── data/imkb.json              # the Intent Meta-Knowledge Base (the only source of domain knowledge)
├── data/3gpp_provenance.json   # v3: 3GPP TS 28.552 / 32.425 / 28.312 provenance annotation
├── src/
│   ├── imkb.py                 # load + index the KB
│   ├── corpus.py               # deterministic benchmark generator + gold labels + OOD stress set
│   ├── parser.py               # IMKB-guided, training-free parser
│   ├── verifier.py             # six rule families V1–V6 with reason codes
│   ├── baselines.py            # B1 Regex-only, B2 Keyword-BOW
│   ├── metrics.py              # slot/exact/verification/V&C/reason metrics + paired bootstrap
│   ├── run_experiments.py      # main runner -> results/*.json + results/raw/seed*.json
│   ├── make_figures.py         # JSON -> figures + LaTeX tables
│   ├── improve_experiments.py  # v2: LLM-authored held-out set, LLM baseline, expanded OOD
│   ├── improve_v3.py           # v3: 300+ operator-log-style held-out set, main-benchmark LLM baseline
│   ├── fill_v3.py              # patch paper numbers from results/*.json (no hand-typed values)
│   └── make_pdf.py             # JSON + figures -> standalone PDF (no TeX required)
├── results/
│   ├── *.json                  # all aggregates
│   ├── raw/seed{0..4}.json     # per-sample gold + per-system predictions
│   ├── figures/*.png           # 7 figures used in the paper
│   └── tables/*.tex            # 13 LaTeX tables used in the paper
├── paper/                      # self-contained CVPR 2026 LaTeX project
│   ├── main.tex, main.bib, preamble.tex, cvpr.sty, ieeenat_fullname.bst
│   ├── sec/*.tex               # 8 sections of the English paper
│   ├── tables/, figures/       # copies of the generated artifacts
│   └── main.pdf                # compiled PDF (if a TeX engine was available)
├── submit/
│   ├── IMKB-Intent-CVPR2026.pdf  # PRIMARY: official CVPR 2026 template
│   ├── IMKB-Intent.pdf           # fallback PDF, no TeX required
│   └── README.md
├── idea-stage/IDEA_REPORT.md        # ARIS idea-stage artifact
├── refine-logs/EXPERIMENT_PLAN.md   # ARIS experiment plan artifact
├── review-stage/AUTO_REVIEW.md      # ARIS reviewer/author loop record
├── review-stage/AI_REVIEW_SCORE.md     # real dual-model AI peer review + scores
└── review-stage/ARIS_IMPROVEMENT_LOG.md # ARIS-driven improvement record
├── NARRATIVE_REPORT.md              # ARIS narrative report artifact
├── docs/
│   ├── ARIS_FREE_MODEL_SETUP.md # ModelScope + llm-chat MCP, free-tier ARIS config
│   ├── PUBLISH_TO_GITHUB.md     # create the public repo and push
│   ├── SUBMISSION_CHECKLIST.md  # requirement-by-requirement check
│   └── EXPERIMENT_LOG.md        # real commands, outputs and verification audit
└── requirements.txt
```

---

## 4. ARIS / free-model reproduction

This project follows the ARIS Markdown-only workflow structure
(`/idea-discovery` → `/experiment-bridge` → `/auto-review-loop` →
`/paper-writing`). The corresponding artifacts are kept under `idea-stage/`,
`refine-logs/`, `review-stage/` and `NARRATIVE_REPORT.md`.

The experiments themselves are deliberately **CPU-only and dependency-free**,
so they can be reproduced even without any LLM API key. To re-run the ARIS
agent loop on free models (ModelScope, ≈2,000 free API calls/day), see
[`docs/ARIS_FREE_MODEL_SETUP.md`](docs/ARIS_FREE_MODEL_SETUP.md), which covers
the Anthropic-compatible executor endpoint, the OpenAI-compatible
`llm-chat` MCP reviewer, and the `/auto-review-loop-llm` variant that avoids
the Codex CLI dependency.

---

## 5. Reproducibility statement

- Deterministic: every sample is a pure function of `(seed, split)`.
- No training, no random initialization, no hidden state.
- All aggregates and all per-sample predictions are stored as plain JSON.
- Paper tables/figures are generated from those JSON files, not edited manually.
- Dev splits are used only for a rule-coverage sanity check, never for fitting.

## 6. Citation

```bibtex
@inproceedings{imkb2026,
  title     = {An Intent Meta-Knowledge Base for Joint Parsing and Verification of RAN Optimization Intents},
  author    = {Anonymous},
  booktitle = {CVPR},
  year      = {2026}
}
```

## 7. License

MIT. See `LICENSE`.
