# conversation-review · 会话复核

**你说「继续」时，Codex 还记得「只改客户端，先别提交」吗？**

这个 Codex Skill 让助手在动手前写下一句可核对的任务说明，和脱敏后的请求一起保存在本地。交付前再看原话、任务说明和实际改动。多轮对话里有过插话、纠正或暂停时，这三份信息尤其有用。

[运行示例](#demo) · [安装与试用](#install) · [查看记录](#lookup) · [隐私与限制](#privacy) · [English](README.en.md)

> 给 Flutter 订单列表加 CSV 导出，只导出当前页，只改客户端，先别提交。
>
> 等一下，先解释中文为什么可能乱码。
>
> 继续。

同一句「继续」，下面两种理解会带来不同的改动范围。

```diff
- 继续给 Flutter 订单列表加 CSV 导出。
+ 继续给 Flutter 订单列表加 CSV 导出。只导出当前页，只改客户端，不提交，保留列表原有行为。
```

如果初版就漏了「当前页」，先查需求理解。如果写对了却导出了所有页，去看导出函数究竟读了哪个集合。如果只测过一页，交付时就别说分页验证通过。

<a id="demo"></a>
## 跑一次本地实验

需要 Git、Python 3.7+ 和支持硬链接的本地文件系统。示例只用 Python 标准库，无需模型或 API Key。先在普通目录试用，不必安装到 Codex。

```bash
git clone https://github.com/blindmonk/conversation-review.git
cd conversation-review
python3 examples/demo.py
```

[示例](examples/demo.py)给第三句预设了一版有遗漏的理解和一版修订，调用真实的 `create`、`read` 和 `list`，在临时目录中核对以下结果后自动清理。它没有调用模型生成这两句话。

| 查询 | 命中 | 原因 |
| --- | ---: | --- |
| `--query 不提交` | 1 | 修订版补回了限制 |
| `--query 不提交 --initial-only` | 0 | 初版漏了限制 |
| `--query 继续 --initial-only` | 1 | 用户原话仍可定位初版 |

**复盘遗漏时，用那一轮的原话找记录。** 只搜被遗漏的词，恰好会跳过最值得看的版本。

<a id="install"></a>
## 安装与试用

先检查 [技能指令](SKILL.md) 和 [记录脚本](scripts/task_record.py)。想让个人 Codex 使用它，可以直接克隆到[用户技能目录](https://developers.openai.com/codex/skills/)。已在上一步试跑的读者也可以把整个 `conversation-review` 文件夹移到此目录，二选一即可。已有同名技能时先比较版本，避免覆盖。

```bash
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/blindmonk/conversation-review.git "$HOME/.agents/skills/conversation-review"
```

在 Codex 的新会话里用 `$` 选择技能。列表没刷新时重启 Codex。建议先用一个没有敏感内容的练习项目，分三次发送下列消息。

1. `$conversation-review 这次对话每轮都复核。给订单列表设计 CSV 导出，只导出当前页。全程只写方案，不改业务文件。`
2. `先插一句，为什么中文可能乱码？`
3. `继续。先复述这轮范围，再给方案。`

看第三轮有没有保留「只导出当前页」和「只给方案」。再请助手「这条别记，读出我说继续时最早的任务说明」。用实际记录检查技能有没有运行。

需要在某个工作区持续启用时，可把下面这段加到该项目的 `AGENTS.md`。共享项目前先和团队确认本地记录约定。

```md
本项目使用 conversation-review。每条用户消息先脱敏、保存并回读任务说明，
交付前对照原话和最新决定。用户要求跳过或暂停时立即按范围执行。
```

<a id="lookup"></a>
## 查看记录

- `source_request` 保存必要的请求内容。`source_kind` 区分逐字摘录、脱敏和摘要。
- `task_spec` 保存助手当时的理解。新消息另存，纠正同一条消息的理解时用 `supersedes` 指向前版。
- `recorded_stage` 区分执行前、剩余工作前和事后补记。复盘时先确认记录阶段。
- 实际改动和测试结论要另外检查。记录不授予权限，也不会拦截 Git 命令。

在原工作目录、同一线程环境下运行下面的命令。普通终端可能没有 `CODEX_THREAD_ID`，此时给 `list` 加上 `--thread` 和已知的线程 ID。曾指定 `--root` 时沿用原值。

```bash
R="$HOME/.agents/skills/conversation-review/scripts/task_record.py"
python3 "$R" list --initial-only --query '继续' --no-preview --limit 5
# 把下面的示例路径替换为上一条输出中对应的 path
python3 "$R" read /absolute/path/to/record.json
```

更多用法见 [查原话和修订记录](references/read-records.md) 与 [复核近期使用效果](references/review-effects.md)。

<a id="privacy"></a>
## 隐私与限制

- **明文存储。** 脚本只负责本地读写、检索和校验。它照原样保存传入内容，还会写入工作目录绝对路径、时间和线程信息。不要提供密钥或个人资料。校验值用于发现内容不一致，不提供加密或签名。
- **存放位置。** 普通目录默认使用 `./output/conversation-review`。检测到 Git 工作树时默认改到 `~/.codex/private/conversation-review`。共享、同步或会被打包的目录请另指定仓外私有 `--root`。更换存放位置仍会记录运行时的工作路径。
- **按需启用。** 脱敏、触发、暂停和复核依赖助手照指令执行。可以说「这条别记」「暂停记录」「恢复记录」。暂停后说「继续做」只继续业务。跳过只约束本技能新增的记录，不控制聊天平台历史。脚本不会自动清理日常记录。
- **使用成本。** 每轮会增加一次本地调用和一些上下文。只做简短问答时可以按需调用。可写目录、脚本执行权限和硬链接支持会影响落盘。

如果这个实验帮你找到了遗漏的约束，欢迎点个 **Star**。要反馈案例，请在 [Issues](https://github.com/blindmonk/conversation-review/issues) 里只写虚构或脱敏的最短对话、预期范围和实际差异，别上传原始记录。
