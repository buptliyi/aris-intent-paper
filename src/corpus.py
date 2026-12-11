"""Deterministic synthetic benchmark generator for RAN optimization intents.

Every sample carries a machine-generated gold annotation, so the benchmark is
fully reproducible from ``(seed, split)`` alone.  No external corpus, no GPU,
no paid API is required.  Construction is described in Sec. 5.1 of the paper.
"""

from __future__ import annotations

import random
from typing import Any

from imkb import build_indexes, load_imkb

NOISE_TYPES = [
    "clean", "synonym", "unit_variant", "colloquial",
    "typo", "reorder", "numeric_format",
]
VIOLATIONS = ["V1", "V2", "V3", "V4", "V5", "V6"]

UNKNOWN_METRICS = [
    "jitter", "packet loss variance", "queue backlog",
    "buffer occupancy", "handover count",
]

OP_SURFACE = {
    "minimize": ["Reduce {m} to {v}", "Lower {m} to {v}", "Minimize {m} to {v}"],
    "maximize": ["Increase {m} to {v}", "Boost {m} to {v}", "Maximize {m} to {v}"],
    "keep_below": ["Keep {m} below {v}", "Keep {m} under {v}", "Keep {m} at most {v}"],
    "keep_above": ["Keep {m} above {v}", "Keep {m} at least {v}", "Keep {m} over {v}"],
}

SCOPE_PREP = {
    "sector": "in sector {i}",
    "cell": "in cell {i}",
    "slice": "on slice {i}",
    "region": "in region {i}",
    "ue_group": "for ue group {i}",
}

CONSTRAINT_OP_WORD = {
    "minimize": "below", "keep_below": "below",
    "maximize": "above", "keep_above": "above",
}

COLLOQUIAL_PREFIX = ["Could you please ", "Hey, can you ", "Please ", "I need you to "]
COLLOQUIAL_SUFFIX = [" please", " thanks", " asap", " for me"]


def fmt_value(v: float) -> str:
    return f"{v:.2f}"


def _pick_compatible_op(rng: random.Random, spec: dict) -> str:
    return rng.choice(spec["compatible_ops"])


def _pick_value(rng: random.Random, spec: dict) -> float:
    lo, hi = spec["typical_target"]
    return round(rng.uniform(lo, hi), 2)


def _typo(phrase: str, rng: random.Random) -> str:
    """One character-level perturbation; Levenshtein distance exactly 1."""
    if len(phrase) < 4:
        return phrase
    i = rng.randrange(1, len(phrase) - 1)
    while phrase[i] == " " and i < len(phrase) - 2:
        i += 1
    if phrase[i] == " ":
        return phrase
    if rng.random() < 0.5:
        return phrase[:i] + phrase[i + 1:]
    repl = "a" if phrase[i] != "a" else "b"
    return phrase[:i] + repl + phrase[i + 1:]


def _value_surface(v: float | None, unit_surface: str, noise: str) -> str:
    if v is None:
        return ""
    s = fmt_value(v)
    if unit_surface == "%":
        return f"{s}%"
    if noise == "numeric_format":
        return f"{s} {unit_surface}"
    return f"{s} {unit_surface}"


def _render(gold: dict, state: dict, noise: str) -> str:
    rng = state["rng"]
    m = state["metric_surface"]
    v = _value_surface(gold["target_value"], state["unit_surface"], noise)
    core = state["op_template"].format(m=m, v=v)

    scope_part = ""
    if gold["scope_type"] is not None:
        scope_part = SCOPE_PREP[gold["scope_type"]].format(i=gold["scope_id"])

    con_part = ""
    if state["constraints_surface"]:
        c = state["constraints_surface"][0]
        cval = fmt_value(c["target_value"])
        cunit = c["unit_surface"]
        cval_expr = f"{cval}%" if cunit == "%" else f"{cval} {cunit}"
        con_part = ", " + f"while keeping {c['metric_surface']} {CONSTRAINT_OP_WORD[c['operator']]} {cval_expr}"

    parts = [core]
    if scope_part and noise != "reorder":
        parts.append(scope_part)
    if con_part:
        parts.append(con_part)
    text = " ".join(parts).replace(" ,", ",")

    if noise == "reorder" and scope_part:
        text = scope_part[0].upper() + scope_part[1:] + ", " + text
    if noise == "colloquial":
        text = rng.choice(COLLOQUIAL_PREFIX) + text[0].lower() + text[1:] + rng.choice(COLLOQUIAL_SUFFIX)
    return text


