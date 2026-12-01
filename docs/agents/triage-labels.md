# 任务分流标签

| 标准角色 | 本仓库标签 | 含义 |
|---|---|---|
| `needs-triage` | `needs-triage` | 待评估问题、价值和处理方式 |
| `needs-info` | `needs-info` | 需要补充材料或澄清要求 |
| `ready-for-agent` | `ready-for-agent` | 范围和验收要求明确，可由 AI 实施 |
| `ready-for-human` | `ready-for-human` | 需要人工操作、判断或真实试讲 |
| `wontfix` | `wontfix` | 已决定不处理，原因记录在 issue 中 |

此表是工程技能使用的标签映射。首次执行任务分流时，读取 GitHub 中已有标签，补建缺少的标签后再应用；映射文件本身不代表远程标签已创建。

已有任务采用其他标签名时，保留原有含义，并更新本表的“本仓库标签”列。
