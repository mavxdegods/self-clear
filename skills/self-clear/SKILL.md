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
   - **Key decisions** (<= 6,000 chars, newest first): what the user decided, in their words. Save settled decisions and
     tables the same turn, and replace superseded bullets in place (mark obsolete ones `[superseded]` instead of leaving
     contradictory old brainstorm bullets). `self-clear archive` never silently evicts active decisions.
   - **Do not do / rejected** (<= 2,000 chars): approaches rejected by the user or proven dead ends and why.
   - **Next steps** (<= 4,000 chars): what is done, what is in flight (branch, folder, PID, output file), and the next action.
   - **Key links** (<= 2,000 chars): full paths and URLs.
   Write `"none"` under a part that has nothing. **NEVER delete, drop, or prune open/pending/low-priority tasks** from
   `Next steps` to stay under the size cap — only archive completed/shipped items (compress open tasks to 1 line if
   needed, never drop them). If `PLAN.md` exceeds its size cap (16 KB total or any section cap), `self-clear`
   automatically archives older/completed entries into `archive.md` right beside `PLAN.md` before clearing (or run
   `self-clear archive` manually anytime) while preserving 100% of open tasks.
3. **Clear (never forced — safe with background jobs).** You always have the option to skip or defer clearing if doing so
   would harm active background jobs, long-running monitors, or critical in-flight work (keep background jobs inside the
   CLI harness rather than detached `nohup`/`setsid`). When you are ready, run `self-clear` as the last command of your
   turn, then end the turn. `self-clear -m "..."` adds a short note to the resume message (it does not replace the plan).
   - **Active background commands:** `self-clear` automatically waits for running commands (`Claude` / `agy`) to finish
     before sending `/clear`, and snapshots any standing crons/logs so the resumed turn can re-arm or re-attach without
     re-running work.
   - **Active subagents:** refuses with `SELF_CLEAR_SUBAGENTS_ACTIVE` while live subagents are running (wait for them, or
     pass `--force` only if intentional).
4. **Resume.** Your bounded `PLAN.md`, deterministic entity anchors (touched files, ticket/URL refs, SHAs, recent errors),
   open background tasks / standing crons, and the last 2 minutes of chat + the user's last 5 verbatim messages come back
   automatically. Read the plan, check what was in flight, take the next action, and tell the user in one line that you cleared.
5. **Recall, takeover & trace.**
   - Search archived plans across sessions (local SQLite FTS5): `self-clear recall "<topic>"`
   - Take over an older session from another CLI (Claude ↔ Codex ↔ agy): `self-clear takeover <old-session-id>`
   - Trace the multi-clear / cross-CLI lineage chain: `self-clear trace [session-id]`

If it answers `SELF_CLEAR_NOT_WRAPPED`, you cannot clear yourself in this session. Ask the user to type `/clear`; the plan
comes back by itself. Use `self-clear health` to inspect recent clear metrics and alerts.
