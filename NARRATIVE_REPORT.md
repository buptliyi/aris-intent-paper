# NARRATIVE REPORT — From Idea to Submission

> ARIS `/paper-writing` narrative artifact. This document records the
> chronological research story; the formal results are in `paper/sec/5_results.tex`.

## 1. Starting point

The assignment asked for an English paper built with ARIS, in CVPR 2026
format, with complete experimental results and a public GitHub link. The
available machine had Python 3.13, no GPU, no TeX engine, and no paid API key.
Rather than simulate an LLM pipeline, we chose a research question that can be
answered *exactly* on this hardware: can a single machine-readable schema make
intent parsing and intent verification mutually consistent?

## 2. The design decision

We wrote `data/imkb.json` first. Everything else — the corpus generator, the
parser, the verifier, the baselines, the metrics — reads that one file. The
parser treats it as a lexicon; the verifier treats it as a constraint set.
This "two projections of one schema" decision is the paper's contribution, and
it also made the engineering simple: there is no duplicated domain knowledge
anywhere in the codebase.

## 3. First run and the uncomfortable 1.000

The first complete run produced 1.000 on every in-distribution metric for the
full system. Technically correct, scientifically suspicious. Rather than
publish it as-is, we treated it as a red flag and added an out-of-distribution
stress test in which gold labels are unchanged but the surface expression
leaves the KB's coverage. There the method genuinely degrades — 0.412 exact
match under double typos, 0.000 under unseen units — and, importantly, it
*refuses* instead of hallucinating (0.588 / 1.000 rejection). That failure
case is now one of the paper's main results, not a footnote.

## 4. What the review loop changed

An independent reviewer pass raised eight issues. Three mattered scientifically:

1. The bootstrap compared Ours against an ablation with an identical score,
   producing a zero effect. We switched to the strongest baseline and obtained
   +0.252 with CI [0.233, 0.272].
2. An error analysis exposed 53 false rejects on multi-word unit aliases —
   a real parser bug. Fixing the value extractor removed all of them.
3. Fuzzy matching confused the short alias `tp` with the word `to`, silently
   undermining the V6 unknown-metric class. Short aliases are now excluded
   from the fuzzy pass.

We also corrected an unsupported claim in the efficiency caption: measured
parse-only latency (0.353 ms) is actually *higher* than the full system
(0.293 ms), so verification has no measurable cost on this machine; the
caption now says exactly that instead of quoting a fabricated overhead.

## 5. What the experiments actually prove

Three things, and we say so in §5.7:

- **Consistency.** Because both stages read one schema, parsing and
  verification agree; every rejection cites a specific rule.
- **Attribution.** Ablations isolate exactly which grounding component or
  rule is responsible for each gain (e.g. removing V1 raises unsafe accepts
  to 0.168 while parse accuracy stays 1.000).
- **Safety.** Under coverage gaps the system fails closed.

They do **not** prove human-level language understanding, and the paper's
Limitations section lists the synthetic closed-world benchmark, the finite KB,
the coverage–safety trade-off, the absence of a learned component, and the
lack of end-to-end network validation.

## 6. Deliverables

- `paper/main.tex` + `paper/sec/*.tex`: full English paper, CVPR 2026
  author-kit, double-blind anonymous.
- `submit/*.pdf`: submission-ready PDF(s).
- `results/`: all aggregates, all 5 × 800 per-sample predictions, 5 figures,
  7 auto-generated LaTeX tables.
- `README.md`, `requirements.txt`, `.gitignore`, `LICENSE`: reproducible repo.
- `idea-stage/`, `refine-logs/`, `review-stage/`, `NARRATIVE_REPORT.md`:
  ARIS workflow artifacts.
- `docs/ARIS_FREE_MODEL_SETUP.md`: how to re-run the ARIS agent loop on
  ModelScope free models with the `llm-chat` MCP reviewer.

## 7. Reproduce

```bash
python -m pip install -r requirements.txt
python src/run_experiments.py
python src/make_figures.py
python src/make_pdf.py
```
