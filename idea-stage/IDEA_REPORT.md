# IDEA REPORT — Intent Meta-Knowledge Base for RAN Intents

> ARIS `/idea-discovery` artifact. Domain: intent-based networking (IBN) for
> radio access network (RAN) optimization.

## 1. Problem statement

IBN standards (RFC 9315, 3GPP TS 28.312) require an intent to be *translated*
and *validated* before it is enacted. In practice these two capabilities are
built independently: neural semantic parsers are evaluated on parse accuracy
only, while validation assumes an already-clean structured input. This creates
a **consistency gap** — a parser can emit a fluent but physically illegal
intent, and a verifier that does not share the parser's schema cannot reliably
flag it.

## 2. Candidate ideas considered

| ID | Idea | Feasibility on CPU-only, free setup | Verdict |
|---|---|---|---|
| A | Fine-tune an LLM for end-to-end intent parsing | Needs GPU + paid API | Rejected |
| B | Prompt a free LLM to both parse and self-verify | Non-deterministic; hard to reproduce; no audit trail | Rejected |
| C | Regex/keyword parser + hand-written post-hoc checks | No shared schema; rules duplicated in code | Baseline only |
| **D** | **One machine-readable IMKB used as lexicon for the parser AND constraint set for the verifier** | **Pure Python, deterministic, fully auditable** | **Selected** |

## 3. Core hypothesis

**H1 (shared schema).** If parsing and verification are two projections of one
schema, then every accepted structured intent is consistent with the declared
domain by construction, and every rejection can cite the exact violated entry.

**H2 (grounding).** Alias sets, unit normalization tables and bounded fuzzy
matching derived from the schema recover surface noise (synonyms, unit
variants, typos) without any training data.

**H3 (fail-closed).** Under a knowledge-base coverage gap, a verifier that
receives explicit "ungroundable" states will refuse rather than emit a
plausible-but-wrong structure.

## 4. Novelty

The parser and the verifier are **not two modules**; they are two read-only
views of `data/imkb.json`. No alias, range, operator compatibility or rule is
duplicated in code. This makes (a) decisions auditable via reason codes,
(b) rule ablation well-defined, and (c) the coverage–safety trade-off
measurable.

## 5. Risk analysis (pre-experiment)

| Risk | Mitigation |
|---|---|
| Synthetic benchmark saturates to 1.000 and looks fabricated | Add an OOD stress test with unchanged gold labels; report fail-closed rejection; state the limitation in the paper |
| Bootstrap shows no significant difference | Compare against the strongest *baseline* (B2), not against the parse-only ablation (B3), whose V&C equals Ours |
| Short aliases collide with common words under fuzzy matching | Exclude aliases shorter than 4 characters from the fuzzy pass |
| Multi-word unit aliases are not captured by a single-token regex | Rewrite multi-word aliases to canonical spelling before value extraction |

## 6. Constraints from the assignment

- Paper must be in English, CVPR 2026 author-kit format.
- PDF must contain **complete experimental results**.
- A **publicly accessible GitHub code link** must accompany the submission.
- Environment: CPU-only Windows, no GPU, no TeX Live, no paid API key.
  → All experiments are standard-library Python; PDF is produced without a
    system TeX install (see `src/make_pdf.py`) while the official CVPR LaTeX
    source is kept for Overleaf compilation.

## 7. Selected idea

Idea **D**, instantiated as `data/imkb.json` (8 metrics, 4 operators, 5 scope
types, 6 verification rules) with a deterministic benchmark generator and a
training-free parser + rule verifier. Hypotheses H1–H3 are tested in
`refine-logs/EXPERIMENT_PLAN.md` and reported in `paper/sec/5_results.tex`.
