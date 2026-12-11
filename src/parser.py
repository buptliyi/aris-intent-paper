"""IMKB-guided intent parser.

The parser is deliberately training-free and deterministic: every decision is
grounded in the Intent Meta-Knowledge Base.  ``cfg`` exposes the switches used
in the ablation study (Sec. 5.4).
"""

from __future__ import annotations

import re
from typing import Any

from imkb import canonical_name, contains_phrase, normalize_text

CLAUSE_SPLIT = re.compile(r"\b(?:while|but|subject to|whereas|and keep)\b")

DEFAULT_CFG: dict[str, Any] = {
    "synonyms": True,
    "unit_norm": True,
    "fuzzy": True,
    "rules": {"V1": True, "V2": True, "V3": True, "V4": True, "V5": True, "V6": True},
}


def cfg_with(**kwargs) -> dict:
    c = {
        "synonyms": DEFAULT_CFG["synonyms"],
        "unit_norm": DEFAULT_CFG["unit_norm"],
        "fuzzy": DEFAULT_CFG["fuzzy"],
        "rules": dict(DEFAULT_CFG["rules"]),
    }
    for k, v in kwargs.items():
        if k == "rules":
            c["rules"] = dict(v)
        else:
            c[k] = v
    return c


def split_clauses(text: str) -> tuple[str, str]:
    """Separate the primary objective from any attached constraint clause."""
    norm = normalize_text(text)
    m = CLAUSE_SPLIT.search(norm)
    if not m:
        return norm, ""
    return norm[:m.start()].strip(), norm[m.end():].strip()


def levenshtein(a: str, b: str, max_dist: int = 1) -> int:
    if abs(len(a) - len(b)) > max_dist:
        return max_dist + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        row_min = cur[0]
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            if cur[j] < row_min:
                row_min = cur[j]
        if row_min > max_dist:
            return max_dist + 1
        prev = cur
    return prev[len(b)]


def fuzzy_metric(norm: str, alias_list: list[tuple[str, str]], max_dist: int = 1) -> str | None:
    """Recover a metric whose surface form carries a small typo."""
    tokens = norm.split()
    best, best_d = None, max_dist + 1
    for phrase, canon in alias_list:
        # Very short aliases (e.g. "tp", "hfr") collide with ordinary function
        # words ("to", "for") under edit distance 1 -> exclude them from fuzzy
        # grounding.  Exact matching still uses them.
        if len(phrase) < 4:
            continue
        k = len(phrase.split())
        if k > len(tokens):
            continue
        for i in range(len(tokens) - k + 1):
            cand = " ".join(tokens[i:i + k])
            if len(cand) < 3:
                continue
            d = levenshtein(phrase, cand, max_dist)
            if d < best_d:
                best_d, best = d, canon
                if d == 0:
                    return canon
    return best if best_d <= max_dist else None


def detect_metric(norm: str, idx: dict, cfg: dict) -> str | None:
    aliases = idx["metric_aliases"] if cfg["synonyms"] else idx["canonical_only"]
    for phrase, canon in aliases:
        if contains_phrase(norm, phrase):
            return canon
    if cfg["fuzzy"]:
        return fuzzy_metric(norm, aliases)
    return None


def detect_operator(norm: str, idx: dict) -> str | None:
    for phrase, op in idx["op_phrases"]:
        if contains_phrase(norm, phrase):
            return op
    return None


def detect_scope(norm: str, idx: dict) -> tuple[str | None, str | None, str]:
    phrases = sorted({p for p, _ in idx["scope_phrases"]}, key=lambda x: -len(x))
    pattern = r"(?<![a-z0-9])(?P<ph>" + "|".join(re.escape(p) for p in phrases) + r")\s+(?P<id>[a-z0-9]+)"
    m = re.search(pattern, norm)
    if not m:
        return None, None, norm
    canon = None
    for phrase, c in idx["scope_phrases"]:
        if m.group("ph") == phrase:
            canon = c
            break
    stripped = norm[:m.start()] + " " + norm[m.end():]
    return canon, m.group("id"), stripped


def canonicalize_unit(raw: str | None, idx: dict, enabled: bool) -> str | None:
    if raw is None:
        return None
    low = raw.strip().lower()
    for c in idx["canonical_units"]:
        if c.lower() == low:
            return c
    if enabled:
        return idx["unit_map"].get(low, raw)
    return raw


VALUE_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*([a-zA-Z%]+(?:/[a-zA-Z]+)?)?")


def detect_value(norm_wo_scope: str, idx: dict, cfg: dict) -> tuple[float | None, str | None]:
    # Multi-word unit aliases ("megabits per second", "per cent", "db mw")
    # cannot be captured by a single-token regex group; collapse them to their
    # canonical spelling before extracting numbers.
    s = norm_wo_scope
    for alias, canon in sorted(idx["unit_map"].items(), key=lambda kv: -len(kv[0])):
        if " " in alias:
            s = re.sub(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])",
                       canon.lower(), s)
    candidates: list[tuple[float, str | None, int]] = []
    for m in VALUE_RE.finditer(s):
        num = float(m.group(1))
        raw_unit = m.group(2)
        if raw_unit:
            low = raw_unit.lower()
            known = (low in idx["unit_map"]) or any(c.lower() == low for c in idx["canonical_units"])
            if not known:
                continue
            unit = canonicalize_unit(raw_unit, idx, cfg["unit_norm"])
            candidates.append((num, unit, 2))
        else:
            candidates.append((num, None, 0))
    if not candidates:
        return None, None
    candidates.sort(key=lambda x: -x[2])
    v, u, _ = candidates[0]
    return v, u


def detect_constraints(clause: str, idx: dict, cfg: dict) -> list[dict]:
    if not clause:
        return []
    metric = detect_metric(clause, idx, cfg)
    _, _, stripped = detect_scope(clause, idx)
    value, unit = detect_value(stripped, idx, cfg)
    op = detect_operator(clause, idx)
    if metric is None and value is None:
        return []
    return [{"metric": metric, "operator": op, "target_value": value, "unit": unit}]


def parse(text: str, kb: dict, idx: dict, cfg: dict | None = None) -> dict:
    cfg = cfg or DEFAULT_CFG
    main, clause = split_clauses(text)
    metric = detect_metric(main, idx, cfg)
    operator = detect_operator(main, idx)
    scope_type, scope_id, stripped = detect_scope(main, idx)
    value, unit = detect_value(stripped, idx, cfg)
    constraints = detect_constraints(clause, idx, cfg)
    return {
        "metric": metric,
        "operator": operator,
        "target_value": value,
        "unit": unit,
        "scope_type": scope_type,
        "scope_id": scope_id,
        "constraints": constraints,
    }
