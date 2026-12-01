# 任务跟踪：GitHub Issues

仓库：[Murphy456/requirement_better](https://github.com/Murphy456/requirement_better)。需求规格和实施任务统一记录在本仓库的 [Issues](https://github.com/Murphy456/requirement_better/issues)。

优先使用已连接的 GitHub 工具；命令行已认证时，也可以在仓库目录运行 `gh`。远程地址以 `git remote -v` 为准。

## 操作约定

- 创建规格：一个主题对应一条规格 issue，写清问题、目标、范围和验收要求。
- 拆分任务：每项可独立验收的工作单独建立 issue，并关联原规格、依赖任务和涉及的课程版本。
- 领取任务：先读取正文、标签与评论，确认依赖已经满足，再开始实施。
- 更新进度：将产物路径、提交链接、检查结果和待确认事项写入原 issue。
- 完成任务：验收要求满足后关闭 issue；需要真人试讲的任务保留待验证状态，依据实际记录更新。
- 多行正文：使用结构化工具参数；使用 `gh` 时把正文写入临时文件并传入 `--body-file`。

常用命令：

```bash
gh issue list --state open
gh issue view <number> --comments
gh issue create --title "任务标题" --body-file <body-file>
gh issue edit <number> --add-label "ready-for-agent"
gh issue comment <number> --body-file <body-file>
gh issue close <number>
```

## 工程技能中的任务用语

“发布到任务跟踪器”表示创建 GitHub issue；“读取相关任务”表示读取 issue 正文、标签和评论。标签映射见 [triage-labels.md](triage-labels.md)。

## Pull requests as a triage surface

**PRs as a request surface: no.**

PR 用于审阅已实施的修改；需求与待办以 Issues 为入口。