def make_sample(rng: random.Random, kb: dict, idx: dict, *, seed: int, split: str,
                index: int, valid: bool, violation: str | None,
                force_noise: str | None = None) -> dict:
    metric_names = list(kb["metrics"].keys())
    canonical_units = idx["canonical_units"]

    metric = None          # None = "outside the meta-knowledge base"
    spec = None
    if valid or violation != "V6":
        metric = rng.choice(metric_names)
        if violation == "V3":
            while metric == "prb_utilization":
                metric = rng.choice(metric_names)
        spec = kb["metrics"][metric]

    op = _pick_compatible_op(rng, spec) if spec else rng.choice(kb["operator_priority"])
    value = _pick_value(rng, spec) if spec else round(rng.uniform(1.0, 50.0), 2)
    unit = spec["unit"] if spec else "ms"
    scope_type = rng.choice(list(kb["scopes"].keys()))
    scope_id = rng.choice(kb["scope_ids"])
    constraints: list[dict] = []
    missing = None

    if not valid:
        if violation == "V1":
            unit = rng.choice([u for u in canonical_units if u != unit])
        elif violation == "V2":
            lo, hi = spec["range"]
            value = (round(hi + (hi - lo) * 0.2 + 1, 2) if rng.random() < 0.5
                     else round(lo - (hi - lo) * 0.2 - 1, 2))
        elif violation == "V3":
            op = rng.choice([o for o in kb["operator_priority"] if o not in spec["compatible_ops"]])
        elif violation == "V4":
            missing = rng.choice(["scope", "value"])
            if missing == "scope":
                scope_type, scope_id = None, None
            else:
                value = None
                unit = None
        elif violation == "V5":
            opposite = {
                "minimize": "keep_above", "keep_below": "keep_above",
                "maximize": "keep_below", "keep_above": "keep_below",
            }[op]
            cval = round((value or 5.0) * 0.2 + 1, 2)
            constraints.append({
                "metric": metric, "operator": opposite,
                "target_value": cval, "unit": unit,
            })
        elif violation == "V6":
            value = round(rng.uniform(1.0, 50.0), 2)
    elif rng.random() < 0.35:
        other = rng.choice([m for m in metric_names if m != metric])
        ospec = kb["metrics"][other]
        constraints.append({
            "metric": other, "operator": _pick_compatible_op(rng, ospec),
            "target_value": _pick_value(rng, ospec), "unit": ospec["unit"],
        })

    allowed_noise = list(NOISE_TYPES)
    if violation == "V1" and "unit_variant" in allowed_noise:
        allowed_noise.remove("unit_variant")
    if violation == "V4" and missing == "value":
        allowed_noise = [n for n in allowed_noise if n != "numeric_format"]
    if violation == "V4" and missing == "scope" and "reorder" in allowed_noise:
        allowed_noise.remove("reorder")
    if violation == "V6":
        allowed_noise = [n for n in allowed_noise if n not in ("synonym", "typo")]
    noise = force_noise or allowed_noise[index % len(allowed_noise)]

    # ---- surface forms ----
    if metric is None:
        metric_surface = rng.choice(UNKNOWN_METRICS)
    else:
        canonical_surface = metric.replace("_", " ")
        if noise == "synonym":
            aliases = [a for a in spec["aliases"] if a != canonical_surface]
            metric_surface = rng.choice(aliases) if aliases else canonical_surface
        else:
            metric_surface = canonical_surface
        if noise == "typo":
            metric_surface = _typo(metric_surface, rng)

    unit_surface = unit
    if violation != "V1" and unit in kb["unit_normalization"] and noise == "unit_variant":
        aliases = [a for a in kb["unit_normalization"][unit] if a != unit]
        unit_surface = rng.choice(aliases) if aliases else unit

    op_template = rng.choice(OP_SURFACE[op]) if op in OP_SURFACE else OP_SURFACE["keep_above"][0]
    if noise == "synonym" and op in OP_SURFACE:
        others = [t for t in OP_SURFACE[op] if t != op_template]
        if others:
            op_template = rng.choice(others)
    if violation == "V4" and missing == "value":
        # a target-less intent is still fluent, e.g. "Reduce handover failure rate"
        op_template = op_template.split(" {v}")[0].replace(" to", "")

    constraints_surface = [
        {"metric_surface": c["metric"].replace("_", " "),
         "unit_surface": c["unit"], "operator": c["operator"],
         "target_value": c["target_value"]}
        for c in constraints
    ]

    gold: dict[str, Any] = {
        "metric": metric,
        "operator": op,
        "target_value": value,
        "unit": unit,
        "scope_type": scope_type,
        "scope_id": scope_id,
        "constraints": constraints,
        "valid": bool(valid),
        "violation": violation,
    }
    state = {
        "rng": rng,
        "metric_surface": metric_surface,
        "unit_surface": unit_surface,
        "op_template": op_template,
        "constraints_surface": constraints_surface,
    }
    return {
        "id": f"{split}-s{seed}-{index:04d}",
        "split": split,
        "seed": seed,
        "noise_type": noise,
        "text": _render(gold, state, noise),
        "gold": gold,
        "surface": {"metric": metric_surface, "unit": unit_surface,
                    "op_template": op_template},
    }


