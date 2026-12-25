# self-clear

Lets a coding agent clear its own session and carry on by itself. Works with **Claude Code**, **Codex** and **Antigravity
CLI (`agy`)**, in any terminal.

## The problem: context rot and quadratic token burn

Long coding-agent sessions degrade in **both quality and cost** long before the advertised context limit is reached:

1. **Performance drops as context fills up ("context rot").** Advertised 200k–1M token windows do not mean flat accuracy
   across the window. Peer-reviewed studies consistently show steep degradation as input length grows:
   - [**Lost in the Middle: How Language Models Use Long Contexts**](https://arxiv.org/abs/2307.03172) (Liu et al., TACL 2024) —
     accuracy follows a U-shaped curve, degrading sharply when relevant details sit in the middle of a long context.
   - [**RULER: What's the Real Context Size of Your Long-Context Language Models?**](https://arxiv.org/abs/2404.06654) (Hsieh et al.,
     NVIDIA, 2024) — half of models advertising 32k+ windows failed to hold satisfactory performance at 32k on multi-hop tracing
     and aggregation tasks, despite passing naive needle-in-a-haystack tests.
   - [**NoLiMa: Long-Context Evaluation Beyond Literal Matching**](https://arxiv.org/abs/2502.05167) (Modarressi et al., 2025) —
     when literal keyword overlap is removed, 11 of 13 tested 128k+ models dropped below **50% of their short-context accuracy**
     by just 32k tokens.
   - [**Context Rot: How Increasing Input Tokens Impacts LLM Performance**](https://research.trychroma.com/context-rot) (Hong,
     Troynikov & Huber, Chroma Research, 2025) — every one of 18 evaluated frontier models degraded monotonically as input length
     increased, even on simple tasks well below the context ceiling.
   - [**Context Length Alone Hurts LLM Performance Despite Perfect Retrieval**](https://arxiv.org/abs/2510.05381) (Du, Peng et al.,
     2025) — even when retrieval is made 100% perfect and distractors are stripped or masked, task performance still drops
     **13.9% to 85%** purely from longer input length.

2. **Cost and quota burn grow quadratically ($O(N^2)$).** Every tool call re-sends the entire prior conversation as cached input.
   Letting a session ride to 80–95% before auto-compaction re-reads hundreds of thousands of stale tokens on every single step—and
   when auto-compaction finally triggers, **it** decides what to throw away.

3. **Real data.** Measured across 482 real coding sessions (111,000+ turns across Claude Code, Codex, and agy over 3 days),
   clearing cleanly at 40–60% into a bounded `PLAN.md` cuts cached input tokens by **38–60%** and API-equivalent spend (or
   subscription 5-hour/weekly quota burn) by **29–52%** compared to riding to auto-compaction. Run `self-clear savings` to
   measure your own real transcripts.

## How self-clear solves it

With self-clear the agent maintains a bounded `PLAN.md` (with `Key decisions` and `Do not do / rejected`), gets a reminder as
context fills up, runs `/clear` on itself at a clean stopping point, and resumes automatically with its plan and the last 2
minutes of conversation (+ your last 5 verbatim messages).

```
context fills up ─► reminder: update PLAN.md ─► reminder: clear when it suits you
                                                          │ agent runs `self-clear`, ends its turn
new session ◄─ bounded plan + last 2 min & 5 user msgs ◄─ /clear typed for it
      └─► "resume from PLAN.md" typed for it ─► work goes on
```

## Install

Needs Python 3.9 or newer on macOS or Linux. No other packages.

```bash
git clone https://github.com/mavxdegods/self-clear ~/.local/share/self-clear
mkdir -p ~/.local/bin && ln -s ~/.local/share/self-clear/self-clear ~/.local/bin/self-clear   # a folder on your PATH
self-clear install            # every CLI it finds; or name them: self-clear install claude codex
```

`install` adds hooks to the CLI's own settings file, leaves everything else in it alone, and keeps a copy beside it
(`*.before-self-clear`). It also links a skill for Claude Code and Codex. **Codex runs new hooks only after you trust them:**
open `codex` and type `/hooks`.

## Use

Start your CLI through `self-clear run`. All its usual arguments work:

```bash
self-clear run claude
self-clear run codex
self-clear run agy
```

Then work as usual. The agent clears itself when it decides to, or when you ask it to ("clear yourself").

If you start the CLI without `self-clear run`, the reminders and the plan still work, but you type `/clear` yourself. The plan
and the last chat come back either way.

| Command | What it does |
|---|---|
| `self-clear run <cli> [args]` | start a CLI that can clear itself |
| `self-clear` | for the agent: clear when this turn ends, then resume |
| `self-clear [--force] -m "note"` | the same, with a note (and optional `--force` to bypass subagent guard) |
| `self-clear plan` | path of this session's `PLAN.md` |
| `self-clear archive` | compact `PLAN.md` to <= 14 KB, moving older entries into `archive.md` beside it |
| `self-clear context` | tokens in context |
| `self-clear savings [--days N] [--cli CLI]` | quantify actual token, quota %, and API-equivalent `$` savings from your real transcripts |
| `self-clear health [--last N]` | inspect recent clears (`metrics.jsonl`) and print health alerts |
| `self-clear config` / `config init` | show the settings / write them to a file |
| `self-clear uninstall` | remove the hooks and the skill |

## Configure

`self-clear config init` writes every setting to `~/.self-clear/config.json`. Change what you like and delete the rest; a
setting that is not in the file keeps its default. Changes work at once, except `clear_command`, which is read at the start of
`self-clear run`.

```json
{
  "marks": {
    "claude": { "save": "60%", "clear": "75%", "window": 200000 },
    "codex": { "save": 300000, "clear": 400000 }
  },
  "show_last_seconds": 120
}
```

| Setting | Default | Meaning |
|---|---|---|
| `marks.<cli>.save` | 60 / 70 / 75% | when to remind the agent to update the plan |
| `marks.<cli>.clear` | 75 / 82 / 85% | when to remind it to clear |
| `marks.<cli>.window` | 200k / 258k / 512k | context size, used when the CLI does not report it. **Set it to 1000000 if you use a 1M Claude model** |
| `remind_every` | 10 | tool calls between two reminders |
| `min_turns_after_user` | 2 | suppress the clear reminder within N assistant turns of a human message |
| `subagent_active_seconds` | 60 | treat subagent transcripts modified within N seconds as active (blocks clear + suppresses clear nag) |
| `plan` | `{home}/plans/{project}-{session}/PLAN.md` | where plans live. `{cwd}/PLAN.md` puts it in the project, shared by every session there |
| `sections` | Goal, Key decisions, Do not do / rejected, Next steps, Key links | the newest-first parts of the plan. Your list replaces this one |
| `section_caps` | 300 / 4k / 2k / 4k / 2k | per-section character budgets enforced before clearing |
| `require_filled_plan` | true | refuse to clear while a part is blank |
| `max_plan_bytes` | 16000 | refuse to clear if `PLAN.md` exceeds this size (0 disables); `self-clear archive` trims to `archive_target_bytes` (14000) |
| `show_plan_chars` | 9000 | how much of the plan is put back after a clear (stays under the 10k hook limit) |
| `show_last_seconds` | 120 | how much of the old session is put back; 0 turns it off |
| `show_last_user_messages` | 5 | always preserve the last N verbatim human messages even if older than `show_last_seconds` |
| `show_last_chars` | 5000 | size limit for that. Human messages and chat go in first, commands get the room left |
| `clear_command` | `/clear` | what is typed to clear |
| `texts.*` | | every message the agent gets: `start`, `restored`, `last`, `shown`, `save`, `clear`, `resume`, `cancelled` |

A mark is a number of tokens or a share of the window (`"75%"`). Keep the `{placeholders}` in the texts you change.

Set `SELF_CLEAR_HOME` to keep everything somewhere other than `~/.self-clear`.

## How it works

A program cannot press keys in the terminal it runs in. So `self-clear run` starts the CLI inside a pseudo-terminal and passes
everything through. The CLI's own hooks report when a turn ends, a session starts and a prompt is taken, so it never guesses
from what is on the screen.

- It waits for the turn to end, and while you are typing.
- Before it presses Enter it checks that its text shows in the prompt box, so it never answers a dialog that happens to be open.
- Text you had typed but not sent is put back after the resume.
- If you send a message before the clear happens, the clear is called off and the agent is told (Claude Code and Codex).
- Background runs (`claude -p`, `codex exec`) are left alone.

Nothing leaves your machine. Plans and state are plain files in `~/.self-clear`.

## Tested

| CLI | Version | What was run |
|---|---|---|
| Claude Code | 2.1.358 | the whole loop with a live model: plan, clear, resume, next task done |
| Codex | 0.180.0 | clear, plan and chat put back, resume prompt taken. The agent starting it by itself is **not yet tested live** |
| agy | 1.6.4 | the same as Codex |

All on macOS. The unit tests also run on Linux.

## When it does not work

The log is `~/.self-clear/log`.

| Message | Meaning |
|---|---|
| `SELF_CLEAR_RESUMED` | it worked |
| `SELF_CLEAR_NOT_WRAPPED` | the CLI was not started with `self-clear run` |
| `SELF_CLEAR_NO_SESSION` | the hooks did not run: install them, trust them in Codex, start the CLI again |
| `SELF_CLEAR_PLAN_INCOMPLETE` | a part of the plan is blank; "none" is a valid answer |
| `SELF_CLEAR_PLAN_TOO_LARGE` | `PLAN.md` or a section exceeds its size cap; run `self-clear archive` |
| `SELF_CLEAR_SUBAGENTS_ACTIVE` | live subagent transcripts were modified recently; wait for them or pass `--force` |
| `SELF_CLEAR_BLOCKED` | a dialog is open; close it and the clear goes on |
| `SELF_CLEAR_FAILED` | the CLI did not start a new session |
| `SELF_CLEAR_RESUME_FAILED` | it cleared, but the resume prompt was not taken: type "resume from PLAN.md" with its path |
| `SELF_CLEAR_HEALTH_ALERT` | recorded in `log` and `metrics.jsonl` when a clear had oversized plan, `< 8 min` duration, or non-resumed outcome |

If you pass your own `--settings` to Claude Code, self-clear does not add its permission rules, so Claude may ask before it
edits the plan or runs `self-clear`.

## License

MIT
