# Idea Discovery Report

**Direction**: Intent Meta-Knowledge Base (IMKB) for joint parsing and verification of RAN optimization intents
**Date**: 2026-12-15
**Pipeline**: research-lit → idea-creator → novelty-check → research-review → research-refine-pipeline
**Run**: `imkb-ran-intents-20261215` (state: `.aris/runs/imkb-ran-intents-20261215.json`)

> Re-run of the idea-discovery pipeline on top of the existing baseline
> deliverable. The prior report is preserved at
> `idea-stage/IDEA_REPORT.md.bak-20261215`. Constraints inherited from the
> assignment: **CPU-only, no GPU, no paid API**, deterministic pure-Python
> experiments, English CVPR 2026 double-blind paper, no fabricated numbers
> (every value traceable to `results/*.json`).

---

## Executive Summary

*(finalized in Phase 5)*

## Literature Landscape

*(Phase 1 — written 2026-12-15; sources: arXiv API, Semantic Scholar Graph API,
OpenAlex, 19 queries, 197 unique works deduplicated, 80 relevance-filtered.
Raw retrieval logs: `.s-tmp/lit_survey_raw.json`, `.s-tmp/lit_round2.json`,
`.s-tmp/lit_round3.json`. Gemini broad-discovery source: not available on this
host (no `gemini-cli`); WebSearch also unavailable (search proxy refused);
landscape built from the three indexed APIs above plus direct arXiv-ID fetches.)*

### Research direction

The system under development sits at the intersection of three literatures:
**intent-based networking (IBN) for 5G/B5G RAN**, **knowledge/schema-grounded
semantic parsing**, and **symbolic verification of generated artifacts**.
IBN standards (RFC 9315; 3GPP TS 28.312; TM Forum common intent model) require
an operator intent to be *translated* into low-level configuration and
*validated/assured* before enactment. In practice the translation (parsing) and
assurance (verification) capabilities are built, trained, and evaluated
**separately**, which creates a consistency gap: a fluent parse can be
physically illegal, and a verifier that does not share the parser's schema
cannot reliably flag it.

### Cluster 1 — IBN and 5G/B5G network management

Established area with heavy survey activity:
- *A Survey on Intent-Based Networking*, IEEE COMST (2022, 515 cites) and
  *Intent-Based Networking — Concepts and Definitions* (2022, 363 cites) define
  the intent lifecycle: collect → translate → validate/assure → deploy.
- *End-to-End Intent-Based Networking* (IEEE Comm. Mag., 2021, 107 cites),
  *Refining Network Intents for Self-Driving Networks* (2018, 131 cites),
  *Provenance for Intent-Based Networking* (NetSoft 2020), *P4I/O: Intent-Based
  Networking with P4* (NetSoft 2019, 89 cites) cover intent refinement,
  provenance, and data-plane compilation.
- *Intent-Based Networking for 5G, B5G, and 6G: An Overview* (2025) and
  *Intent-based networks for 6G* (Dig. Commun. Netw., 2020, 169 cites) frame
  RAN-specific intent management and zero-touch operation.
- RAN optimization proper (RL for slicing, cloud-RAN resource allocation,
  ML in SON) is a large, orthogonal literature (e.g. *ML in a 5G SA SON*,
  2020; *RL for slicing in a 5G flexible RAN*, JLT 2019, 120 cites).
  It supplies the *content* (metrics, KPIs, operator actions) but not the
  parsing/verification machinery.

**Gap**: the IBN literature treats translation and validation as distinct
lifecycle stages implemented in distinct components; no work makes the two
*read the same machine-readable artifact* and exploits that for auditability.

### Cluster 2 — LLM-driven intent extraction / translation for networks

A 2024–2026 wave applies LLMs to intent-based management:
- *Towards Intent-Based Network Management: LLMs for Intent Extraction in 5G
  Core Networks* (DRCN 2024, 113 cites) — custom LLM for intent extraction.
- *Semantic Routing for LLM-Assisted IBN 5G Core Management* (Globecom 2024,
  47 cites) — router in front of LLMs to cut cost/latency.
- *Towards End-to-End Network Intent Management with LLMs* (arXiv 2504.13589,
  2025) — closed/open models generating RAN+core configurations; proposes the
  FEACI evaluation metric.
- *LLM-based policy generation for intent-based management of applications*
  (2024) — few-shot decomposition of intents into policy/action chains.
- *NLP Powered Intent Based Network Management for Private 5G* (IEEE Access
  2023, 67 cites); *Hey, Lumi!* (2021, 163 cites) — earlier NL-UI work.
- *Network Configuration Intent Parsing Equipped with a DeBERTa-Based Joint
  Model* (GINES 2026) — neural joint model for config-intent parsing.
- **Closest competitor (2026)**: *Semantic Routing Framework for Multi-Domain
  Telecom IBN* (arXiv 2610.24487, Oct 2026) — fine-tuned
  sentence-transformer classification over a 3GPP TS 28.312-aligned taxonomy
  (5 routes / 22 branches, 1,100-intent codebook) plus a **branch-aware,
  template-driven rule-based translation module** with explicit missing-field
  detection. Reports 99.02%/94.61% route/branch accuracy, 96.24% translation.
  Differentiator vs ours: it *trains* an encoder (GPU/data), its rule module is
  a per-branch template set rather than a schema shared with the verifier, and
  it has no verification stage, no reason codes, no per-rule ablation.
