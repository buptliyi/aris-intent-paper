# 把仓库发布为「可访问的 GitHub 代码链接」

> 创建 Public 仓库需要 GitHub 账号登录，这一步必须由本人完成。
> 其余准备工作（本地仓库、提交、清理敏感文件、推送脚本）都已完成。

## 步骤 1：在 GitHub 创建 Public 空仓库

浏览器打开 <https://github.com/new>：

- Repository name：`aris-intent-paper`
- 选择 **Public**（必须，否则导师打不开）
- **不要**勾选 "Add a README file" / "Add .gitignore" / "Choose a license"
  （本地已有，勾选会造成首次 push 冲突）
- 点 **Create repository**

创建后 GitHub 会显示地址，形如：

```
https://github.com/<你的用户名>/aris-intent-paper.git
```

## 步骤 2：推送（推荐一键）

双击 `D:\ARIS\push.cmd`，粘贴上面那个地址后回车。脚本会自动
`git remote add origin` → `git branch -M main` → `git push -u origin main`。

首次 push 会弹出 GitHub 登录窗口；若账号启用了两步验证，密码处需填
**Personal Access Token (classic, 勾选 repo)** 而不是账号密码
（生成地址：<https://github.com/settings/tokens>）。

也可以手动执行：

```bash
cd /d/ARIS/workspace/aris-intent-paper
git remote add origin https://github.com/<你的用户名>/aris-intent-paper.git
git branch -M main
git push -u origin main
```

SSH 方式：`git@github.com:<你的用户名>/aris-intent-paper.git`。
或安装 GitHub CLI 后：`gh auth login` →
`gh repo create aris-intent-paper --public --source=. --remote=origin --push`。

## 步骤 3：验证「可访问」

1. 用**无痕窗口**打开 `https://github.com/<你的用户名>/aris-intent-paper`，
   能看到 README 说明是 Public（这是"可访问"的判定标准）。
2. 确认 `results/main_results.json`、`paper/main.tex`、
   `submit/IMKB-Intent-CVPR2026.pdf` 都在。
3. 把该链接填入作业提交说明。

## 发布前已做的安全检查

- `.gitignore` 已排除 `.claude/`（ARIS 会话记录，**含完整 ModelScope API Key**）、
  `.s-tmp/`（文献原始数据与 pilot 脚本，会读取 `~/.config/aris/config.json`）
  和 `*.bak-*`；这些文件从未进入 git 历史。
- `git grep --cached` 校验过：暂存/已跟踪文件中**没有**任何 API Key。
- 提交作者统一为 `Anonymous <anonymous@submission.org>`，保持双盲。
- `results/efficiency.json` 保持与论文表格 `results/tables/table_efficiency.tex`
  及 PDF 一致的发布版本；ARIS 重跑带来的机器耗时波动未纳入，避免数字不一致。

## 常见问题

| 现象 | 原因 / 解决 |
|---|---|
| `remote origin already exists` | `git remote set-url origin <新地址>`（push.cmd 会自动先移除旧 origin） |
| `failed to push / non-fast-forward` | 创建仓库时勾选了 README，先 `git pull --rebase origin main` 再 push |
| 登录窗口被取消 / 认证失败 | 用 Personal Access Token 代替密码，见步骤 2 |
| 提示 `Author identity unknown` | 本仓库已设置 `git config user.name "Anonymous"` / `user.email "anonymous@submission.org"` |
| 链接 404 | 仓库是 Private 或用户名拼错；Settings → General → Danger Zone 改为 Public |
| 浏览器显示 `ERR_CONNECTION_TIMED_OUT` / "github.com 响应时间太长" | 多为偶发或直连偏慢。实测 `curl https://github.com/` 与 `git ls-remote` 均可达：先**刷新重试**、换 Firefox 再试，或换网络（如手机热点）。命令行验证：`curl -s -o /dev/null -w "%{http_code}" https://github.com/` 应返回 200；`git ls-remote https://github.com/octocat/Hello-World.git HEAD` 能返回 commit 即说明推送通道正常，问题只在浏览器网页 |
| `git push` 报连接超时 | 可临时给本仓库设代理：`git config --local http.proxy http://127.0.0.1:50339`；不用时 `git config --local --unset http.proxy` |
| `'git' 不是内部或外部命令` | Git 只装在便携版 Git Bash 里、没进 `cmd.exe` 的 PATH；`push.cmd` 已自动把 PortableGit 的 `mingw64\bin`、`usr\bin`、`cmd` 加进 PATH |
| `schannel: failed to receive handshake` / `CONNECT tunnel failed 502` | 自动代理检测不稳定。脚本用 `git -c http.proxy=` 强制直连（实测稳定）；仍失败才考虑上面那条代理设置 |
| `Empty reply from server` / 时好时坏 / `Could not connect to github.com:443` | 网络对 github.com 的 HTTPS 间歇性阻断，非脚本或账号问题。脚本先做最多 10 次连通性探测再 push；仍频繁失败就换网络（手机热点）或稍后重试 |

## 最终应交给导师的两个东西

1. `submit/` 里的论文 PDF（含完整实验结果）
2. `https://github.com/<你的用户名>/aris-intent-paper` —— 可访问链接
