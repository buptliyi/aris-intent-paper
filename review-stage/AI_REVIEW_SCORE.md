# AI 审稿评分报告（评分标准：AI 审稿）

> 生成时间：2026-12-16 · 论文：*An Intent Meta-Knowledge Base for Joint Parsing and
> Verification of RAN Optimization Intents*（CVPR 2026 author-kit，8 页）
> 审稿方式：**两个国产免费大模型独立审稿**（ModelScope API-Inference，真实 HTTP 200 调用，
> 未使用 Claude）。原始响应：`ai_review_raw_executor.json`、`ai_review_raw_reviewer.json`。

---

## 一、审稿设置

| 项 | 值 |
|---|---|
| 主审（严格） | `Qwen/Qwen3.8-27B`，147.5 s，finish=stop |
| 副审（评判专用） | `opencompass/CompassJudger-1-32B-Instruct`，24.8 s，finish=stop |
| 输入 | 论文 8 节纯文本（26,318 字符）+ 经核验的实验记录（主表、bootstrap、V1–V6、OOD、效率、消融、误差分析、审计） |
| 量表 | 1–10（1 = reject 级，5 = borderline，10 = exceptional）；6 个维度 + Overall + Recommendation + Confidence |
| 约束 | 明确禁止复述结果表、禁止空洞表扬；novelty ≥7 需真正新研究思想，experimental rigor ≥7 需真实/外部数据或学习基线 |

这对应 ARIS 的 Executor + Reviewer 跨模型对抗审稿设定。两份审稿互相独立，未共享对方输出。

---

## 二、最终分数

> **综合评分：4.5 / 10 —— Weak Reject（置信度 4/5）**

| 维度（1–10） | 主审 Qwen | 副审 CompassJudger（原值，疑似 5 分制） | 折算到 10 |
|---|---|---|---|
| Novelty | 4.5 | 4.0 | 8.0 |
| Technical Soundness | 5.5 | 4.5 | 9.0 |
| Experimental Rigor | **4.0** | 3.5 | 7.0 |
| Reproducibility | **9.5** | 5.0 | 10.0 |
| Clarity | 8.5 | 4.5 | 9.0 |
| Significance | 4.0 | 4.0 | 8.0 |
| **Overall** | **4.5** | **4.2** | **8.4** |
| Recommendation | **Weak Reject** | "recommended for acceptance" | — |
| Confidence | 4 | 4 | — |

**为什么采信 4.5 而不是 8.4**：副审没有遵守规定的 1–10 量表与分节格式（多出
`## 4. Contributions` 节、Recommendation 未使用规定选项、Reproducibility 给 5.0 视为满分、
Overall 4.2 却写"推荐接受"，明显按 5 分制理解），且其评语只有泛泛三条弱点、
未引用任何章节/表格/数值。更硬的证据是 API `usage`：主审 `prompt_tokens=7737`（完整读到了
29,888 字符输入），副审 `prompt_tokens=2048` —— **输入被截断**，它只看到了论文的很小一部分，
这直接解释了它的泛泛而谈与量表错乱。主审则逐条引用 Sec. 3.1、4.1、4.2、5.5、5.6、6 与
`tab:main`、`tab:stress`、`tab:ablation` 等具体证据，并给出可执行的 Action。
按"证据充分且遵循量表者优先"的原则，以主审为准；副审折算值仅作为**宽松上界参考**，
故合理区间为 **4.5–8.4，中位可信值 4.5–5.0**。

---

## 三、主审认定的优点（引用原文证据）

1. 共享 schema 使解析/验证一致性论证具体化，每次拒绝可引用规则（Sec. 3.1、3.3、Table `tab:rules`）。
2. 复现性极强：纯 Python、表图由 JSON 直接渲染、只读重算 `max |delta| = 0.00e+00`（Sec. 4.4）。
3. 不夸口：Sec. 5.7 与 Sec. 6 明确声明合成闭合世界基准，1.000 只度量内部一致性。
4. OOD 压力测试是有价值的安全探针：unseen-unit 拒绝 100%、double-typo 拒绝 58.8%，基线全不拒绝（Sec. 5.5）。
5. 消融与设计对应：去 synonym grounding → exact 0.834；去 V1 → Ver.F1 0.909 而解析仍 1.000（Sec. 5.3）。

