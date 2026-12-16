"""Reviewer-driven improvements (AI review Action items 1, 2, 3, 4).

Run with:  python src/improve_experiments.py

Produces:
  data/heldout_intents.json     LLM-authored held-out intents + independent gold
                                annotation + LLM zero-shot baseline + agreement
  results/heldout.json          evaluation of Ours vs LLM baseline on held-out set
  results/ood_expanded.json     expanded OOD: paraphrase / negation / multi_intent
                                with valid false-reject and invalid unsafe-accept splits

The held-out texts are authored by the ARIS Executor model (ModelScope free
Qwen), NOT by the template renderer in corpus.py. Gold labels are written by the
model against the public IMKB schema and then checked by an independent
rule-based consistency check; the model never sees parser.py or corpus.py.
"""
from __future__ import annotations

import json, os, random, re, sys, time, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import corpus
import metrics
import parser as P
import verifier as V
from imkb import build_indexes, load_imkb

CFG = Path(r"C:\Users\86186\.config\aris\config.json")
cfg = json.loads(CFG.read_text(encoding="utf-8"))
KEY = cfg["executor_api_key"]
MODEL = cfg["executor_model"]          # Qwen/Qwen3.8-27B (ARIS Executor, domestic free)
URL = cfg["executor_base_url"].rstrip("/") + "/chat/completions"

kb, idx = load_imkb(), build_indexes(load_imkb())
SLOTS = metrics.SLOTS
METRIC_NAMES = list(kb["metrics"].keys())
UNIT_OF = {m: s["unit"] for m, s in kb["metrics"].items()}
RANGE_OF = {m: s["range"] for m, s in kb["metrics"].items()}
OPS_OF = {m: s["compatible_ops"] for m, s in kb["metrics"].items()}
SCOPES = list(kb["scopes"].keys())


