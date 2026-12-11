# 实验与构建日志（真实执行记录）

> 本文件记录本机实际跑过的命令与输出要点，不含推测值。所有数字均可在
> `results/*.json` 中追溯，`results/raw/seed*.json` 保存逐样本 gold 与四个
> 系统的预测。

## 0. 环境体检

```
Python 3.13.14
numpy 2.5.5 / matplotlib 3.11.2 / reportlab 5.1.3 / pypdf（已安装）
PIL 可用；Microsoft Edge 可用
缺失：claude、codex、latexmk、pdflatex、bibtex、pdfinfo、nvidia-smi（无 GPU）、WSL、gh CLI
git 2.55.0（全局 user.name / user.email 未配置）
```

处理：`pip install numpy matplotlib reportlab`；TeX 引擎改用官方
`tectonic 0.17.0`（MSVC 版，GNU 版因缺 `libgcc`/`libstdc++` DLL 报
`0xC0000135` 不可用）；`pypdf` 用于解析校验生成的 PDF。

## 1. 实验主流程（已执行）

```bash
python src/run_experiments.py     # 生成 results/*.json + results/raw/seed{0..4}.json
python src/make_figures.py        # 生成 5 张图 + 7 个 LaTeX 表格
```

主表（5 seeds 均值，每 seed 800 条测试意图）：

| System | Slot F1 | Exact | Ver. F1 | Unsafe | V&C | Reason |
|---|---|---|---|---|---|---|
| B1 Regex-only | 0.864 | 0.194 | 0.000 | 1.000 | 0.193 | 0.000 |
| B2 Keyword-BOW | 0.966 | 0.794 | 0.000 | 1.000 | 0.748 | 0.000 |
| B3 IMKB-parse only | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.000 |
| Ours (IMKB + verify) | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 |

配对 bootstrap：Ours − B2 Keyword-BOW，V&C 增益
`mean = 0.2516`，95% CI `[0.2330, 0.2715]`，2000 次重采样。

其他结果文件：`ablation.json`、`robustness.json`、`verification.json`
（V1–V6 召回全 1.000）、`stress.json`（double_typo 精确率 0.412 /
拒绝率 0.588；unseen_unit 0.000 / 1.000）、`efficiency.json`
（Ours 0.293 ms/intent，3410 intents/s）、`dataset_stats.json`、
`dev_rule_coverage.json`、`error_analysis.json`（0 误拒 + 0 误收）、
`paired_bootstrap.json`。

## 2. 过程中发现并修复的问题

详见 `review-stage/AUTO_REVIEW.md`（8 条审稿意见 M1–M8）。最关键的几条：

- bootstrap 比较对象从 B3 改为 B2（原比较效应量为 0）；
- 多词单位别名导致 53 个误拒 → 在数值抽取前先改写多词别名，修复后 0 误拒；
- 短别名 `tp` 被模糊匹配到普通词 `to` → 模糊阶段排除 <4 字符别名；
- in-distribution 全 1.000 缺乏可信度 → 新增 OOD 压力测试与 §5.7 诚实说明；
- 效率表 caption 原写「验证增加 0.057 ms」，与实测（parse-only 0.353 ms
  vs 完整系统 0.293 ms）矛盾 → 改为「验证开销在测量噪声内不可测」，
  并由 JSON 动态生成 caption 数值；
- 5 张表格 `Overfull \hbox` → 在 `make_figures.py` 的 `wrap_table()` 中
  用 `\resizebox` 适配栏宽，重新编译后 Overfull 计数为 0。

## 3. 论文与 PDF 构建（已执行）

```bash
# MSVC 版 tectonic 编译官方 CVPR 2026 源码
cd paper && ../../.tools/msvc/tectonic.exe --keep-logs main.tex
```

- 首次运行自动拉取 `times.sty`、`natbib.sty`、`lineno.sty`、
  `cleveref.sty`、字体 tfm/pfb 等 TeX 包，约 57 秒完成。
- 编译结果：`EXIT=0`，`main.pdf` = 317,412 字节。
- 最终日志：`Overfull` 计数 **0**；BibTeX `.blg` **无任何警告**
  （补上 3GPP 条目的 year 后）；仅剩模板自带 `lineno.sty` 的 UTF-8
  无关警告。

### PDF 内容校验（pypdf 实际提取）

```
PAGES: 8 | CHARS: 33670 | IMAGES: 5
MISSING: NONE          # 检查了 Abstract/Introduction/Related Work/Method/
                       # Experimental Setup/Results/Limitations/Conclusion/
                       # References 及 0.864/0.966/0.794/0.748/0.252/
                       # 0.233/0.412/0.588/3410 等数字
undefined-ref markers (??): 0
```

引用完整性检查：8 个 section 文件、13 个 bib 键全部被引用且无未定义引用、
所有 `\input` / `\includegraphics` 目标均存在。

### 备用 PDF（无 TeX 环境）

```bash
python src/make_pdf.py     # -> submit/IMKB-Intent.pdf
```

校验：6 页、5 张图、Table 1–7、Figure 1–5、全部章节与 References 均存在。

## 4. 可复现性审计（已执行，只读）

```bash
python src/verify_reproducibility.py
```

输出：

```
[1] regenerated seed0: 800 samples, stored: 800, mismatches: 0
[2] recomputed 4 systems x 6 metrics from raw: max |delta| = 0.00e+00
[3] paired bootstrap: valid_and_correct (Ours - B2 Keyword-BOW)
    mean=0.2516, 95% CI [0.2330, 0.2715], n=2000
AUDIT: PASS - every reported aggregate is reproducible from raw records
```

即：论文主表的每个数字都能从逐样本原始记录用仓库内的 `metrics.py`
独立重算出来，且语料生成器完全确定性。

## 5. 交付物校验

| 文件 | 大小 / 状态 |
|---|---|
| `submit/IMKB-Intent-CVPR2026.pdf` | 317,412 B，8 页，官方 CVPR 2026 模板，**主提交件** |
| `submit/IMKB-Intent.pdf` | 269,886 B，6 页，无 TeX 备用 |
| `paper/main.pdf` | 与主提交件一致 |
| `results/raw/seed0.json` … `seed4.json` | 5 份，每份 800 样本 × 4 系统预测 |
| `results/figures/*.png` | 5 张 |
| `results/tables/*.tex` | 7 个（全部由 JSON 生成） |

## 6. 尚未由本机完成的事项

- **创建公开 GitHub 仓库并 push**：本机无 `gh` CLI、无 GitHub 凭据，
  必须由账号持有人完成，步骤见 `docs/PUBLISH_TO_GITHUB.md`。
- **用真实 ModelScope API Key 跑 ARIS Agent 循环**：本机未配置 Key，
  配置步骤见 `docs/ARIS_FREE_MODEL_SETUP.md`；实验与论文本身不依赖该
  Key，已在本机完整生成。
