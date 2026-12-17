"""Prepare round-3 AI-review inputs: plain paper text + verified result digest.

    python src/prepare_review_v3.py
"""
from __future__ import annotations

import glob, json, os, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / ".s-tmp" / "ai-review"
TMP.mkdir(parents=True, exist_ok=True)

out = []
for f in sorted(glob.glob(str(ROOT / "paper" / "sec" / "*.tex"))):
    s = Path(f).read_text(encoding="utf-8")
    s = re.sub(r"\\(?:begin|end)\{[^}]*\}", "", s)
    s = re.sub(r"\\(?:section|subsection|label|ref|cite|textbf|textit|emph|caption|input|centering|small|footnotesize)\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^]]*\])?", "", s)
    s = re.sub(r"[{}%&]", "", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    out.append("=== " + os.path.basename(f) + " ===\n" + s.strip())
txt = "\n\n".join(out)
(TMP / "paper_text.txt").write_text(txt, encoding="utf-8")

names = ["main_results", "paired_bootstrap", "verification", "stress", "efficiency",
         "error_analysis", "ablation", "robustness", "dataset_stats",
         "heldout", "ood_expanded", "heldout_v3", "llm_baseline_main", "scaleup_v3",
         "out_of_schema"]
d = {}
for n in names:
    p = ROOT / "results" / (n + ".json")
    if p.exists():
        d[n] = json.loads(p.read_text(encoding="utf-8"))
(TMP / "results_digest.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
print("paper_text.txt chars =", len(txt))
print("results_digest.json chars =", len(json.dumps(d)))
print("digest files =", list(d))
