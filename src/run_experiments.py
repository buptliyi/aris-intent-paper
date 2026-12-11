"""Main experiment runner.

Reproduces every number reported in the paper:

    python src/run_experiments.py

Outputs (all plain JSON/CSV, no hidden state):
    results/main_results.json, ablation.json, robustness.json,
    verification.json, efficiency.json, dataset_stats.json,
    paired_bootstrap.json, dev_rule_coverage.json,
    results/raw/seed{0..4}.json
"""

from __future__ import annotations

import json
import statistics
import time
from collections import Counter
from pathlib import Path

import baselines
import corpus
import metrics
import parser as P
import verifier as V
from imkb import build_indexes, load_imkb

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
RAW = RES / "raw"
SEEDS = [0, 1, 2, 3, 4]
N_TEST_VALID, N_TEST_INVALID = 400, 400
N_DEV_VALID, N_DEV_INVALID = 80, 80


def rules_without(*codes) -> dict:
    r = {c: True for c in V.ALL_RULES}
    for c in codes:
        r[c] = False
    return P.cfg_with(rules=r)


SYSTEMS = {
    "B1 Regex-only": ("baseline", "regex"),
    "B2 Keyword-BOW": ("baseline", "keyword"),
    "B3 IMKB-parse only": ("ours", P.cfg_with(rules={c: False for c in V.ALL_RULES})),
    "Ours (IMKB + verify)": ("ours", P.cfg_with()),
}

ABLATIONS = {
    "Full": P.cfg_with(),
    "w/o synonym grounding": P.cfg_with(synonyms=False),
    "w/o unit normalization": P.cfg_with(unit_norm=False),
    "w/o fuzzy grounding": P.cfg_with(fuzzy=False),
    "w/o V1 unit legality": rules_without("V1"),
    "w/o V2 range validity": rules_without("V2"),
    "w/o V3 operator compat.": rules_without("V3"),
    "w/o V5 constraint consist.": rules_without("V5"),
    "w/o verifier": P.cfg_with(rules={c: False for c in V.ALL_RULES}),
}


def slim(rec: dict) -> dict:
    p = rec["parsed"]
    v = rec["verification"]
    return {
        "parsed": {
            "metric": p["metric"], "operator": p["operator"],
            "target_value": p["target_value"], "unit": p["unit"],
            "scope_type": p["scope_type"], "scope_id": p["scope_id"],
            "constraints": p["constraints"],
        },
        "verification": {"valid": v["valid"], "reasons": v["reasons"]},
    }


def predict(samples: list[dict], spec: tuple, kb: dict, idx: dict) -> list[dict]:
    kind, cfg = spec
    out = []
    for s in samples:
        if kind == "baseline":
            parsed = baselines.parse_baseline(s["text"], kb, idx, cfg)
            ver = dict(baselines.ACCEPT_ALL)
        else:
            parsed = P.parse(s["text"], kb, idx, cfg)
            ver = V.verify(parsed, kb, idx, cfg)
        out.append({"parsed": parsed, "verification": ver})
    return out


def aggregate(per_seed: dict[str, list[dict]]) -> dict:
    keys = ["slot_f1", "exact_match", "verify_f1", "unsafe_accept_rate",
            "valid_and_correct", "reason_accuracy"]
    out = {}
    for name, vals in per_seed.items():
        out[name] = {}
        for k in keys:
            xs = [v[k] for v in vals]
            out[name][k] = {"mean": statistics.mean(xs), "std": statistics.stdev(xs) if len(xs) > 1 else 0.0}
    return out


