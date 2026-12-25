---
name: self-clear
description: "Clear your own session and resume by yourself from a bounded PLAN.md. Use when your context is getting full, when a task ends and the next one is unrelated, or when the user asks you to clear or save tokens."
---

# Self-clear

You may clear your own session. It only works if your plan stays concise and lets a session with no memory carry on.

1. **Check.** `self-clear context` shows how full your context is. Never clear in the middle of a conversation, while a
   question to the user is open, or while subagents are still running. Also keep large search/command outputs out of
   main context (save big dumps to disk and summarize) to avoid rapid context thrashing.
2. **Save (bounded <= 14 KB).** `self-clear plan` prints the path of your `PLAN.md`. Bring all five newest-first parts up
   to date for a reader who has seen nothing:
   - **Goal** (<= 300 chars): one-line session goal.
   - **Key decisions** (<= 4,000 chars, newest first): what the user decided, in their words.
   - **Do not do / rejected** (<= 2,000 chars): approaches rejected by the user or proven dead ends and why.
   - **Next steps** (<= 4,000 chars): what is done, what is in flight (branch, folder, PID, output file), and the next action.
   - **Key links** (<= 2,000 chars): full paths and URLs.
   Write `"none"` under a part that has nothing. If `PLAN.md` exceeds its size cap (16 KB total or any section cap),
   `self-clear` automatically archives older/superseded entries into `archive.md` right beside `PLAN.md` before clearing
   (or run `self-clear archive` manually anytime) so 100% of `PLAN.md` restores with zero silent truncation.
3. **Clear.** Run `self-clear` as the last command of your turn, then end the turn. `self-clear -m "..."` adds a short note
   to the resume message (it does not replace the plan). `self-clear` refuses with `SELF_CLEAR_SUBAGENTS_ACTIVE` if live
   subagents are running (wait for them, or pass `--force` only if intentional).
4. **Resume.** Your bounded `PLAN.md`, deterministic entity anchors (touched files, ticket/URL refs, SHAs, recent errors),
   and the last 2 minutes of chat + the user's last 5 verbatim messages come back automatically. Read the plan, check what
   was in flight, take the next action, and tell the user in one line that you cleared.
5. **Recall past sessions.** Before re-asking the user or redoing earlier work, run `self-clear recall "<topic>"` to search
   archived plans across sessions (instant local SQLite FTS5 search).

If it answers `SELF_CLEAR_NOT_WRAPPED`, you cannot clear yourself in this session. Ask the user to type `/clear`; the plan
comes back by itself. Use `self-clear health` to inspect recent clear metrics and alerts.
