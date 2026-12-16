# AI 审稿复评报告（v2，提分后）

> 生成时间：2026-12-16 · 论文：*An Intent Meta-Knowledge Base for Joint Parsing and
> Verification of RAN Optimization Intents*（CVPR 2026 author-kit，**10 页，6 图 9 表**）
> 对应改进记录：`review-stage/ARIS_IMPROVEMENT_LOG.md`（由 ARIS agent 真实生成，52 行）
> 原始响应：`ai_review_raw_executor_v2.json`、`ai_review_raw_reviewer_v2.json`

---

## 一、结论

> **复评分数：5.0 / 10 —— Borderline（置信度 4/5）**
> **相比首次审稿 4.5 / 10（Weak Reject）提升 +0.5，推荐等级跨过接收边界。**

审稿设置与首次**完全一致**：同样两个国产免费模型、同样 1–10 量表、同样评分 guidance、
同样六维度 + Overall + Recommendation + Confidence，仅把材料换成 v2 论文全文
（32,052 字符）与新增实验记录（输入共 37,886 字符）。因此分数可比。

## 二、分数对照

| 维度（1–10） | v1 Qwen | **v2 Qwen** | 变化 | v2 副审（5 分制原值） |
|---|---|---|---|---|
| Novelty | 4.5 | **5.5** | +1.0 | 4.0 |
| Technical Soundness | 5.5 | **6.0** | +0.5 | 4.5 |
| Experimental Rigor | 4.0 | **5.0** | **+1.0** | 4.5（v1 为 3.5） |
| Reproducibility | 9.5 | 9.0 | −0.5 | 5.0 |
| Clarity | 8.5 | 8.0 | −0.5 | 4.5 |
| Significance | 4.0 | **5.0** | +1.0 | 4.0 |
| **Overall** | **4.5** | **5.0** | **+0.5** | 4.3（折算 8.6） |
| Recommendation | Weak Reject | **Borderline** | ↑ | "should be accepted" |
| Confidence | 4 | 4 | — | 4 |

主审 `prompt_tokens=9750`（完整读到 37,886 字符输入），副审仍为 `2048`（**输入被截断**），
故与首次一样以主审为准。副审的 Experimental Rigor 从 3.5 升到 4.5，与主审方向一致，
构成独立佐证。Reproducibility / Clarity 略降是审稿人对新增章节篇幅与更高标准的主观调整，
不影响总体提升。

## 三、提分归因（审稿人明确认可的）

主审 v2 的 Strengths 中新增/强化的表述：

1. "**Honest problem framing and limitation disclosure**" —— 论文主动声明留出集仍是
   LLM 撰写、规模小（Sec. 1、5.9、6）。
2. "**Useful fail-closed and OOD analysis**" —— 特别指出扩充 OOD 套件把 false rejects
   与 unsafe accepts 分开报告（Sec. 5.8）。
3. 审稿结论原文：*"the strongest aspects are the paper's reproducibility, clarity, and
   honest fail-closed analysis, especially the JSON-verified experimental record and the
   explicit coverage–safety trade-off in Secs. 5.5–5.8"*。

对应实现的三项改进（ARIS 驱动）：

| 动作 | 实现 | 效果 |
|---|---|---|
| 独立留出集 + 标注审计 | 40 条 LLM 撰写 → 规则核验保留 27 条，双遍一致率 1.000 | 系统**不再饱和**：exact 1.000 → **0.481**，结果可证伪 |
| LLM 零样本学习基线 | 同一 27 条文本上的 learned comparator | V&C **0.500 vs 0.000**，配对 bootstrap +0.497 CI [0.300, 0.700] |
| 扩充 OOD + 代价量化 | 120 条，3 类现象，valid/invalid 各半 | 非法误收全 0.000；合法误拒 0.200/0.000/0.200 明确报告 |

## 四、复评仍指出的弱点（决定后续天花板）

1. **留出集太小且非真正外部**：n=27、LLM 撰写、gold 仍按同一 schema 核验；
   要求 ≥300 条人工/运营商日志样本 + 置信区间 + 定性误差案例。
2. **学习基线偏弱且未充分说明**：只在 27 条上做 zero-shot，未在主 4,000 条基准上评测；
   要求给出精确模型、prompt、解码参数与运行次数。
3. **主基准按构造饱和**（仍是首要弱点）：应把合成基准降格为一致性测试，主结论依赖外部数据。
4. **IMKB 未经外部验证**：8 个 metric / range / operator 是工程先验，需对齐 3GPP TS 28.312。
5. **无端到端 RAN 验证**：安全结论是结构性的，非运行性的。
6. 主审还指出一处矛盾（Limitations 称不能处理 negation，但 negation 子集 V&C 1.000）——
   **已在 v2 最终稿中修正**：明确该子集只测试前置对比短语而非语义否定。

## 五、审计

- 调用脚本：`D:\ARIS\ai_review.py`（凭据从用户级 ARIS 配置读取，不写入仓库）
- 首次审稿：`AI_REVIEW_SCORE.md`；改进日志：`ARIS_IMPROVEMENT_LOG.md`（ARIS agent 真实工具调用产物）
- ARIS 会话日志：`D:\ARIS\logs\improve-*.log`、`improve-log-*.log`
- 复现：`python src/improve_experiments.py` → `python src/make_figures.py` → Tectonic 编译
- 只读审计：`python src/verify_reproducibility.py` → `AUDIT: PASS`（`max |delta| = 0`）
