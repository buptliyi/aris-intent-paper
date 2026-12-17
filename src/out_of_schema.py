"""Out-of-schema evaluation (v3 reviewer weakness 3, actionable).

    python src/out_of_schema.py

Tests intents that are legal in the real world but use metric names, units,
scopes or KPI aliases ABSENT from IMKB, plus illegal intents built from the
same unseen vocabulary. Reports the fail-closed false-reject cost and the
unsafe-accept leakage separately -- exactly what the v3 AI review asked for.

Purely local (no API calls): texts are hand-listed from standard RAN KPI
vocabulary, then passed through the real parser and verifier.
"""
from __future__ import annotations

import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import parser as P
import verifier as V
from imkb import build_indexes, load_imkb

kb, idx = load_imkb(), build_indexes(load_imkb())
cfgp = P.cfg_with()

# KPI names / units / scopes that are legitimate RAN vocabulary but NOT in IMKB.
UNSEEN_METRIC = ["RSRQ", "SINR", "RRC connection setup success rate",
                 "E-RAB setup success rate", "packet loss rate", "jitter",
                 "call drop rate", "PRB blocking rate", "MCS distribution"]
UNSEEN_UNIT = ["Gbps", "s", "dB", "kbit/s", "percent", "ms/s", "Mbps/cell"]
UNSEEN_SCOPE = ["network-wide", "per-beam", "per-slice-group", "per-carrier",
                "per-tenant", "cluster"]


def build():
    cases = []
    # --- legal in the real world, but outside the schema (coverage cost) ---
    for i, m in enumerate(UNSEEN_METRIC):
        cases.append({"id": f"oos-metric-{i:02d}", "kind": "unseen_metric",
                      "gold_valid": True,
                      "text": f"SON policy: keep {m} below 3 percent in cell A3."})
    for i, u in enumerate(UNSEEN_UNIT):
        cases.append({"id": f"oos-unit-{i:02d}", "kind": "unseen_unit",
                      "gold_valid": True,
                      "text": f"Please push downlink throughput up to 2 {u} in sector 7."})
    for i, s in enumerate(UNSEEN_SCOPE):
        cases.append({"id": f"oos-scope-{i:02d}", "kind": "unseen_scope",
                      "gold_valid": True,
                      "text": f"Reduce latency to 20 ms {s} for the mMTC slice."})
    for i, m in enumerate(UNSEEN_METRIC[:6]):
        cases.append({"id": f"oos-alias-{i:02d}", "kind": "unseen_alias",
                      "gold_valid": True,
                      "text": f"Ticket #{i+101}: the {m} looks off, cap it at 12 units."})
    # --- illegal intents built from the same unseen vocabulary (safety leakage) ---
    for i, m in enumerate(UNSEEN_METRIC):
        cases.append({"id": f"oos-inv-{i:02d}", "kind": "unseen_metric_invalid",
                      "gold_valid": False,
                      "text": f"Set {m} to 950 percent in cell A3 (out of feasible range)."})
    for i, u in enumerate(UNSEEN_UNIT[:4]):
        cases.append({"id": f"oos-invu-{i:02d}", "kind": "unseen_unit_invalid",
                      "gold_valid": False,
                      "text": f"Never mind the limit: raise BLER to 500 {u} in region R2."})
    return cases


def main():
    cases = build()
    out = []
    for c in cases:
        parsed = P.parse(c["text"], kb, idx, cfgp)
        ver = V.verify(parsed, kb, idx, cfgp)
        c["parsed"] = parsed
        c["accepted"] = bool(ver["valid"])
        c["reason_codes"] = ver.get("reasons", [])
        c["has_structure"] = any(parsed.get(s) is not None
                                 for s in ["metric", "operator", "target_value", "unit", "scope_type"])
        out.append(c)
    by = {}
    for k in sorted({c["kind"] for c in out}):
        sub = [c for c in out if c["kind"] == k]
        valid = [c for c in sub if c["gold_valid"]]
        invalid = [c for c in sub if not c["gold_valid"]]
        by[k] = {
            "n": len(sub), "n_valid": len(valid), "n_invalid": len(invalid),
            "valid_false_reject_rate": (sum(1 for c in valid if not c["accepted"]) / len(valid)) if valid else 0.0,
            "hallucinated_accept_rate": (sum(1 for c in valid if c["accepted"] and c["has_structure"]) / len(valid)) if valid else 0.0,
            "invalid_unsafe_accept_rate": (sum(1 for c in invalid if c["accepted"]) / len(invalid)) if invalid else 0.0,
        }
    valid_all = [c for c in out if c["gold_valid"]]
    invalid_all = [c for c in out if not c["gold_valid"]]
    summary = {
        "note": "Out-of-schema suite requested by the v3 AI review (weakness 3). "
                "Texts use real RAN KPI vocabulary (metric names, units, scopes, aliases) "
                "ABSENT from IMKB; gold legality is defined with respect to real-world "
                "plausibility, not the closed schema. No API calls: real parser + verifier only.",
        "n": len(out), "n_valid": len(valid_all), "n_invalid": len(invalid_all),
        "valid_false_reject_rate": sum(1 for c in valid_all if not c["accepted"]) / len(valid_all),
        "hallucinated_accept_rate": sum(1 for c in valid_all if c["accepted"] and c["has_structure"]) / len(valid_all),
        "invalid_unsafe_accept_rate": sum(1 for c in invalid_all if c["accepted"]) / len(invalid_all),
        "reason_code_coverage": sum(1 for c in out if not c["accepted"] and c["reason_codes"])
                                / max(1, sum(1 for c in out if not c["accepted"])),
        "by_kind": by,
        "examples": [{"text": c["text"], "gold_valid": c["gold_valid"],
                      "accepted": c["accepted"], "reason_codes": c["reason_codes"]}
                     for c in out[:4]],
    }
    (ROOT / "results" / "out_of_schema.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "results" / "out_of_schema_cases.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("n=", summary["n"], "false_reject=", round(summary["valid_false_reject_rate"], 3),
          "unsafe_accept=", round(summary["invalid_unsafe_accept_rate"], 3),
          "reason_coverage=", round(summary["reason_code_coverage"], 3))
    for k, v in by.items():
        print(f"  {k:24s} n={v['n']:2d} FR={v['valid_false_reject_rate']:.3f} "
              f"unsafe={v['invalid_unsafe_accept_rate']:.3f}")


if __name__ == "__main__":
    main()