- **Concurrent 2026**: *Benchmarking the Maturity of LLMs for O-RAN*
  (arXiv 2612.12787, Dec 2026) — three-level O-RAN LLM benchmark; Level 2
  validates proposed configuration changes **by simulation** (intent success
  40% for best local model). Validates *outcomes*, not *parse structure*, and
  needs a simulator + GPU-class models.
- **Concurrent 2026**: *Criticality-Based Guard Rail Validation (GRV) for AI
  Agent Decisions in Autonomous Telecom Networks* (arXiv 2607.02210, Jul 2026) —
  runtime interception of AI decisions with weighted criticality scoring and
  graduated validation (bounds checking etc.). Validates *decisions/actions at
  runtime*, post-hoc and policy-weighted, not the well-formedness of a parsed
  intent against a domain schema.
- *INTA: Intent-Based Translation for Network Configuration with LLM Agents*
  (arXiv 2501.08760, 2025) — LLM agents translating device configurations via
  an intermediate intent representation, syntax-checked and semantically
  refined; config-to-config translation, not NL-intent parsing+verification.

**Gap**: all of these parse with trained models (neural encoders/LLMs) and,
where they check, check with a *separate* mechanism (syntax checker,
simulation, runtime guard-rails, per-branch templates). None offers a
training-free, fully deterministic parse+verify pair derived from one schema
with per-decision reason codes and per-rule causal attribution.

### Cluster 3 — Knowledge-grounded intent validation

- *Knowledge Graph Embedding in Intent-Based Networking* (arXiv 2405.07850,
  2024) — maps business intents to configurations via a custom intent
  knowledge graph (TM Forum intent common model); KGE (Gaussian embeddings)
  for service prediction + **intent validation/assurance before deployment**
  (>80% verification accuracy in simulation). Closest prior work to
  "validate intents against domain knowledge", but: (a) neural embeddings,
  (b) validation is a learned classifier, not a decidable rule set, (c) no
  reason codes / no per-rule ablation, (d) scope is service orchestration,
  not RAN optimization metric intents.
- *Bridging Language Models and Formal Methods for Intent-Driven Optical
  Network Design* (AICCSA 2025) — formal-methods checking of LLM-generated
  intent-driven designs (verification by theorem proving, not schema rules).
- *CIT-CAD: Constraint Intent Tree-based CAD Code Generation and Verification*
  (arXiv 2609.07434, 2026) — same *pattern* (explicit intent structure used to
  check generated artifacts) but in CAD code generation, not networking.

**Gap**: knowledge-grounded validation exists as learned classifiers or formal
methods; a *decidable, schema-derived* rule family with auditable reason codes
on RAN optimization intents is unoccupied.

### Cluster 4 — Schema/KG-grounded semantic parsing (NLP side)

- Grounded semantic parsing: *Uni-Parser* (EMNLP 2022) — unified parser for
  KB and DB questions; classic line from NLDB interfaces (*Time, Tense and
  Aspect in NL Database Interfaces*, 1998) through induced-grammar grounding.
- Schema-guided parsing: *RAT-SQL* (ACL 2020, 1108 cites) — relation-aware
  schema linking for text-to-SQL; *Schema-Anchored Latent Reasoning for
  Semantic Parsing-Based KBQA* (2026); *PARSE: LLM Driven Schema Optimization
  for Reliable Entity Extraction* (EMNLP 2025, 28 cites) — schema used to
  repair/steer LLM extraction.
- Intent detection + slot filling: *BERT for Joint Intent Classification and
  Slot Filling* (2019, 786 cites); co-interactive transformer (ICASSP 2021,
  181 cites); many 2024–2026 joint-model and continual-learning variants.
  All trained; none training-free, none with a verification stage.
- *LogNLQ: NL Log Querying with Parser-Induced and Semantically Grounded
  Schemas* (arXiv 2607.03884, 2026) — parser induces the schema from logs and
  grounding makes queries executable over it. Same *schema-as-executable-
  contract* philosophy; different domain (log querying), and the schema is
  induced per-log, not a curated domain KB.

**Gap**: schema grounding is standard in NL parsing, but the schema is used to
*produce* output; using it *again* as the complete constraint set of a
downstream verifier — so that parse and verification are two read-only
projections of one file — is not present in this literature.

### Cluster 5 — Neuro-symbolic verification of generated artifacts

- *Hybrid-Code v2: Zero-Hallucination Clinical ICD-10 Coding via
  Neuro-Symbolic Verification and Automated KB Expansion* (arXiv
  2512.23743) — neural candidate generation + multi-layer symbolic KB
  verification (format, grounding, negation, temporal, exclusion); 0%
  Type-I hallucination **by construction**; +40% coverage over pure rule
  systems; automated KB expansion. Strongest methodological precedent for
  "verifier makes hallucination structurally impossible"; domain is clinical
  coding, KB is manually curated (with auto-expansion), and there is no
  parser side (input is a code candidate, not a free-text parse).
