# 作业提交清单（对照导师要求逐项核对）

导师原始要求：

| # | 要求 | 当前状态 |
|---|---|---|
| 1 | 独立完成一篇由 ARIS 构建的论文 | ✅ 按 ARIS 工作流结构保留 `idea-stage/`、`refine-logs/`、`review-stage/`、`.aris/runs/`、`NARRATIVE_REPORT.md` 与 `paper/`；`docs/ARIS_FREE_MODEL_SETUP.md` 给出免费模型复跑配置 |
| 2 | 论文使用英文 | ✅ `paper/main.tex` + `paper/sec/*.tex` 全英文 |
| 3 | 提交论文 PDF，**包含完整实验结果** | ✅ `submit/IMKB-Intent-CVPR2026.pdf`（12 页，7 图 13 表）；主表、消融、鲁棒性、逐规则验证、OOD 压力测试、效率、配对 bootstrap、误差分析，v2 新增的 LLM 撰写留出集 / LLM 零样本基线 / 扩充 OOD，以及 v3 新增的大规模留出集、主基准学习基线、3GPP 溯源表全部在 PDF 中 |
| 4 | 给出**可访问的 GitHub 代码链接** | ✅ **https://github.com/buptliyi/aris-intent-paper**（Public，页面 200；`README.md`、`results/main_results.json`、`submit/IMKB-Intent-CVPR2026.pdf` 均 200） |
| 5 | 参考 CVPR 2026 模板 | ✅ 直接采用官方 `cvpr-org/author-kit` 的 `CVPR2026-v1(latex)` 标签文件：`cvpr.sty`、`preamble.tex`、`ieeenat_fullname.bst`、`main.tex` 骨架 |

---

## 提交前最后一步（只需你做这一件）

把下面这行链接**填进作业的提交说明 / 提交页面**（不要只留在聊天里）：

```
https://github.com/buptliyi/aris-intent-paper
```

PDF 文件用 `submit/IMKB-Intent-CVPR2026.pdf`，上传前可改名为便于识别的文件名。

其余都已完成：公开仓库已推送（最新 commit 见仓库）、双盲已确认（作者统一 `Anonymous <anonymous@submission.org>`）、API Key 与会话记录未进入 git 历史。

---

## 交付物清单

```
submit/
  ├── IMKB-Intent-CVPR2026.pdf     # ★ 主提交 PDF（12 页，官方 CVPR 模板，v3 已提分）
  └── IMKB-Intent.pdf              # 备用 PDF（6 页，无需 TeX，内容等价）
paper/
  ├── main.tex                     # CVPR 2026 官方模板骨架，双盲匿名
  ├── main.bib                     # 15 条参考文献
  ├── sec/*.tex                    # 8 节英文正文
  ├── tables/*.tex                 # 13 张自动生成表格
  ├── figures/*.png                # 7 张自动生成图
  └── cvpr.sty / preamble.tex / ieeenat_fullname.bst
results/
  ├── *.json                       # 全部聚合结果
  ├── raw/seed{0..4}.json          # 每 seed 每样本 gold + 4 个系统预测
  ├── figures/*.png
  └── tables/*.tex
src/                               # 全部可复现代码
data/imkb.json                     # 核心创新点：意图元知识库
README.md / requirements.txt / LICENSE / .gitignore
idea-stage/ refine-logs/ review-stage/ .aris/ NARRATIVE_REPORT.md   # ARIS 工作流产物
docs/                              # 免费模型配置、实验日志、推送步骤、本清单
SUBMISSION_PACKAGE.md              # 作业完整内容总览（含关键结果与提交说明模板）
```

## 三条命令复现所有数字

```bash
python -m pip install -r requirements.txt
python src/run_experiments.py
python src/make_figures.py
python src/improve_experiments.py   # v2 提分实验（需 ModelScope 免费 Key）
python src/improve_v3.py            # v3 提分实验（需 ModelScope 免费 Key）
```

只读审计：`python src/verify_reproducibility.py`，须打印 `AUDIT: PASS`。

## 验收自查（已逐条核对）

- [x] PDF 能打开，12 页，7 图 13 表无缺失、无 Overfull、无 `??` 引用
- [x] PDF 中每个数字都能在 `results/*.json` 里找到对应项（表格由脚本直接渲染）
- [x] `results/raw/seed0.json` 存在且含 `samples` 与 `systems`
- [x] GitHub 链接**未登录**浏览器可打开，README 正常渲染
- [x] 仓库为 Public（`private: false`），导师可访问
- [x] 论文为英文且匿名
- [ ] 提交说明里包含 GitHub 链接 ← **唯一待办，由你填写**