def main() -> None:
    RES.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    kb, idx = load_imkb(), build_indexes(load_imkb())

    main_seed: dict[str, list[dict]] = {n: [] for n in SYSTEMS}
    abl_seed: dict[str, list[dict]] = {n: [] for n in ABLATIONS}
    robust_seed: dict[str, list[dict]] = {n: [] for n in ["B1 Regex-only", "B2 Keyword-BOW", "Ours (IMKB + verify)"]}
    verif_seed: list[dict] = []
    stress_seed: dict[str, list[dict]] = {n: [] for n in SYSTEMS}
    dataset_counter: Counter = Counter()
    boot_a: list[int] = []          # Ours valid-and-correct flags
    boot_b: list[int] = []          # B2 valid-and-correct flags
    dev_coverage: dict = {}
    err: dict = {"false_reject_by_noise": Counter(), "false_reject_by_reason": Counter(),
                 "n_false_reject": 0, "n_unsafe_accept": 0}

    for seed in SEEDS:
        test = corpus.generate_split(seed, "test", N_TEST_VALID, N_TEST_INVALID, kb, idx)
        dev = corpus.generate_split(seed, "dev", N_DEV_VALID, N_DEV_INVALID, kb, idx)

        for s in test:
            dataset_counter[f"noise:{s['noise_type']}"] += 1
            dataset_counter[f"metric:{s['gold']['metric']}"] += 1
            dataset_counter[f"violation:{s['gold']['violation']}"] += 1
        dataset_counter["valid"] += sum(s["gold"]["valid"] for s in test)
        dataset_counter["invalid"] += sum(not s["gold"]["valid"] for s in test)

        raw_payload: dict = {
            "seed": seed,
            "samples": [{"id": s["id"], "text": s["text"], "noise_type": s["noise_type"],
                         "gold": s["gold"]} for s in test],
            "systems": {},
        }

        for name, spec in SYSTEMS.items():
            recs = predict(test, spec, kb, idx)
            ev = metrics.evaluate(test, recs)
            main_seed[name].append(ev)
            raw_payload["systems"][name] = [slim(r) for r in recs]
            if name in robust_seed:
                robust_seed[name].append(ev["by_noise"])
            if name == "Ours (IMKB + verify)":
                verif_seed.append(ev["by_violation"])
                boot_a.extend(metrics.valid_correct_flags(test, recs))
                for s, r in zip(test, recs):
                    if s["gold"]["valid"] and not r["verification"]["valid"]:
                        err["n_false_reject"] += 1
                        err["false_reject_by_noise"][s["noise_type"]] += 1
                        for code in r["verification"]["reasons"]:
                            err["false_reject_by_reason"][code] += 1
                    if (not s["gold"]["valid"]) and r["verification"]["valid"]:
                        err["n_unsafe_accept"] += 1
            if name == "B2 Keyword-BOW":
                boot_b.extend(metrics.valid_correct_flags(test, recs))

        for name, cfg in ABLATIONS.items():
            recs = predict(test, ("ours", cfg), kb, idx)
            abl_seed[name].append(metrics.evaluate(test, recs))

        # OOD stress set (Sec. 5.7): expressions outside the IMKB coverage
        stress = corpus.generate_stress(seed, 200, kb, idx)
        for name, spec in SYSTEMS.items():
            recs = predict(stress, spec, kb, idx)
            by: dict = {}
            for s, r in zip(stress, recs):
                k = s["noise_type"]
                by.setdefault(k, {"n": 0, "exact": 0, "reject": 0})
                by[k]["n"] += 1
                by[k]["exact"] += int(metrics.exact_match(s["gold"], r["parsed"]))
                by[k]["reject"] += int(not r["verification"]["valid"])
            stress_seed[name].append({
                k: {"exact_match": v["exact"] / v["n"],
                    "reject_rate": v["reject"] / v["n"], "n": v["n"]}
                for k, v in by.items()
            })

        # dev split: rule-coverage sanity check (no parameter fitting)
        dev_recs = predict(dev, ("ours", P.cfg_with()), kb, idx)
        counts = Counter()
        for s, r in zip(dev, dev_recs):
            for code in r["verification"]["reasons"]:
                counts[code] += 1
        dev_coverage[str(seed)] = dict(counts)

        with (RAW / f"seed{seed}.json").open("w", encoding="utf-8") as f:
            json.dump(raw_payload, f, indent=1, ensure_ascii=False)
        print(f"[seed {seed}] test={len(test)} dev={len(dev)} done")

    main_res = aggregate(main_seed)
    abl_res = aggregate(abl_seed)

    # robustness: mean over seeds for selected systems
    noise_keys = sorted(corpus.NOISE_TYPES)
    robust = {
        name: {
            nk: {
                "exact_match": statistics.mean([v[nk]["exact_match"] for v in vals]),
                "reject_recall": statistics.mean([v[nk]["reject_recall"] for v in vals]),
                "n": vals[0][nk]["n"],
            }
            for nk in noise_keys
        }
        for name, vals in robust_seed.items()
    }

    vio_keys = ["V1", "V2", "V3", "V4", "V5", "V6"]
    verification = {
        k: {"recall": statistics.mean([v[k]["recall"] for v in verif_seed]),
            "n": verif_seed[0][k]["n"]}
        for k in vio_keys
    }

    # ---- efficiency: measured wall-clock, 3 repetitions ----
    eff_samples = corpus.generate_split(99, "eff", 500, 500, kb, idx)
    efficiency = {}
    for name, spec in SYSTEMS.items():
        times = []
        for _ in range(3):
            t0 = time.perf_counter()
            predict(eff_samples, spec, kb, idx)
            times.append((time.perf_counter() - t0) / len(eff_samples) * 1000)
        ms = statistics.mean(times)
        efficiency[name] = {"ms_per_intent": ms, "intents_per_second": 1000.0 / ms,
                            "n": len(eff_samples), "repetitions": 3}

    boot = metrics.paired_bootstrap(boot_a, boot_b, n=2000, seed=2026)

    stress_res = {
        name: {
            k: {
                "exact_match": statistics.mean([v[k]["exact_match"] for v in vals]),
                "reject_rate": statistics.mean([v[k]["reject_rate"] for v in vals]),
                "n": vals[0][k]["n"],
            }
            for k in ["double_typo", "unseen_unit"]
        }
        for name, vals in stress_seed.items()
    }

    payloads = {
        "main_results.json": {"seeds": SEEDS, "systems": main_res},
        "ablation.json": {"seeds": SEEDS, "ablations": abl_res},
        "robustness.json": {"noise_types": noise_keys, "systems": robust},
        "verification.json": {"by_violation": verification},
        "stress.json": {"note": "OOD expressions outside IMKB coverage; gold labels unchanged",
                        "n_per_seed": 200, "seeds": len(SEEDS),
                        "stress_types": ["double_typo", "unseen_unit"],
                        "systems": stress_res},
        "efficiency.json": {"systems": efficiency},
        "dataset_stats.json": {"test_per_seed": N_TEST_VALID + N_TEST_INVALID,
                               "dev_per_seed": N_DEV_VALID + N_DEV_INVALID,
                               "seeds": len(SEEDS), "counts": dict(dataset_counter)},
        "paired_bootstrap.json": {"metric": "valid_and_correct", "ours_vs": "B2 Keyword-BOW", **boot},
        "dev_rule_coverage.json": {"note": "dev split used only for rule-coverage sanity check, never for fitting",
                                   "per_seed": dev_coverage},
        "error_analysis.json": {
            "note": "Ours, pooled over 5 seeds x 800 test intents",
            "n_false_reject": err["n_false_reject"],
            "n_unsafe_accept": err["n_unsafe_accept"],
            "false_reject_by_noise": dict(err["false_reject_by_noise"]),
            "false_reject_by_reason": dict(err["false_reject_by_reason"]),
        },
    }
    for fn, data in payloads.items():
        with (RES / fn).open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    print("\n=== main results (mean over 5 seeds) ===")
    for name, m in main_res.items():
        print(f"{name:26s} slotF1={m['slot_f1']['mean']:.3f} exact={m['exact_match']['mean']:.3f} "
              f"verF1={m['verify_f1']['mean']:.3f} unsafe={m['unsafe_accept_rate']['mean']:.3f} "
              f"V&C={m['valid_and_correct']['mean']:.3f}")
    print("\n=== bootstrap (Ours - B2 Keyword-BOW), valid&correct ===")
    print(f"mean={boot['mean']:.4f}  95% CI [{boot['ci_low']:.4f}, {boot['ci_high']:.4f}]")
    print("\nWrote:", ", ".join(payloads.keys()))


if __name__ == "__main__":
    main()