- Constrained decoding for structured output (*Fast Structured Decoding for
  Sequence Models*, 2019; 2026 follow-ups on small-LLM scale effects) —
  enforces structure at generation time; does not verify domain legality.
- Rule-base verification literature (KB consistency, Petri-net / graph-based
  checks, 1990–2026) — classic knowledge-engineering line; none applied to
  NL-parsed intents.

**Gap**: the "zero-hallucination by construction" pattern has been validated in
one adjacent domain (clinical coding) with a *separate* generator; the open
question is whether the same guarantee transfers to *free-text RAN intent*
parsing where the generator is itself training-free and schema-guided.

### Cross-cutting findings

1. **Translation ≠ verification in every surveyed system.** Even the most
   modern 2026 telecom systems (2610.24487, 2612.12787, 2607.02210,
   2405.07850) keep parse/translate and check as different components with
   different inputs, data, and failure modes.
2. **Determinism and auditability are claimed but rarely demonstrated.**
   "Hallucination-free" claims in 2026 telecom work rest on template
   determinism or simulation checks; no published RAN-intent system reports
   per-sample gold+prediction traces, per-rule rejection recall, or a
   paired-bootstrap significance test on a safe-accept metric.
3. **CPU-only, dependency-free reproducibility is absent.** All IBN parsing
   work trains encoders or calls LLMs; the nearest "deterministic" systems are
   template engines without a parser.
4. **Fail-closed behavior under KB coverage gaps is uncharacterized.** OOD /
   unseen-metric behavior is not reported in any surveyed RAN-intent system.
5. **Venue fit note (for the writing stage).** The topic is
   telecommunications/NLP; CVPR 2026 is the *assigned* venue. The paper will
   be framed around the general ML problem (schema-grounded joint parsing and
   verification with a zero-unsafe-accept guarantee and full auditability),
   with RAN optimization as the instantiation domain — the same framing the
   baseline paper already uses.

### Closest-work table

| Work | Year | Parse | Verify | Trained? | Shared schema? | Reason codes | RAN-intent scope |
|---|---|---|---|---|---|---|---|
| Semantic Routing Multi-Domain Telecom IBN (2610.24487) | 2026 | FT sentence-transformer + template rules | missing-field detection only | yes (encoder) | no | partial | telecom IBN (RAN + core + transport) |
| LLMs for O-RAN benchmark (2612.12787) | 2026 | LLM proposal | simulator check | yes (LLM) | no | no | O-RAN |
| GRV guard rails (2607.02210) | 2026 | (agent decisions) | runtime criticality + bounds | n/a | no | no | autonomous telecom |
| KG-Embedding IBN (2405.07850) | 2024 | KGE intent→service | learned validation classifier | yes (KGE) | no | no | service orchestration (TM Forum) |
| INTA (2501.08760) | 2025 | LLM agent | syntax + semantic refine | yes (LLM) | no | no | config translation |
| Hybrid-Code v2 (2512.23743) | 2025/26 | (code candidate in) | multi-layer symbolic KB | yes (neural side) | KB is verifier-only | partial | clinical coding |
| LogNLQ (2607.03884) | 2026 | schema-induced tables | executable-SQL grounding | no | induced schema | no | log querying |
| **Ours (IMKB)** | — | **training-free, IMKB-guided** | **IMKB-derived rule families V1–V6** | **no** | **yes (one file)** | **yes** | **RAN optimization intents** |

### Identified structural gaps (candidate wedges for Phase 2)

- **G1 (shared schema):** a single machine-readable schema serving *simultaneously* as parser lexicon and verifier constraint set, with both stages read-only over it.
- **G2 (causal rule attribution):** per-rule ablation that attributes unsafe accepts to individual verification rules (only meaningful when rules are schema-derived, not hand-written per-branch templates).
- **G3 (fail-closed characterization):** explicit OOD / coverage-gap behavior measurement (rejection rate, no plausible-but-wrong output) — absent from all surveyed RAN-intent systems.
- **G4 (deterministic auditability):** per-sample gold+prediction traces, paired-bootstrap on safe-accept metrics, CPU-only reproducibility, zero training — absent from all surveyed systems.

## Ranked Ideas

*(Phase 2 — pending; ideas generated below the landscape, filtered for
CPU-only feasibility, then piloted.)*

## Novelty Verification

*(Phase 3 — pending deep multi-source novelty check of the surviving idea(s);
closest-work table above is the Phase-1 quick pass.)*

## External Critical Review

*(Phase 4 — pending cross-model senior review via the configured reviewer.)*

## Refined Proposal

*(Phase 4.5 — pending; outputs will land in `refine-logs/`.)*

## Eliminated Ideas

*(accumulated across phases.)*

## Next Steps

- [ ] Phase 2: idea generation + filtering + pilots
- [ ] Phase 3: deep novelty verification (reviewer-bearing)
- [ ] Phase 4: external critical review (reviewer-bearing)
- [ ] Phase 4.5: method refinement + experiment plan
- [ ] Phase 5: finalize report, evidence gate, research contract, HTML render
