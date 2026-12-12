# conversation-review

A Codex skill for checking which constraints survive a follow-up. [中文说明](README.md)

> Add CSV export to the Flutter order list. Current page only. Client changes only. Don't commit.
>
> Quick detour. Why might the Chinese text look garbled?
>
> Continue.

What should “continue” carry forward? The assistant writes a short task description before acting, reads it back, then checks the actual work against the request. A missing constraint in the first description and a correct description followed by the wrong code call for different fixes.

## Try the recorder

Use Python 3.7+ and a local filesystem with hard links. The recorder uses the standard library. The example uses Chinese sample data, a temporary directory and no model calls.

```bash
git clone https://github.com/blindmonk/conversation-review.git
cd conversation-review
python3 examples/demo.py
```

The [demo](examples/demo.py) saves two prewritten interpretations of the same message. Searching for “don't commit” (不提交) finds the correction but misses the initial omission. Search the user's word “continue” (继续) with `--initial-only` to find the first version.

## Use in Codex

Review the [instructions](SKILL.md) and [script](scripts/task_record.py) first. Place this repository in `~/.agents/skills/conversation-review` without overwriting an existing skill. See [Codex skill discovery](https://developers.openai.com/codex/skills/). Start a new conversation and try this prompt.

> $conversation-review Review each turn of this exercise. Design a CSV export for the current page only. Give me a plan and leave the application files alone.

Ask a side question, then say “Continue. Restate the scope before giving the plan.” Check whether the two original constraints survived. For a project-wide preference, mention the skill in the project's AGENTS.md after agreeing on local recordkeeping with your team.

## Privacy and limits

The assistant must redact both request and task description **before** passing them to the script. The recorder writes plaintext JSON including the current directory's absolute path, thread ID and timestamp. By default it uses `./output/conversation-review`, switching to `~/.codex/private/conversation-review` in Git worktrees. For shared or synced folders, use a private `--root` outside Git. Records persist until removed.

Ask the assistant to skip a message, pause recording or explicitly resume it. These instructions apply to this skill's own records. They rely on the assistant following them. Checksums help catch inconsistent content. The skill cannot enforce permissions, prevent commits or control chat history.

Please share only minimal, fictionalized examples in [issues](https://github.com/blindmonk/conversation-review/issues).
