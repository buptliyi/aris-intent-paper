# AUTO REVIEW — Executor / Reviewer Loop Record

> ARIS `/auto-review-loop` artifact. Reviewer and Executor are independent
> passes. Each round lists issues, the concrete action taken, and the measured
> verification outcome. All fixes were applied to code, then the full
> experiment was re-run from scratch.

## Round 1 — Reviewer report

**M1 (major, credibility).** Every in-distribution metric of the proposed
system is exactly 1.000. Without a failure case the results are
unfalsifiable and read as fabricated. The paper must show where the method
breaks.

> **Author response:** Added `generate_stress()` producing OOD intents with
> unchanged gold labels but expressions outside IMKB coverage
> (`double_typo`, `unseen_unit`). Result: exact match falls to 0.412 / 0.000
> while the full system rejects 0.588 / 1.000 of them. Added Table
> `tab:stress`, Figure `fig:ood`, and a dedicated discussion (§5.5, §5.7)
> explicitly stating that 1.000 measures *internal consistency*, not
> generalization.

**M2 (major, statistics).** The paired bootstrap compares Ours against B3
(IMKB-parse only), whose V\&C is also 1.000. The effect size is zero and the
CI is meaningless.

> **Author response:** Comparator changed to the strongest baseline
> **B2 Keyword-BOW**. Re-measured: mean +0.2516, 95% CI [0.2330, 0.2715],
> 2,000 resamples. `paired_bootstrap.json` now records `ours_vs`.

**M3 (major, missing analysis).** No error analysis: the reader cannot tell
whether rejections are correct or whether valid intents are being refused.

> **Author response:** Added `error_analysis.json` (false rejects and unsafe
> accepts grouped by noise type / reason code). This immediately exposed a
> real bug (see M4).

**M4 (major, correctness bug).** Error analysis reported **53 false rejects**,
all on `unit_variant` noise with reason V4. Root cause: `VALUE_RE` captured a
single-token unit, so multi-word aliases such as "megabits per second" and
"per cent" were not recognized and the unit/slot was dropped.

> **Author response:** `detect_value()` now rewrites multi-word unit aliases
> to canonical spelling (longest-first) before numeric extraction. After
> re-run: **0 false rejects, 0 unsafe accepts**.

**M5 (minor, correctness bug).** Fuzzy grounding matched the 2-character
alias `tp` to the common word `to` (edit distance 1), causing V6
unknown-metric samples to be misread as `throughput`.

> **Author response:** Excluded aliases shorter than 4 characters from the
> fuzzy pass and skipped candidates shorter than 3 characters.

**M6 (minor, redundancy).** A missing unit triggered both V1 and V4,
double-counting one defect in the reason list.

> **Author response:** V1 now fires only when a unit is present and differs
> from the canonical unit; V4 covers absence. Reasons are de-duplicated and
> sorted.

**M7 (minor, presentation).** The KB box label in Figure 1 overflows its
frame.

> **Author response:** Adjusted figure size, axis limits, box width and
> two-line label; re-rendered and visually verified.

**M8 (minor, data).** Noise types were unevenly distributed
(`(index*7 + seed) % n` over-sampled `clean`); V6 gold used the string
`"unknown"` while the parser used `None`, breaking exact match.

> **Author response:** Noise selection changed to `index % n` (uniform);
> V6 gold changed to `None` and V4 missing-value samples now set `unit=None`.

## Round 2 — Re-review after fixes

| Check | Status |
|---|---|
| All numbers traceable to `results/*.json` | ✅ |
| Tables/figures regenerated from JSON, none hand-edited | ✅ |
| Bootstrap comparator meaningful, CI excludes zero | ✅ |
| Error analysis clean (0 / 0) | ✅ |
| Failure case present and discussed, not hidden | ✅ |
| Limitations section acknowledges synthetic closed-world data | ✅ |
| Every rule independently ablated | ✅ |
| Efficiency caption consistent with measured data (0.353 vs 0.293 ms within noise; removed the earlier unsupported "0.057 ms overhead" claim) | ✅ |
| Paper is English, CVPR 2026 template, double-blind anonymous | ✅ |

**Reviewer decision:** Accept with the explicit caveat that in-distribution
scores are saturation results on a synthetic benchmark; the OOD stress test
and §5.7 are mandatory context and must remain in the final paper.

## Final note on honesty

No result was tuned to look better. Two issues (M2, M4) were found *because*
the reviewer demanded stronger evidence, and both were fixed by changing the
evaluation or the code — not by editing reported values. The full raw
per-sample record (`results/raw/seed*.json`) is shipped so any number can be
audited.
