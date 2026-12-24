---
name: self-clear
description: "Clear your own session and resume by yourself from PLAN.md. Use when your context is getting full, when a task ends and the next one is unrelated, or when the user asks you to clear or save tokens."
---

# Self-clear

You may clear your own session. It only works if your plan lets a session with no memory carry on.

1. **Check.** `self-clear context` shows how full your context is. Never clear in the middle of a conversation or while a
   question to the user is open.
2. **Save.** `self-clear plan` prints the path of your `PLAN.md`. Bring every part up to date, for a reader who has seen nothing:
   the next action, everything in flight with its branch, folder and output file, full paths and URLs, and what the user decided
   or forbade, in their words. Background commands may not report back after a clear, so write down where their result lands.
   Write "none" under a part that has nothing.
3. **Clear.** Run `self-clear` as the last command of your turn, then end the turn. `self-clear -m "..."` adds a short note to
   the resume message. It does not replace the plan.
4. **Resume.** You then get a message naming your `PLAN.md`. Read the file, check what was in flight, take the next action, and
   tell the user in one line that you cleared.

If it answers `SELF_CLEAR_NOT_WRAPPED`, you cannot clear yourself in this session. Ask the user to type `/clear`; the plan comes
back by itself.
