# 作业提交清单（对照导师要求逐项核对）

导师原始要求：

| # | 要求 | 当前状态 |
|---|---|---|
| 1 | 独立完成一篇由 ARIS 构建的论文 | ✅ 按 ARIS 工作流结构保留 `idea-stage/`、`refine-logs/`、`review-stage/`、`NARRATIVE_REPORT.md` 与 `paper/`；`docs/ARIS_FREE_MODEL_SETUP.md` 给出免费模型复跑配置 |
| 2 | 论文使用英文 | ✅ `paper/main.tex` + `paper/sec/*.tex` 全英文 |
| 3 | 提交论文 PDF，**包含完整实验结果** | ✅ 主表、消融、鲁棒性、逐规则验证、OOD 压力测试、效率、配对 bootstrap、误差分析、5 图 7 表全部在 PDF 中 |
| 4 | 给出**可访问的 GitHub 代码链接** | ⚠️ 本地 git 仓库已完成；**需要你创建公开远程仓库并 push**（见 `docs/PUBLISH_TO_GITHUB.md`），这一步必须由账号持有人完成 |
| 5 | 参考 CVPR 2026 模板 | ✅ 直接采用官方 `cvpr-org/author-kit` 的 `CVPR2026-v1(latex)` 标签文件：`cvpr.sty`、`preamble.tex`、`ieeenat_fullname.bst`、`main.tex` 骨架 |

---

## 提交前必须自己完成的 3 件事

1. **创建公开 GitHub 仓库并推送** → 按 `docs/PUBLISH_TO_GITHUB.md` 执行，
   得到形如 `https://github.com/<你的用户名>/aris-intent-paper` 的链接，
   用浏览器无登录打开验证可访问。
2. **把链接写进提交说明**（或在论文 PDF 首页脚注/提交页面填写），
   不要只写在聊天里。
3. **确认双盲**：仓库、README、PDF 元数据里都不要出现真实姓名/学校。

---

## 交付物清单

```
submit/
  └── <最终提交的 PDF>          # 含完整实验结果
paper/
  ├── main.tex                  # CVPR 2026 官方模板骨架，双盲匿名
  ├── main.bib                  # 13 条参考文献
  ├── sec/*.tex                 # 8 节英文正文
  ├── tables/*.tex              # 7 张自动生成表格
  ├── figures/*.png             # 5 张自动生成图
  └── cvpr.sty / preamble.tex / ieeenat_fullname.bst
results/
  ├── *.json                    # 全部聚合结果
  ├── raw/seed{0..4}.json       # 每 seed 每样本 gold + 4 个系统预测
  ├── figures/*.png
  └── tables/*.tex
src/                            # 全部可复现代码
data/imkb.json                  # 核心创新点：意图元知识库
README.md / requirements.txt / LICENSE / .gitignore
idea-stage/ refine-logs/ review-stage/ NARRATIVE_REPORT.md   # ARIS 工作流产物
docs/                           # 免费模型配置、实验日志、推送步骤、本清单
```

## 三条命令复现所有数字

```bash
python -m pip install -r requirements.txt
python src/run_experiments.py
python src/make_figures.py
```

## 验收自查（建议逐条点一遍）

- [ ] PDF 能打开，页数为正，图表和表格没有缺失或被截断
- [ ] PDF 中每个数字都能在 `results/*.json` 里找到对应项
- [ ] `results/raw/seed0.json` 存在且含 `samples` 与 `systems`
- [ ] GitHub 链接**未登录**浏览器可打开，README 正常渲染
- [ ] 仓库为 Public（不是 Private），否则导师无法访问
- [ ] 论文为英文且匿名
- [ ] 提交说明里包含 GitHub 链接
