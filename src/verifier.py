"""IMKB-grounded consistency verifier.

Six rule families project the SAME meta-knowledge base used by the parser onto
the accept/reject decision.  Each rule can be switched off independently for
the ablation study.  A rejected intent is returned with machine-readable
reason codes, which makes the decision auditable.
"""

from __future__ import annotations

from typing import Any

ALL_RULES = ["V1", "V2", "V3", "V4", "V5", "V6"]


def verify(parsed: dict, kb: dict, idx: dict, cfg: dict | None = None) -> dict:
    rules = (cfg or {}).get("rules")
    if rules is None:
        rules = {r: True for r in ALL_RULES}

    reasons: list[str] = []
    metric = parsed.get("metric")
    spec = kb["metrics"].get(metric) if metric else None

    # V6 - does the metric exist in the meta-knowledge base at all?
    if rules.get("V6") and spec is None:
        reasons.append("V6")

    # V1 - unit legality
    if rules.get("V1") and spec is not None:
        # a missing unit is already captured by V4 (slot completeness)
        if parsed.get("unit") is not None and parsed.get("unit") != spec["unit"]:
            reasons.append("V1")

    # V2 - physical feasibility of the numeric target
    if rules.get("V2") and spec is not None:
        v = parsed.get("target_value")
        if v is not None:
            lo, hi = spec["range"]
            if not (lo <= v <= hi):
                reasons.append("V2")

    # V3 - operator / metric polarity compatibility
    if rules.get("V3") and spec is not None:
        op = parsed.get("operator")
        if op not in spec["compatible_ops"]:
            reasons.append("V3")

    # V4 - required slots present
    if rules.get("V4"):
        for slot in idx["required_slots"]:
            if parsed.get(slot) in (None, ""):
                reasons.append("V4")
                break

    # V5 - primary objective vs. attached constraints
    if rules.get("V5"):
        for c in parsed.get("constraints", []):
            if c.get("metric") == metric and c.get("target_value") is not None:
                if c.get("target_value") != parsed.get("target_value"):
                    reasons.append("V5")
                    break

    reasons = sorted(set(reasons))
    return {"valid": len(reasons) == 0, "reasons": reasons}
