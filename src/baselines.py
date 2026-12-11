"""Training-free baselines with no meta-knowledge grounding.

Both baselines parse a fixed slot set and accept EVERY intent (no verifier),
which isolates the contribution of (i) IMKB grounding and (ii) verification.
"""

from __future__ import annotations

import re

from imkb import contains_phrase, normalize_text

VALUE_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*([a-zA-Z%]+(?:/[a-zA-Z]+)?)?")
BASIC_OPS = {
    "reduce": "minimize", "increase": "maximize",
    "below": "keep_below", "above": "keep_above",
}


def _strip_scope(norm: str, idx: dict) -> tuple[str | None, str | None, str]:
    phrases = sorted({p for p, _ in idx["scope_phrases"]}, key=lambda x: -len(x))
    pattern = r"(?<![a-z0-9])(?P<ph>" + "|".join(re.escape(p) for p in phrases) + r")\s+(?P<id>[a-z0-9]+)"
    m = re.search(pattern, norm)
    if not m:
        return None, None, norm
    canon = next((c for p, c in idx["scope_phrases"] if p == m.group("ph")), None)
    return canon, m.group("id"), norm[:m.start()] + " " + norm[m.end():]


def _first_value(norm: str, idx: dict) -> tuple[float | None, str | None]:
    for m in VALUE_RE.finditer(norm):
        raw = m.group(2)
        if raw and raw.lower() not in idx["unit_map"] and not any(
            c.lower() == raw.lower() for c in idx["canonical_units"]
        ):
            continue
        unit = raw
        if unit:
            unit = next((c for c in idx["canonical_units"] if c.lower() == unit.lower()), unit)
        return float(m.group(1)), unit
    return None, None


def _metric(norm: str, idx: dict, use_aliases: bool) -> str | None:
    table = idx["metric_aliases"] if use_aliases else idx["canonical_only"]
    for phrase, canon in table:
        if contains_phrase(norm, phrase):
            return canon
    return None


def _operator(norm: str, idx: dict, basic_only: bool) -> str | None:
    if basic_only:
        for word, op in BASIC_OPS.items():
            if contains_phrase(norm, word):
                return op
        return None
    for phrase, op in idx["op_phrases"]:
        if contains_phrase(norm, phrase):
            return op
    return None


def parse_baseline(text: str, kb: dict, idx: dict, kind: str) -> dict:
    """kind: 'regex' (B1) or 'keyword' (B2)."""
    norm = normalize_text(text)
    main = re.split(r"\b(?:while|but|subject to|whereas)\b", norm)[0].strip()
    use_aliases = kind == "keyword"
    metric = _metric(main, idx, use_aliases)
    operator = _operator(main, idx, basic_only=(kind == "regex"))
    scope_type, scope_id, stripped = _strip_scope(main, idx)
    value, unit = _first_value(stripped, idx)
    return {
        "metric": metric,
        "operator": operator,
        "target_value": value,
        "unit": unit,
        "scope_type": scope_type,
        "scope_id": scope_id,
        "constraints": [],
    }


ACCEPT_ALL = {"valid": True, "reasons": []}
