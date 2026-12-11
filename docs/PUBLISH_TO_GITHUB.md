# 把仓库发布为「可访问的 GitHub 代码链接」

> 本机没有安装 `gh` CLI，也未配置 git 用户名/邮箱，因此**无法代替你创建
> 远程公开仓库**。本地仓库已初始化并提交完毕，你只需完成下面 3 步。

## 步骤 1：在 GitHub 创建 Public 空仓库

浏览器打开 <https://github.com/new>：

- Repository name：`aris-intent-paper`
- 选择 **Public**（必须，否则导师打不开）
- **不要**勾选 "Add a README file" / "Add .gitignore" / "Choose a license"
  （本地已有，勾选会造成首次 push 冲突）
- 点 Create repository

创建后 GitHub 会显示一个地址，形如：

```
https://github.com/<你的用户名>/aris-intent-paper.git
```

## 步骤 2：关联并推送

在 Git Bash / 终端中执行（把 `<你的用户名>` 换成实际值）：

```bash
cd "C:/Users/86186/WorkBuddy/2026-12-11-22-57-29/aris-intent-paper"

git remote add origin https://github.com/<你的用户名>/aris-intent-paper.git
git branch -M main
git push -u origin main
```

若使用 SSH：

```bash
git remote add origin git@github.com:<你的用户名>/aris-intent-paper.git
git push -u origin main
```

> 首次 push 会要求登录 GitHub。若启用了两步验证，密码处需填
> **Personal Access Token (classic, 勾选 repo)**，而不是账号密码。
> 生成地址：<https://github.com/settings/tokens>

也可以安装 GitHub CLI 后一键创建：

```bash
gh auth login
gh repo create aris-intent-paper --public --source=. --remote=origin --push
```

## 步骤 3：验证「可访问」

1. 打开 `https://github.com/<你的用户名>/aris-intent-paper`
   —— **退出登录或用无痕窗口**打开，确认能看到 README，说明是 Public。
2. 点开 `results/main_results.json` 和 `paper/main.tex`，确认内容完整。
3. 复制该链接填入作业提交说明。

## 常见问题

| 现象 | 原因 / 解决 |
|---|---|
| `remote origin already exists` | 执行 `git remote set-url origin <新地址>` |
| `failed to push / non-fast-forward` | 创建仓库时勾选了 README，先 `git pull --rebase origin main` 再 push |
| 提示 `Author identity unknown` | 本地提交已用 `-c user.name=... -c user.email=...` 完成；若你以后要再提交，执行 `git config user.name "Anonymous"` / `git config user.email "anonymous@submission.org"` |
| 链接 404 | 仓库是 Private，或地址里的用户名拼错；到 Settings → General → Danger Zone 改为 Public |
| 导师看到真实姓名 | 检查 README、`LICENSE`、git log 作者、PDF 元数据；双盲需全部匿名 |

## 双盲提醒

提交给 CVPR 风格评审时，仓库与 PDF 都不应暴露作者身份。本仓库已统一使用
`Anonymous` / `anonymous@submission.org`；**请不要**在推送前把真实姓名写进
README 或 commit 信息。

## 最终应交给导师的两个东西

1. `submit/` 里的论文 PDF（含完整实验结果）
2. `https://github.com/<你的用户名>/aris-intent-paper` —— 可访问链接
