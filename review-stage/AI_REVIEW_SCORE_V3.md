# AI 审稿复评报告（v3，第二轮提分后）

> 生成时间：2026-12-17 · 论文：*An Intent Meta-Knowledge Base for Joint Parsing and
> Verification of RAN Optimization Intents*（CVPR 2026 author-kit，**12 页，7 图 13 表**）
> 对应改进记录：`review-stage/ARIS_IMPROVEMENT_LOG_V3.md`（由 ARIS agent 真实生成，68 行）
> 原始响应：`ai_review_raw_{executor,reviewer}_v3.json` 与 `ai_review_raw_{executor,reviewer}_v3b.json`

---

## 一、结论

> **最终复评分数：4.5 / 10 —— Weak Reject（置信度 4/5）**
> 三轮轨迹：4.5 / 10（Weak Reject）→ 5.0 / 10（Borderline）→ **4.5 / 10（Weak Reject）**。

**必须如实说明：本轮没有提升 Overall 分数。** 两次独立主审调用（补出 out-of-schema
评测前后各一次）均给出 4.5，v2 的 5.0 是一次相对宽松的评分。真正提升的是
**Experimental Rigor：4.0 → 5.0 → 6.0 / 5.5**，即本轮针对的维度；但 Overall 被
Novelty（4.5–5.0）与 Significance（4.5）以及"始终没有真实运营商日志"锁住。
审稿标准随材料变强而提高：v3 主审列出 6 条具体弱点，其中"留出集仍是
schema-conditioned""学习基线单次运行""缺 out-of-schema 评测"都是本轮新增材料
带来的新要求；我们补上了最后一条，后两条仍需要外部数据或多轮训练，本轮未做。

审稿设置与前两轮**完全一致**：同样两个国产免费模型（ModelScope API-Inference）、
同样 1–10 量表与评分 guidance、同样六维度 + Overall + Recommendation + Confidence，
仅把材料换成 v3 论文全文与新增实验记录。因此分数可比。

## 二、分数对照

| 维度（1–10） | v1 Qwen | v2 Qwen | v3 Qwen | **v3b Qwen（最终）** | v3 副审（5 分制原值） |
|---|---|---|---|---|---|
| Novelty | 4.5 | 5.5 | 5.0 | **4.5** | 4.0 |
| Technical Soundness | 5.5 | 6.0 | 6.0 | **5.5** | 4.5 |
| Experimental Rigor | 4.0 | 5.0 | **6.0** | **5.5** | 4.2 |
| Reproducibility | 9.5 | 9.0 | 8.0 | **9.0** | 4.3 |
| Clarity | 8.5 | 8.0 | 7.0 | **8.0** | 4.4 |
| Significance | 4.0 | 5.0 | 4.5 | **4.5** | 4.1 |
| **Overall** | **4.5** | **5.0** | **4.5** | **4.5** | 4.2（折算 8.4） |
| Recommendation | Weak Reject | Borderline | Weak Reject | **Weak Reject** | Accept w/ minor rev. |
| Confidence | 4 | 4 | 4 | 4 | 4 |

**为何以主审为准**：API `usage` 显示主审 `prompt_tokens=12017`（v3）/ `12494`（v3b），
完整读到 4 万余字符输入；副审两次均只有 `2048`（**输入被截断**），且其
Reproducibility 给 4.0/4.3 却写"推荐接受"，明显按 5 分制理解量表。因此副审
`Overall 4.2/4.3`（折算 8.4–8.6，Accept with minor revisions）只作宽松上界参考，
不作为最终分数。副审 Experimental Rigor 从 v2 的 3.5 升到 4.2→4.5，方向与主审一致。

## 三、本轮用 ARIS 实际做了什么

- `aris.exe` 通过管道喂入明确任务真实运行（`D:\ARIS\improve-v3-session.sh`，
  日志 `D:\ARIS\logs\improve-v3-*.log`）：agent 读取 v2 复评第四节弱点、
  `src/improve_v3.py`、`data/3gpp_provenance.json`，用 bash / grep / PowerShell
  工具核实进程状态后写出 `review-stage/ARIS_IMPROVEMENT_LOG_V3.md`，并明确声明
  "没有编造尚未产出的数值"。