def llm(system: str, user: str, max_tokens: int = 8000, timeout: int = 300) -> str:
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "max_tokens": max_tokens, "temperature": 0.7,
    }).encode("utf-8")
    req = urllib.request.Request(URL, data=body, headers={
        "Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    msg = d["choices"][0]["message"]
    content = msg.get("content") or msg.get("reasoning_content") or ""
    print(f"  [LLM {MODEL}] {time.time()-t0:.1f}s, {d.get('usage',{}).get('completion_tokens')} out tokens", flush=True)
    return content


def extract_json(text: str):
    """Tolerant JSON extraction from an LLM response."""
    t = text.strip()
    if "```" in t:
        for block in re.findall(r"```(?:json)?\s*(.*?)```", t, re.S):
            try:
                return json.loads(block.strip())
            except Exception:
                pass
    for a, b in [("[", "]"), ("{", "}")]:
        i, j = t.find(a), t.rfind(b)
        if i >= 0 and j > i:
            try:
                return json.loads(t[i:j+1])
            except Exception:
                pass
    raise ValueError("no JSON array/object found in LLM response")


SCHEMA = ("Each item is a JSON object with fields: "
          "\"text\" (natural-language operator intent), "
          "\"gold\": {metric, operator, target_value, unit, scope_type, valid, violation}, "
          "and \"note\" (one-line description). "
          "metric must be one of " + ", ".join(METRIC_NAMES) + " or null; "
          "operator one of minimize/maximize/keep_below/keep_above; "
          "unit one of " + ", ".join(sorted(set(UNIT_OF.values()))) + " or null; "
          "scope_type one of " + ", ".join(SCOPES) + " or null; "
          "valid is boolean; violation is one of V1..V6 or null.")

GEN_SYS = ("You are a RAN optimization engineer writing realistic operator intents. "
           "Write natural, varied, human-authored-looking requests. Do NOT use a "
           "fixed template; vary word order, politeness, abbreviations and phrasing. "
           "You are given a public intent meta-knowledge base schema and must label "
           "each intent yourself according to that schema. Output strict JSON only.")


def generate_heldout(n_per_batch: int = 20, batches: int = 2) -> list[dict]:
    """Two generation calls, each producing a balanced valid/invalid batch."""
    out = []
    for b in range(batches):
        prompt = (f"Write {n_per_batch} distinct operator intents about radio access "
                  f"network optimization (batch {b+1}/{batches}). Exactly half must be "
                  "VALID (physically feasible, all slots present, correct unit for the "
                  "metric, compatible operator, target inside the metric's range) and "
                  "half INVALID, covering different violation types: V1 wrong unit, "
                  "V2 out-of-range target, V3 incompatible operator, V4 missing required "
                  "slot, V5 conflicting constraint, V6 unknown metric.\n\n"
                  "Allowed metric units/ranges/compatible operators:\n"
                  + json.dumps({m: {"unit": UNIT_OF[m], "range": RANGE_OF[m],
                                    "ops": OPS_OF[m]} for m in METRIC_NAMES}, indent=1)
                  + "\n\n" + SCHEMA + "\n\nReturn a single JSON array of "
                  + str(n_per_batch) + " objects, no markdown, no prose.")
        data = extract_json(llm(GEN_SYS, prompt))
        assert isinstance(data, list), "generation must return a list"
        for i, x in enumerate(data):
            x["id"] = f"heldout-{b:02d}-{i:03d}"
            x["noise_type"] = "heldout"
        out.extend(data[:n_per_batch])
        print(f"  batch {b+1}: got {len(data)} intents", flush=True)
    return out


def gold_consistency(g: dict) -> tuple[bool, str]:
    """Independent rule check of the model's gold annotation (no parser.py involved)."""
    m = g.get("metric")
    if m is not None and m not in METRIC_NAMES:
        return False, "unknown metric name"
    spec = kb["metrics"].get(m) if m else None
    u = g.get("unit")
    v = g.get("target_value")
    op = g.get("operator")
    if spec:
        if u is not None and u != spec["unit"]:
            return False, "unit mismatch"
        if v is not None:
            lo, hi = spec["range"]
            if not (lo <= float(v) <= hi):
                return False, "value out of range"
        if op is not None and op not in spec["compatible_ops"]:
            return False, "operator incompatible"
        # A gold-valid intent must have all required slots
        if g.get("valid"):
            for s in idx["required_slots"]:
                if g.get(s) in (None, ""):
                    return False, "valid gold missing required slot"
    return True, ""


def add_baseline(items: list[dict]):
    """LLM zero-shot parsing baseline: same texts, no access to our parser/verifier."""
    texts = [x["text"] for x in items]
    sys_p = ("You are a zero-shot intent parser. Parse each natural-language RAN "
             "optimization intent into a structured tuple using ONLY your language "
             "understanding (no external knowledge base, no rules, no other tools). "
             "Also state whether the intent looks valid. Output strict JSON only.")
    usr = ("Return a JSON array with one object per input line, in the same order, "
           "fields: \"parse\": {metric, operator, target_value, unit, scope_type}, "
           "\"valid\": boolean. Use canonical metric names "
           + ", ".join(METRIC_NAMES) + " (or null), canonical units "
           + ", ".join(sorted(set(UNIT_OF.values()))) + ", and scope_type one of "
           + ", ".join(SCOPES) + " or null.\n\nInput intents:\n"
           + "\n".join(f"{i+1}. {t}" for i, t in enumerate(texts)))
    data = extract_json(llm(sys_p, usr))
    assert isinstance(data, list)
    for x, d in zip(items, data):
        x["llm_baseline"] = {"parsed": d.get("parse", {}), "valid": bool(d.get("valid", False))}
    return data


def add_agreement(items: list[dict]):
    """Second independent annotator verifies the gold labels (inter-annotator agreement)."""
    sys_p = ("You are an independent annotation auditor. Given an operator intent and "
             "a proposed gold label, decide whether the label is correct with respect "
             "to the given schema. Output strict JSON only.")
    schema = json.dumps({m: {"unit": UNIT_OF[m], "range": RANGE_OF[m],
                             "ops": OPS_OF[m]} for m in METRIC_NAMES})
    lines = []
    for i, x in enumerate(items):
        lines.append(f"{i+1}. intent: {x['text']}\n   gold: {json.dumps(x['gold'])}")
    usr = ("Schema (units/ranges/compatible operators): " + schema + "\n\n"
           "For each item return {\"ok\": true/false, \"why\": \"short\"} in a JSON array "
           "in the same order. ok=true means the gold label is consistent with the "
           "intent text and the schema.\n\n" + "\n".join(lines))
    data = extract_json(llm(sys_p, usr))
    assert isinstance(data, list)
    for x, d in zip(items, data):
        x["gold_audit"] = {"ok": bool(d.get("ok", False)), "why": str(d.get("why", ""))[:120]}
    return data


def to_samples(items: list[dict]) -> list[dict]:
    out = []
    for x in items:
        g = dict(x["gold"])
        g.setdefault("violation", None)
        out.append({"id": x["id"], "split": "heldout", "seed": -1,
                    "noise_type": "heldout", "text": x["text"], "gold": g})
    return out


def eval_system(samples: list[dict], records: list[dict]) -> dict:
    return metrics.evaluate(samples, records)


def ours_records(samples: list[dict]) -> list[dict]:
    cfgp = P.cfg_with()
    return [{"parsed": P.parse(s["text"], kb, idx, cfgp),
             "verification": V.verify(P.parse(s["text"], kb, idx, cfgp), kb, idx, cfgp)}
            for s in samples]


def llm_records(samples: list[dict], items: list[dict]) -> list[dict]:
    out = []
    for x in items:
        parsed = dict(x["llm_baseline"]["parsed"])
        out.append({"parsed": parsed,
                    "verification": {"valid": x["llm_baseline"]["valid"], "reasons": []}})
    return out


# ---------------------------------------------------------------- OOD expansion
PARAPHRASE = [
    ("Reduce {m} to {v}", "I would like {m} brought down to {v}"),
    ("Increase {m} to {v}", "Could we push {m} up to {v}"),
    ("Keep {m} below {v}", "Make sure {m} stays under {v}"),
    ("Keep {m} above {v}", "Please ensure {m} does not fall below {v}"),
]
NEGATION = ["Do not ignore this: ", "Instead of the usual target, ", "Never mind the default; "]


def expanded_ood(seed: int = 0, n_per_type: int = 60) -> dict:
    """Three new OOD phenomena, with explicit valid/invalid composition."""
    rng = random.Random(seed * 7919 + 31)
    items = []
    # valid base samples, then perturb surface only (gold unchanged)
    for i in range(n_per_type):
        x = corpus.make_sample(rng, kb, idx, seed=seed, split="oodx", index=i,
                               valid=True, violation=None, force_noise="clean")
        g, surf, text = x["gold"], x["surface"], x["text"]
        kind = ["paraphrase", "negation", "multi_intent"][i % 3]
        if kind == "paraphrase":
            tmpl = surf["op_template"]
            new = dict(PARAPHRASE).get(tmpl)
            if new:
                text = text.replace(tmpl.format(m=surf["metric"],
                                                v=corpus.fmt_value(g["target_value"]) + " "
                                                + ("" if surf["unit"] == "%" else surf["unit"])
                                                if surf["unit"] != "%"
                                                else corpus.fmt_value(g["target_value"]) + "%"),
                                    new.format(m=surf["metric"],
                                               v=corpus.fmt_value(g["target_value"]) + " "
                                               + ("" if surf["unit"] == "%" else surf["unit"])
                                               if surf["unit"] != "%"
                                               else corpus.fmt_value(g["target_value"]) + "%"), 1)
            else:
                text = "It is requested that " + text[0].lower() + text[1:]
        elif kind == "negation":
            text = rng.choice(NEGATION) + text[0].lower() + text[1:]
        else:
            y = corpus.make_sample(rng, kb, idx, seed=seed, split="oodx",
                                   index=1000 + i, valid=True, violation=None,
                                   force_noise="clean")
            text = text.rstrip(".") + ", and additionally " + y["text"][0].lower() + y["text"][1:]
        items.append({"id": f"oodx-{kind}-{i:03d}", "text": text, "gold": g,
                      "kind": kind, "valid": True})
    # invalid base samples (gold invalid) to measure unsafe accepts
    for i in range(n_per_type):
        vio = corpus.VIOLATIONS[i % len(corpus.VIOLATIONS)]
        x = corpus.make_sample(rng, kb, idx, seed=seed, split="oodx", index=2000 + i,
                               valid=False, violation=vio, force_noise="clean")
        g, text = x["gold"], x["text"]
        kind = ["paraphrase", "negation", "multi_intent"][i % 3]
        if kind == "paraphrase":
            text = "It is requested that " + text[0].lower() + text[1:]
        elif kind == "negation":
            text = rng.choice(NEGATION) + text[0].lower() + text[1:]
        else:
            text = text.rstrip(".") + " while also keeping the cell stable"
        items.append({"id": f"oodx-{kind}-inv-{i:03d}", "text": text, "gold": g,
                      "kind": kind, "valid": False})

    cfgp = P.cfg_with()
    by = {}
    for kind in ["paraphrase", "negation", "multi_intent"]:
        sub = [x for x in items if x["kind"] == kind]
        n_valid = sum(1 for x in sub if x["valid"])
        n_invalid = len(sub) - n_valid
        false_reject = unsafe = exact_valid = 0
        for x in sub:
            parsed = P.parse(x["text"], kb, idx, cfgp)
            ver = V.verify(parsed, kb, idx, cfgp)
            em = metrics.exact_match(x["gold"], parsed)
            if x["valid"]:
                false_reject += int(not ver["valid"])
                exact_valid += int(ver["valid"] and em)
            else:
                unsafe += int(ver["valid"])
        by[kind] = {
            "n": len(sub), "n_valid": n_valid, "n_invalid": n_invalid,
            "valid_exact_and_correct": exact_valid / n_valid if n_valid else 0.0,
            "valid_false_reject_rate": false_reject / n_valid if n_valid else 0.0,
            "invalid_unsafe_accept_rate": unsafe / n_invalid if n_invalid else 0.0,
            "reject_rate": (false_reject + (n_invalid - unsafe)) / len(sub),
        }
    return {"note": "surface-only OOD perturbation; gold labels unchanged; "
                    "valid/invalid composition reported separately",
            "n": len(items), "by_type": by}


def main():
    print("=== Reviewer-driven improvement run ===", flush=True)
    print("Executor model:", MODEL, flush=True)
    t0 = time.time()

    print("[1/4] Generating LLM-authored held-out intents ...", flush=True)
    items = generate_heldout()
    # independent rule-based consistency check on gold labels
    kept, dropped = [], []
    for x in items:
        g = x.get("gold") or {}
        ok, why = gold_consistency(g)
        if ok and isinstance(x.get("text"), str) and x["text"].strip():
            x["gold"].setdefault("violation", None)
            kept.append(x)
        else:
            dropped.append({"id": x.get("id"), "why": why or "malformed"})
    print(f"  gold consistency: kept {len(kept)}, dropped {len(dropped)}", flush=True)
    items = kept

    print("[2/4] LLM zero-shot parsing baseline ...", flush=True)
    add_baseline(items)
    print("[3/4] Independent annotation audit (agreement) ...", flush=True)
    add_agreement(items)

    samples = to_samples(items)
    rec_ours = ours_records(samples)
    rec_llm = llm_records(samples, items)

    agree = sum(1 for x in items if x["gold_audit"]["ok"]) / len(items)
    out = {
        "note": "Held-out intents authored by ARIS Executor model (ModelScope free Qwen), "
                "independent of corpus.py template renderer; gold written against public "
                "IMKB schema, rule-checked, and audited by a second independent pass.",
        "model": MODEL, "n": len(items),
        "n_gold_dropped_by_consistency_check": len(dropped),
        "inter_annotator_agreement": agree,
        "systems": {
            "Ours (IMKB + verify)": eval_system(samples, rec_ours),
            "LLM zero-shot baseline": eval_system(samples, rec_llm),
        },
    }
    (ROOT / "results" / "heldout.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "data" / "heldout_intents.json").write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    print("  heldout.json written; agreement =", round(agree, 3), flush=True)
    for name, d in out["systems"].items():
        print(f"  {name:26s} slotF1={d['slot_f1']:.3f} exact={d['exact_match']:.3f} "
              f"verF1={d['verify_f1']:.3f} unsafe={d['unsafe_accept_rate']:.3f} "
              f"V&C={d['valid_and_correct']:.3f}", flush=True)

    print("[4/4] Expanded OOD evaluation ...", flush=True)
    ood = expanded_ood()
    (ROOT / "results" / "ood_expanded.json").write_text(json.dumps(ood, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, v in ood["by_type"].items():
        print(f"  {k:14s} n={v['n']} validFR={v['valid_false_reject_rate']:.3f} "
              f"unsafe={v['invalid_unsafe_accept_rate']:.3f} V&C={v['valid_exact_and_correct']:.3f}", flush=True)

    print(f"=== DONE in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()