## 四、扣分主因（按严重度排序，含审稿人给的 Action）

| # | 弱点 | 审稿人建议 |
|---|---|---|
| 1 | **主评估按构造饱和**：基准由系统消费的同一份 IMKB 渲染、gold 标签构造即精确，`tab:main` 的 1.000 证明的是内部一致性而非泛化（Sec. 4.1） | 增加人工撰写/运营商日志导出的留出测试集，报告标注者一致性与至少一个外部语料 |
| 2 | **基线不代表 SOTA**：B1/B2 接受全部非法意图，B3 是自家解析器的消融；无学习式语义解析器、LLM zero/few-shot 或已有 IBN 验证基线（Sec. 4.2） | 加 learned parser + 独立 verifier、schema-guided LLM 基线 |
| 3 | **领域覆盖太小**：仅 8 个 metric、4 类 operator、5 类 scope、6 条规则（Sec. 3.1、6） | 从 3GPP TS 28.312 / 运营商文档导出更大 schema，报告覆盖率与维护成本 |
| 4 | **OOD 太窄且未量化 fail-closed 代价**：仅双拼写错误与未见单位；未给 valid/invalid 构成、有效 OOD 的误拒率（Sec. 5.5） | 报告 valid OOD 误拒、invalid OOD 误收，并补 paraphrase / negation / multi-intent / multilingual |
| 5 | 统计验证受限于确定性生成器：bootstrap 只刻画生成样本的抽样波动（Sec. 6） | 在人工样本、seed、独立 schema 版本上给 CI/方差 |
| 6 | 效率评估支撑不足且顺序可疑：full 0.293 ms 反快于 parse-only 0.353 ms，仅 3 次重复单 CPU（Sec. 5.6） | 分阶段延迟、warm-up、多机器、方差/分位数 |

**结论**：这是一个干净、可审计、诚实报告失败的工程成果，但**不足以证明可泛化的意图理解能力**，
因此 4.5 / Weak Reject。

---

## 五、两个模型的共识（增强结论可信度）

尽管分数分歧明显，两份审稿在**定性判断上高度一致**：都肯定「共享符号结构 + fail-closed
OOD + 可复现」，也都把「合成语料 / 缺真实世界验证 / 缺规模化分析」列为首要弱点。
这些与仓库内 `AUTO_REVIEW.md`（ARIS 审稿循环 8 个 issue）、`NARRATIVE_REPORT.md`
以及论文 Limitations 完全吻合 —— 说明 AI 审稿确实在审论文内容，而非随机打分。

---

## 六、按此评分标准的提分路径（若要冲 7+）

1. **加一个外部/人工留出集**（哪怕 100–200 条真实运营商风格意图）+ 标注一致性 → 直接补上最致命的第 1 条。
2. **加一个 LLM 或学习式解析基线**与同一 IMKB verifier 配对 → 补第 2 条，同时让 novelty 论证更站得住。
3. **扩充 OOD**：paraphrase / negation / multi-intent，并分别报告 valid 误拒与 invalid 误收 → 补第 4 条，把 fail-closed 从"探针"变成"量化结论"。
4. 从 3GPP 文档扩展 schema 并报告覆盖率 → 补第 3 条。

前两条是分数跃迁的关键；仅优化排版或增加图表不会改变 Overall。

---

## 七、审计信息

- 调用脚本：`D:\ARIS\ai_review.py`（凭据从用户级 ARIS 配置读取，未写入仓库）
- 原始响应：`review-stage/ai_review_raw_executor.json`、`review-stage/ai_review_raw_reviewer.json`
  （含 `input_chars`、`elapsed_s`、`usage`、`finish`，无 API Key）
- `usage` 关键差异：主审 `prompt_tokens=7737 / completion_tokens=7967`（含 6482 reasoning tokens），
  副审 `prompt_tokens=2048 / completion_tokens=644`（输入被截断）
- 论文与结果输入材料在 `.s-tmp/ai-review/`（已 gitignore），可复核审稿人实际看到的内容
- 论文 PDF：`submit/IMKB-Intent-CVPR2026.pdf` · 仓库：https://github.com/buptliyi/aris-intent-paper
