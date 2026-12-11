"""Intent Meta-Knowledge Base (IMKB): loading, indexing and normalization.

The IMKB is a single machine-readable schema (``data/imkb.json``) that is used
by BOTH the parser and the verifier.  This shared schema is the central idea of
the paper: parsing and verification are not two independent modules, they are
two projections of the same meta-knowledge.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_IMKB = ROOT / "data" / "imkb.json"


def load_imkb(path: str | Path | None = None) -> dict:
    p = Path(path) if path else DEFAULT_IMKB
    with p.open("r", encoding="utf-8") as f:
        kb = json.load(f)
    return kb


def normalize_text(text: str) -> str:
    """Lowercase and keep only characters that matter for matching.

    We deliberately keep ``/`` (unit ``Mbit/s``), ``-`` (negative values and
    hyphenated metric names) and ``%``.
    """
    t = text.lower()
    t = re.sub(r"[^a-z0-9%/\.\+\- ]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _phrase_key(phrase: str) -> str:
    return normalize_text(phrase)


def build_indexes(kb: dict) -> dict:
    """Pre-compute sorted lookup tables used by the parser."""
    metric_aliases: list[tuple[str, str]] = []
    canonical_only: list[tuple[str, str]] = []
    for canon, spec in kb["metrics"].items():
        canonical_phrase = canon.replace("_", " ")
        canonical_only.append((canonical_phrase, canon))
        for alias in spec["aliases"]:
            metric_aliases.append((_phrase_key(alias), canon))
    # longest phrase first -> "cell-edge throughput" wins over "throughput"
    metric_aliases.sort(key=lambda x: -len(x[0]))
    canonical_only.sort(key=lambda x: -len(x[0]))

    priority = {op: i for i, op in enumerate(kb["operator_priority"])}
    op_phrases: list[tuple[str, str]] = []
    for op, phrases in kb["operators"].items():
        for ph in phrases:
            op_phrases.append((_phrase_key(ph), op))
    # specific comparison operators win over generic direction operators;
    # within a tier, longer phrases win
    op_phrases.sort(key=lambda x: (priority[x[1]], -len(x[0])))

    unit_map: dict[str, str] = {}
    for canon, aliases in kb["unit_normalization"].items():
        for alias in aliases:
            unit_map[_phrase_key(alias)] = canon
    # exact canonical spellings (case-sensitive canonical string) also map
    for canon in kb["unit_normalization"]:
        unit_map[canon.lower()] = canon

    scope_phrases: list[tuple[str, str]] = []
    for canon, aliases in kb["scopes"].items():
        for alias in aliases:
            scope_phrases.append((_phrase_key(alias), canon))
    scope_phrases.sort(key=lambda x: -len(x[0]))

    return {
        "metric_aliases": metric_aliases,
        "canonical_only": canonical_only,
        "op_phrases": op_phrases,
        "unit_map": unit_map,
        "scope_phrases": scope_phrases,
        "canonical_units": list(kb["unit_normalization"].keys()),
        "metric_specs": kb["metrics"],
        "required_slots": kb["required_slots"],
        "operator_priority": kb["operator_priority"],
    }


def canonical_name(metric: str) -> str:
    return metric.replace("_", " ")


def unit_of(kb: dict, metric: str) -> str | None:
    spec = kb["metrics"].get(metric)
    return spec["unit"] if spec else None


def contains_phrase(text_norm: str, phrase: str) -> bool:
    """Whole-token substring match on already normalized text."""
    pattern = r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])"
    return re.search(pattern, text_norm) is not None