- 改进数据由 ARIS Executor 国产免费模型 `Qwen/Qwen3.8-27B` 真实生成
  （`src/improve_v3.py`，28 批次 次 API 调用，日志
  `D:\ARIS\logs\improve-v3-script.log`），全程无 Claude、无付费 API。

## 四、四项改进（对应 v2 复评剩余弱点）

| 弱点 | 动作 | 实测 |
|---|---|---|
| W1 留出集太小 | 规模扩大一个数量级 | 507 条撰写 → 369 条经独立规则核验保留（弃 138），120 条第二遍独立标注审计，一致率 1.000；配对 bootstrap +0.384，95% CI [0.319, 0.450] |
| W2 学习基线弱且未在主基准评测 | 完整披露 + 主基准评测 | 模型 / prompt / 解码参数 / 运行次数全部公开；主基准 100 条上 LLM exact 0.050 vs 符号系统 1.000 |
| W3 主基准按构造饱和 | 明确降格 | 合成主基准改称 consistency test，主结论改由大规模留出集支撑 |
| W4 IMKB 未经外部验证 | 3GPP 溯源 | 8 个 metric 对齐 TS 28.552 / 32.425 测量族与 TS 28.312 意图词汇；明确标注为溯源而非 KPI 实测验证 |

大规模留出集上：Ours slotF1 0.973 / exact 0.805 / Ver.F1 0.820 /
unsafe 0.165 / V&C 0.915；LLM 零样本基线 0.896 / 0.507 /
0.802 / 0.330 / 0.531。系统在该集合上**不再饱和**，且附带
误拒 / 误收 / 基线解析错误的定性案例。

**诚实声明**：这些文本是国产免费模型按 operator 工单 / 交接班 / SON 策略日志风格
撰写，**不是真实运营商日志**；规模、置信区间与误差案例缩小但未消除外部效度缺口。

## 五、审稿结论与剩余弱点

**主审明确认可的**（v3/v3b Strengths）：可复现工程（只读重算 `max|delta|=0`）、
主动把饱和主基准降格为 consistency test、诚实的失败分析与边界刻画、消融与规则归因、
新增学习基线与置信区间、稳定的机器可读 reason codes。v3b 还把 out-of-schema 评测
写进 Strengths 相关的失败分析。

**仍扣分的主因**（按严重度）：
1. 没有真实运营商日志 / 人工语料 / 人工标注一致性研究 —— 369 条留出集是 LLM 按
   schema 撰写、经同一 schema 规则核验（507 撰写弃 138），主审称"外部式证据仍是
   schema-conditioned"。
2. 主基准按构造饱和，仍占据实验叙事的主表位置。
3. 学习基线单次运行、零样本、无方差 / 无 few-shot / 无微调 / 无约束解码。
4. schema 仅 8 metric，3GPP 溯源是 traceability 而非 KPI 实测验证；范围与算子极性仍是工程先验。
5. 无端到端 RAN 验证；对新顶会而言 significance 有限。

**v3b 新提出的可操作要求**：做一个 schema 扩展实验（加入 RSRQ/SINR/Gbps/per-beam
后重测误拒与误收），以及多次运行的更强学习基线。这两项都需要改动/扩展 schema
或大量额外 API 调用，本轮未做 —— 也是 Overall 止步 4.5 的直接原因。

**结论**：本轮把"实验严谨性"从 5.0 推到 6.0（v3 首评）/ 5.5（v3b），并新增 4+1 项
可复现评测，但在"真实数据 / 新颖性 /  significance"三个评分天花板未动的情况下，
继续堆内部实验无法改变 Overall。若要冲 5.5+，唯一实质路径是引入真实运营商日志
留出集（人工标注一致性）、从 3GPP 规范文本自动归纳 schema，并做端到端 RAN 验证。

## 六、审计

- 审稿脚本：`D:\ARIS\ai_review.py`（凭据从用户级 ARIS 配置读取，不写入仓库）
- 输入材料：`src/prepare_review_v3.py` 生成论文纯文本与 `results/*.json` 摘要
- 数值回填：`src/fill_v3.py` 从结果 JSON 自动替换论文与文档中的全部占位符
- 前两轮报告：`AI_REVIEW_SCORE.md`、`AI_REVIEW_SCORE_V2.md`
- 只读复现审计：`python src/verify_reproducibility.py` → `AUDIT: PASS`
