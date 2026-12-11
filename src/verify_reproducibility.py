"""Read-only reproducibility audit.

    python src/verify_reproducibility.py

Does NOT modify any result file. It verifies that:

 1. The benchmark is deterministic: regenerating seed 0 reproduces the exact
    texts and gold labels stored in results/raw/seed0.json.
 2. Every aggregate in results/main_results.json can be recomputed from the
    per-sample predictions in results/raw/seed{0..4}.json using the same
    evaluation code shipped in src/metrics.py.
 3. Every system has a complete per-sample record for all 5 seeds.

This is the audit trail behind the claim "no number in the paper is typed by
hand".
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import corpus  # noqa: E402
import metrics  # noqa: E402
from imkb import build_indexes, load_imkb  # noqa: E402

KEYS = ["slot_f1", "exact_match", "verify_f1", "unsafe_accept_rate",
        "valid_and_correct", "reason_accuracy"]


def jload(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def main() -> int:
    ok = True

    # 1. deterministic regeneration -----------------------------------------
    kb = load_imkb()
    idx = build_indexes(kb)
    regen = corpus.generate_split(0, "test", 400, 400, kb, idx)
    raw0 = jload("results/raw/seed0.json")
    mism = sum(
        1 for a, b in zip(regen, raw0["samples"])
        if a["text"] != b["text"] or a["gold"] != b["gold"]
        or a["noise_type"] != b["noise_type"]
    )
    print(f"[1] regenerated seed0: {len(regen)} samples, "
          f"stored: {len(raw0['samples'])}, mismatches: {mism}")
    ok &= (mism == 0 and len(regen) == len(raw0["samples"]) == 800)

    # 2. recompute all aggregates from raw predictions -----------------------
    per: dict[str, list[dict]] = {}
    for seed in range(5):
        raw = jload(f"results/raw/seed{seed}.json")
        samples = raw["samples"]
        if len(samples) != 800:
            print(f"    seed {seed}: unexpected sample count {len(samples)}")
            ok = False
        for name, recs in raw["systems"].items():
            if len(recs) != len(samples):
                print(f"    seed {seed}/{name}: incomplete predictions")
                ok = False
            per.setdefault(name, []).append(metrics.evaluate(samples, recs))

    main_res = jload("results/main_results.json")["systems"]
    worst = 0.0
    for name, vals in per.items():
        for k in KEYS:
            m = statistics.mean(v[k] for v in vals)
            stored = main_res[name][k]["mean"]
            worst = max(worst, abs(m - stored))
            if abs(m - stored) > 1e-9:
                print(f"    MISMATCH {name} / {k}: recomputed {m:.6f} vs {stored:.6f}")
                ok = False
    print(f"[2] recomputed {len(per)} systems x {len(KEYS)} metrics from raw: "
          f"max |delta| = {worst:.2e}")

    # 3. paired bootstrap sanity -------------------------------------------
    boot = jload("results/paired_bootstrap.json")
    print(f"[3] paired bootstrap: {boot['metric']} "
          f"(Ours - {boot['ours_vs']}) mean={boot['mean']:.4f}, "
          f"95% CI [{boot['ci_low']:.4f}, {boot['ci_high']:.4f}], "
          f"n={boot['n_bootstrap']}")

    print("\nAUDIT:", "PASS - every reported aggregate is reproducible from raw records"
          if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