STRESS_UNSEEN_UNITS = {
    "%": "pcts", "Mbps": "Mbitsps", "ms": "millis",
    "dBm": "dbmilliwatt", "W": "watthour", "MHz": "megacycles",
}


def generate_stress(seed: int, n: int = 200,
                    kb: dict | None = None, idx: dict | None = None) -> list[dict]:
    """Out-of-distribution stress set: expressions NOT covered by the IMKB.

    Half of the samples carry a two-character perturbation of the metric
    phrase (edit distance 2, beyond the fuzzy-grounding radius); the other
    half use a unit alias absent from the meta-knowledge base.  Gold labels
    are unchanged, so any degradation is attributable to KB coverage.
    """
    kb = kb or load_imkb()
    idx = idx or build_indexes(kb)
    rng = random.Random(seed * 1000 + 991)
    out: list[dict] = []
    for i in range(n):
        x = make_sample(rng, kb, idx, seed=seed, split="stress", index=i,
                        valid=True, violation=None, force_noise="clean")
        g, surf, text = x["gold"], x["surface"], x["text"]
        if i % 2 == 0:
            old = surf["metric"]
            new = _typo(_typo(old, rng), rng)
            text = text.replace(old, new, 1)
            kind = "double_typo"
        else:
            old = surf["unit"]
            new = STRESS_UNSEEN_UNITS.get(old, old + "x")
            text = text.replace(old, new, 1) if old else text
            kind = "unseen_unit"
        out.append({
            "id": f"stress-s{seed}-{i:04d}", "split": "stress", "seed": seed,
            "noise_type": kind, "text": text, "gold": g, "surface": surf,
        })
    return out


def generate_split(seed: int, split: str, n_valid: int, n_invalid: int,
                   kb: dict | None = None, idx: dict | None = None) -> list[dict]:
    kb = kb or load_imkb()
    idx = idx or build_indexes(kb)
    rng = random.Random(seed * 1000 + (7 if split == "dev" else 13))
    out: list[dict] = []
    for i in range(n_valid):
        out.append(make_sample(rng, kb, idx, seed=seed, split=split, index=i,
                               valid=True, violation=None))
    for j in range(n_invalid):
        out.append(make_sample(rng, kb, idx, seed=seed, split=split,
                               index=n_valid + j, valid=False,
                               violation=VIOLATIONS[j % len(VIOLATIONS)]))
    rng.shuffle(out)
    return out


if __name__ == "__main__":
    kb, idx = load_imkb(), build_indexes(load_imkb())
    s = generate_split(0, "test", 400, 400, kb, idx)
    for x in s[:10]:
        g = x["gold"]
        print(f"[{x['noise_type']:>14}] valid={g['valid']!s:>5} vio={str(g['violation']):>4} | {x['text']}")
