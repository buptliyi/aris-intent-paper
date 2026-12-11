"""Evaluation metrics for joint intent parsing and verification."""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any

SLOTS = ["metric", "operator", "target_value", "unit", "scope_type"]


def slot_equal(g: Any, p: Any, slot: str) -> bool:
    if slot == "target_value":
        if g is None or p is None:
            return g is None and p is None
        return abs(float(g) - float(p)) < 1e-6
    return g == p


def exact_match(gold: dict, parsed: dict) -> bool:
    return all(slot_equal(gold.get(s), parsed.get(s), s) for s in SLOTS)


def _f1(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def evaluate(samples: list[dict], records: list[dict]) -> dict:
    """``records[i]`` = {"parsed": ..., "verification": {"valid", "reasons"}}"""
    slot_tp = slot_fp = slot_fn = 0
    n_exact = 0
    vtp = vfp = vfn = vtn = 0
    reason_hit = 0
    n_valid = n_invalid = 0
    n_valid_accept_exact = 0
    by_noise: dict[str, dict] = defaultdict(lambda: {"exact": 0, "n": 0, "vtp": 0, "vfn": 0})
    by_violation: dict[str, dict] = defaultdict(lambda: {"hit": 0, "n": 0})

    for s, rec in zip(samples, records):
        gold = s["gold"]
        parsed = rec["parsed"]
        ver = rec["verification"]
        g_valid = bool(gold["valid"])
        p_accept = bool(ver["valid"])

        for slot in SLOTS:
            gv, pv = gold.get(slot), parsed.get(slot)
            expected = gv is not None
            predicted = pv is not None
            ok = slot_equal(gv, pv, slot)
            if expected and predicted and ok:
                slot_tp += 1
            if expected and (not predicted or not ok):
                slot_fn += 1
                if predicted:
                    slot_fp += 1
            if (not expected) and predicted:
                slot_fp += 1

        em = exact_match(gold, parsed)
        n_exact += int(em)

        if g_valid:
            n_valid += 1
            n_valid_accept_exact += int(p_accept and em)
            vtn += int(p_accept)
            vfp += int(not p_accept)
        else:
            n_invalid += 1
            vtp += int(not p_accept)
            vfn += int(p_accept)
            if not p_accept and gold["violation"] in ver.get("reasons", []):
                reason_hit += 1

        nt = s["noise_type"]
        by_noise[nt]["n"] += 1
        by_noise[nt]["exact"] += int(em)
        if not g_valid:
            by_noise[nt]["vtp"] += int(not p_accept)
            by_noise[nt]["vfn"] += int(p_accept)
        if not g_valid:
            v = gold["violation"]
            by_violation[v]["n"] += 1
            by_violation[v]["hit"] += int((not p_accept) and v in ver.get("reasons", []))

    sp, sr, sf = _f1(slot_tp, slot_fp, slot_fn)
    vp, vr, vf = _f1(vtp, vfp, vfn)
    return {
        "n": len(samples),
        "n_valid": n_valid,
        "n_invalid": n_invalid,
        "slot_precision": sp, "slot_recall": sr, "slot_f1": sf,
        "exact_match": n_exact / len(samples) if samples else 0.0,
        "verify_precision": vp, "verify_recall": vr, "verify_f1": vf,
        "unsafe_accept_rate": vfn / n_invalid if n_invalid else 0.0,
        "valid_and_correct": n_valid_accept_exact / n_valid if n_valid else 0.0,
        "reason_accuracy": reason_hit / vtp if vtp else 0.0,
        "by_noise": {
            k: {
                "n": v["n"],
                "exact_match": v["exact"] / v["n"] if v["n"] else 0.0,
                "reject_recall": v["vtp"] / (v["vtp"] + v["vfn"]) if (v["vtp"] + v["vfn"]) else 0.0,
            }
            for k, v in by_noise.items()
        },
        "by_violation": {
            k: {"n": v["n"], "recall": v["hit"] / v["n"] if v["n"] else 0.0}
            for k, v in by_violation.items()
        },
    }


def valid_correct_flags(samples: list[dict], records: list[dict]) -> list[int]:
    """Per-sample 0/1 outcome on the gold-valid subset, for paired bootstrap."""
    out = []
    for s, rec in zip(samples, records):
        if not s["gold"]["valid"]:
            continue
        out.append(int(rec["verification"]["valid"] and exact_match(s["gold"], rec["parsed"])))
    return out


def paired_bootstrap(a: list[int], b: list[int], n: int = 2000, seed: int = 0) -> dict:
    """95% CI of mean(a) - mean(b) by paired resampling."""
    rng = random.Random(seed)
    m = len(a)
    diffs = []
    for _ in range(n):
        idx = [rng.randrange(m) for _ in range(m)]
        sa = sum(a[i] for i in idx) / m
        sb = sum(b[i] for i in idx) / m
        diffs.append(sa - sb)
    diffs.sort()
    return {
        "mean": sum(diffs) / n,
        "ci_low": diffs[int(0.025 * n)],
        "ci_high": diffs[int(0.975 * n)],
        "n_bootstrap": n,
    }
