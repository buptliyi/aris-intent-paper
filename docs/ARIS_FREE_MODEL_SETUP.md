# 用免费模型（ModelScope）跑 ARIS 工作流

> 本文件说明如何把 ARIS 官方工作流接到 **完全免费** 的模型上，用于复现本仓库
> `idea-stage/` → `refine-logs/` → `review-stage/` → `paper/` 这一套产物结构。

## 0. 先说清楚本机实际做了什么（重要，避免误会）

- 本仓库的**实验与论文全部在本机运行生成**：CPU、Python 3.13、纯标准库，
  没有调用任何 LLM API，因此**不需要 API Key 就能完整复现所有数字**。
- ARIS 官方仓库的 README / 中文配置指南 / 工作流说明已下载阅读，本仓库
  按 ARIS 约定的目录结构保留了各阶段产物（见 `idea-stage/`、`refine-logs/`、
  `review-stage/`、`NARRATIVE_REPORT.md` 和 `paper/`）。
- 下面给出的是**可复跑 ARIS Agent 循环的配置步骤**。由于本机没有配置
  ModelScope API Key、也没有安装 Claude/Codex CLI，**这一段没有在本机实际
  联网执行**，请你按步骤自行接入即可。

ARIS 仓库：<https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep>

---

## 1. 为什么是 ModelScope

ARIS 官方 `MODELSCOPE_GUIDE.md` 给出的方案：同一个 `ms-xxx` API Key 同时
提供两套兼容接口，且每天约有 **2000 次免费调用额度**，足够跑完一轮
idea → experiment → review → paper 循环。

| 角色 | 接口协议 | Endpoint | 推荐模型 |
|---|---|---|---|
| Executor（写/改代码、写论文） | Anthropic 兼容 | `https://api-inference.modelscope.cn` | `deepseek-ai/DeepSeek-V4-Pro` |
| Reviewer（独立审稿） | OpenAI 兼容 | `https://api-inference.modelscope.cn/v1` | `deepseek-ai/DeepSeek-R1` 或 `Qwen/Qwen3-235B-A22B-Instruct` |

关键点：**Executor 与 Reviewer 必须是不同模型**（跨模型对抗审稿是 ARIS 的
核心），否则 `/auto-review-loop` 会退化成自我复核。

## 2. 拿到 API Key

1. 注册 / 登录 <https://modelscope.cn>
2. 进入「账号设置 → 访问令牌 / API Key」，创建一个 `ms-` 开头的 Key
3. 记好这个 Key，下面两个环境变量都要用它

## 3. 配置 Executor（Anthropic 兼容层）

ARIS 的 Executor 走 Claude Code CLI，用环境变量指到 ModelScope：

```bash
export ANTHROPIC_BASE_URL="https://api-inference.modelscope.cn"
export ANTHROPIC_API_KEY="ms-你的Key"
export ANTHROPIC_MODEL="deepseek-ai/DeepSeek-V4-Pro"
```

Windows（PowerShell）：

```powershell
$env:ANTHROPIC_BASE_URL = "https://api-inference.modelscope.cn"
$env:ANTHROPIC_API_KEY  = "ms-你的Key"
$env:ANTHROPIC_MODEL    = "deepseek-ai/DeepSeek-V4-Pro"
```

## 4. 配置 Reviewer（llm-chat MCP，替代 Codex MCP）

这是免费方案里**最容易踩坑**的一步。ARIS 默认的 Reviewer 依赖
`mcp__codex__codex` / `mcp__codex__codex-reply`，而 Codex CLI 依赖 OpenAI
Responses API，多数第三方免费端点不支持。官方 ModelScope 指南因此要求改用
**`llm-chat` MCP**（走普通 OpenAI Chat Completions 兼容接口）。

在 Claude Code 的 MCP 配置中注册 `llm-chat`，指向 OpenAI 兼容端点：

```json
{
  "mcpServers": {
    "llm-chat": {
      "command": "npx",
      "args": ["-y", "llm-chat-mcp"],
      "env": {
        "LLM_BASE_URL": "https://api-inference.modelscope.cn/v1",
        "LLM_API_KEY": "ms-你的Key",
        "LLM_MODEL": "deepseek-ai/DeepSeek-R1"
      }
    }
  }
}
```

> `LLM_*` 这一层与上面的 `ANTHROPIC_*` 是**两套独立配置**：前者给
> Reviewer，后者给 Executor，不要混用变量名。

然后把依赖 Codex 的 skill 调用改成 `mcp__llm-chat__chat`：ARIS 提供了
**`/auto-review-loop-llm`** 变体，可直接使用，不必自己改 skill 文件；若使用
标准 `/auto-review-loop`，则需要把 skill 里的
`mcp__codex__codex` / `mcp__codex__codex-reply` 替换为 `mcp__llm-chat__chat`。

## 5. 工作流命令（按顺序）

```text
/idea-discovery        # 产出 idea-stage/IDEA_REPORT.md
/experiment-bridge     # 产出 refine-logs/EXPERIMENT_PLAN.md 并搭实验
/auto-review-loop-llm  # Executor 与独立 Reviewer 对抗审稿
/paper-writing         # venue: CVPR，输出英文 LaTeX
/paper-compile         # 需要 latexmk / pdflatex / bibtex / pdfinfo
```

或直接跑全流程：

```text
/research-pipeline  auto_write: true, venue: CVPR, topic: "基于意图元知识库的无线网络优化意图解析与验证"
```

**注意**：`/research-pipeline` 默认 `AUTO_WRITE = false`，且没有默认 venue。
如果只写 `/research-pipeline` 而不显式给 `auto_write: true, venue: CVPR`，
流程会在实验阶段停下，**不会生成论文**。这是最常见的"跑完了却没有 PDF"原因。

## 6. 与本仓库的对应关系

| ARIS 阶段 | 本仓库产物 |
|---|---|
| `/idea-discovery` | `idea-stage/IDEA_REPORT.md` |
| `/experiment-bridge` | `refine-logs/EXPERIMENT_PLAN.md`、`src/`、`data/imkb.json` |
| `/auto-review-loop-llm` | `review-stage/AUTO_REVIEW.md`（含 8 条审稿意见与修复记录） |
| `/paper-writing` | `paper/main.tex` + `paper/sec/*.tex`（英文、CVPR 2026、双盲匿名） |
| `/paper-compile` | `paper/main.pdf`（本机无 TeX，改用 tectonic / Overleaf / `src/make_pdf.py`） |

## 7. 本机环境限制说明（如实记录）

探测结果：无 `claude`、无 `codex`、无 `latexmk/pdflatex/bibtex/pdfinfo`、
无 `nvidia-smi`（无 GPU）、无 WSL；已安装 Python 3.13、numpy、matplotlib、
reportlab，以及 Microsoft Edge。因此：

- 实验与全部结果：**本机真实运行**（`python src/run_experiments.py`）
- 官方 CVPR PDF：优先用下载好的 `tectonic` 编译；若 TeX 包拉取失败，
  用 `src/make_pdf.py` 生成内容等价的 PDF，或把 `paper/` 上传 Overleaf 编译
- LLM Agent 循环：需你按上文配好 Key 后自行复跑；本仓库已保留完整
  工作流产物作为过程证据

## 8. 学术诚信提示

- 不要为了"看起来像 ARIS 跑的"而伪造 API 调用记录；本 README 与
  `NARRATIVE_REPORT.md` 都明确区分了「本机执行的确定性实验」与
  「可复跑的 ARIS Agent 配置」。
- 论文双盲匿名：提交前不要在任何公开仓库、README 或 PDF 元数据里写入
  真实姓名、学校或导师信息。
