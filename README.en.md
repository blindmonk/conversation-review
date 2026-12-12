# conversation-review

**Say it as it comes to you. Let AI put the pieces together.** [中文说明](README.md)

It can be easier to spot one wrong sentence than to write the perfect prompt from scratch. This Codex skill asks the assistant to look back at what you've said, work out what changed and put the current request into words before acting.

## What that looks like

> My sister asked if I can come over for dinner on Saturday. I've got work. Sunday could work.
>
> Oh, only Sunday afternoon.
>
> Help me reply. I don't want her to think I don't want to come.

**The assistant's interpretation**

Draft a warm text to my sister. Make it clear I'd love to come. Explain that I'm working Saturday and ask whether Sunday afternoon works for everyone. Leave the time open until she confirms.

**A possible reply**

> I'd love to come over! I'm working Saturday, though. Would Sunday afternoon work for you all?

Now add “Hold off on Sunday. I need to check my shifts.” The offer of Sunday drops out. The warmth and the reason for missing Saturday still matter.

> I'd love to come over! I'm working Saturday. Can I check my shifts and get back to you with a day?

These are illustrative drafts. You decide whether to send a message. The assistant can still misunderstand or need details only you know.

## Try it in Codex

Review the [skill](SKILL.md) and [local recorder](scripts/task_record.py) first. You'll need Python 3.7+ and a local filesystem that supports hard links. The skill keeps plaintext records. Start with fictional details.

Install in the [user skills directory](https://developers.openai.com/codex/skills/). Check for an existing installation before cloning.

```bash
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/blindmonk/conversation-review.git "$HOME/.agents/skills/conversation-review"
```

In a new Codex chat, select the skill with `$`. Try these messages one at a time.

1. `$conversation-review Help me make sense of my notes as we go. I need to talk about last week. Found the cause of slow search. Haven't fixed it yet.`
2. `It's for a quick team call. I'll check the schedule tomorrow.`
3. `Tell me what you understood, then give me two sentences I can say out loud.`

Did “I'll check the schedule tomorrow” turn into “I'll fix it tomorrow”? That's the kind of difference worth catching.

The assistant normally checks its interpretation itself. To see it first, ask “Say back what you think I mean and wait for me to confirm.” For a standing preference, mention the skill in the project's AGENTS.md after agreeing on local recordkeeping with your team.

## Privacy and limits

The assistant must redact the request and its interpretation before passing them to the recorder. The script writes plaintext JSON including the working directory's absolute path, thread ID and timestamp. It uses `./output/conversation-review` by default and `~/.codex/private/conversation-review` in Git worktrees. In a shared or synced folder, select a private `--root` outside Git. Records persist until removed.

Ask the assistant to skip a message, pause recording or explicitly resume it. These instructions depend on the assistant following them and apply only to this skill's own records. Each recorded message adds a local call. The skill cannot guarantee correct interpretation or control the platform's chat history.

## Under the hood

The assistant interprets the conversation. The Python script saves and retrieves its written understanding. To test local storage and revision history, run `python3 examples/demo.py` from the repository. This [example](examples/demo.py) uses two prewritten Chinese interpretations, temporary files and no model calls.

If this helped you explain something you were struggling to put into words, consider giving the project a star. Please use fictional examples in [issues](https://github.com/blindmonk/conversation-review/issues).
