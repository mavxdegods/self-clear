<h1 align="center">self-clear</h1>

<p align="center">
  <a href="#context-rot-is-real"><strong>Context rot is real.</strong></a> The longer your coding agent runs, the dumber and more expensive it gets.<br>
  <em>Let it clear its own context early, keep what matters, and keep going.</em>
</p>

<p align="center">
  <img src="https://img.shields.io/github/stars/mavxdegods/self-clear?style=flat-square&color=111827&label=stars" alt="Stars">
  <img src="https://img.shields.io/badge/works%20with-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20agy-111827?style=flat-square" alt="Works with Claude Code, Codex, and Antigravity CLI">
  <img src="https://img.shields.io/badge/python-3.9%2B%20%C2%B7%20zero%20deps-111827?style=flat-square" alt="Python 3.9+ zero dependencies">
  <img src="https://img.shields.io/badge/license-MIT-111827?style=flat-square" alt="MIT license">
</p>

<p align="center">
  <img src="assets/self-clear-context-window-sawtooth.png" width="760" alt="self-clear sawtooth context window vs auto-compaction: -60% cached input tokens, -46% Claude Opus 5.6 API-equivalent cost, 1 file with zero dependencies.">
</p>

<p align="center">
  <strong>Autonomous <code>/clear</code> + memory lifecycle for coding agents.</strong><br>
  <strong>-60% cached input tokens &middot; -46% Opus 5.6 API-equivalent spend &middot; 98.8/100 live handoff continuity</strong><br>
  <sub>Measured across 481 real coding sessions (110,485 turns over 3 days) + v1.1 live post-clear audit across Claude Code, Codex, and Antigravity CLI. <a href="#numbers">Methodology &amp; run it on your own logs</a>.</sub>
</p>

---

## What's built in

One zero-dependency Python file covering the full coding-agent context lifecycle:

| Feature | What it does |
|---|---|
| **Autonomous `/clear` + resume** | Hook-driven PTY wrapper for **Claude Code**, **Codex**, and **Antigravity CLI (`agy`)** — clears at your target mark and resumes automatically without screen scraping. |
| **Bounded `PLAN.md` + auto-archive** | 5 newest-first sections (`Goal`, `Key decisions`, `Do not do / rejected`, `Next steps`, `Key links`) capped at 16 KB. Overflow auto-archives losslessly into `archive.md` at **$0 LLM cost**. |
| **Deterministic entity anchors** | Extracts touched file paths, URLs/ticket IDs, commit SHAs, and recent errors directly from the transcript before every clear (zero LLM calls) so exact identifiers never drop. |
| **Last 2 min + last 5 user msgs** | Restores the tail of the previous session alongside your last 5 verbatim messages even if the agent ran tools for minutes after you spoke. |
| **SQLite FTS5 recall + opt-in auto-recall** | Instant BM25 search (`self-clear recall "topic"`) across all past `PLAN.md` and `archive.md` files via stdlib `sqlite3`, plus opt-in `auto_recall_chars` on user prompts (deduped per session). |
| **Real-data `savings` & `estimate`** | Quantify exact tokens, quota %, and Opus 5.6 API-equivalent `$` saved on your real transcripts (`self-clear savings`) or run instant what-if math (`self-clear estimate`). |
| **Cross-CLI takeover & trace** | Switch mid-project between Claude Code, Codex, and `agy` (`self-clear takeover <old-sid>`) adopting the exact same `PLAN.md` + `archive.md` + recall DB, and inspect multi-clear chains via `self-clear trace`. |
| **Safe background-job handling** | Clears are never forced — agents can defer if active jobs would be harmed. When armed, `self-clear` gives a 15s cancelable grace window (`'w'`/`'wait'` to hold), waits for running commands to finish before clearing, preserves queued user messages across `/clear`, delivers resumes via atomic bracketed paste, snapshots standing crons/logs for Turn 1 resume, pauses while you type, never answers open dialogs, blocks on live subagents (`--force` to override), and logs `metrics.jsonl` / `self-clear health`. |

---

## Context rot is real

Advertised 200k–1M token windows do not deliver flat accuracy across the window. Five independent studies show reasoning degrades sharply long before you hit the ceiling:

<p align="center">
  <img src="assets/llm-context-rot-accuracy-benchmark.png" width="760" alt="LLM context rot accuracy benchmark (NoLiMa): top model drops from 99.3% to 69.7% and 11 of 13 frontier 128k+ models drop below 50% accuracy by 32k tokens.">
</p>

- [**Lost in the Middle: How Language Models Use Long Contexts**](https://arxiv.org/abs/2307.03172) *(Liu et al., Stanford / UC Berkeley, TACL 2024)* — accuracy follows a U-shaped curve, dropping sharply whenever critical facts sit in the middle of a long context.
- [**RULER: What's the Real Context Size of Your Long-Context Language Models?**](https://arxiv.org/abs/2404.06654) *(Hsieh et al., NVIDIA, 2024)* — half of tested models advertising 32k+ windows failed to hold satisfactory performance at 32k on multi-hop tracing and aggregation, despite passing needle-in-a-haystack tests.
- [**NoLiMa: Long-Context Evaluation Beyond Literal Matching**](https://arxiv.org/abs/2502.05167) *(Modarressi et al., LMU Munich / Adobe Research, 2025)* — once literal keyword overlap is removed, **11 of 13 models** claiming 128k+ windows dropped below **50% of their short-context accuracy** by just 32k tokens (the top model fell from 99.3% to 69.7%).
- [**Context Rot: How Increasing Input Tokens Impacts LLM Performance**](https://research.trychroma.com/context-rot) *(Hong, Troynikov &amp; Huber, Chroma Research, 2025)* — all **18 evaluated frontier models** degraded monotonically as input length increased, even on simple tasks far below the limit.
- [**Context Length Alone Hurts LLM Performance Despite Perfect Retrieval**](https://arxiv.org/abs/2510.05381) *(Du, Peng et al., 2025)* — even when retrieval is made 100% perfect and irrelevant text is stripped or masked out, downstream task accuracy still drops **13.9% to 85%** purely from longer input length.

### And cost scales quadratically (O(N²))

Every tool call re-sends the entire prior conversation as cached input. Waiting for auto-compaction at 80–95% re-reads hundreds of thousands of stale tokens on every single step—and when auto-compaction finally triggers, **it** decides what gets forgotten.

<p align="center">
  <img src="assets/llm-quadratic-context-cost-scaling.png" width="760" alt="Quadratic LLM token cost scaling across 82,753 real Claude Code turns: $12,365 with no self-clear vs $8,367 at 60% vs $6,704 at 40% (-46% cost, -59.6% cache-read tokens).">
</p>

## Numbers

<p align="center">
  <img src="assets/claude-opus-5-6-self-clear-benchmark.png" width="760" alt="Claude Opus 5.6 API-equivalent benchmark across 377 sessions and 82,753 turns: No self-clear $12,365 (46.6B reads) vs measured logs $10,898 vs self-clear at 60% $8,367 (-32.3%) vs self-clear at 40% $6,704 (-45.8%, 18.8B reads).">
</p>

<p align="center">
  <img src="assets/self-clear-savings-claude-codex-agy.png" width="760" alt="Cross-CLI self-clear savings across 481 real sessions and 110,485 turns: Claude Code -32% to -46%, Codex CLI -31% to -45%, and Antigravity CLI (agy) -29% to -41%.">
</p>

Measured on **481 real production coding sessions (110,485 turns over 3 days)** using published **Claude Opus 5.6** API list rates (`$4/M` input, `$5/M` 5-min cache write, `$0.20/M` cache read, `$20/M` output):

| Policy (Claude Code · 377 sessions · 82,753 turns) | Cache-read tokens | Reduction | Opus 5.6 API-equiv | Saved |
|---|---:|---:|---:|---:|
| **No self-clear** (auto-compact `90% → 20%`) | 46.6B | baseline | $12,365 | — |
| **Measured transcripts** (mixed clearing) | 29.7B | -36.3% | $10,898 | **-11.9%** ($1,467) |
| **Bounded `self-clear` @ 60%** (45k base) | 27.3B | -41.5% | $8,367 | **-32.3%** ($3,999) |
| **Bounded `self-clear` @ 40%** (45k base) | **18.8B** | **-59.6%** | **$6,704** | **-45.8%** ($5,662) |

*(On flat-rate subscriptions like Claude Max, Claude Ultra, ChatGPT, or Gemini Team, the same **32–46%** reduction translates directly into lower 5-hour and weekly quota burn—more work before hitting rate limits.)*

### Estimated monthly savings (Claude Max, Ultra &amp; API)

Based on the measured **`32%–46%`** Claude Opus 5.6 token-burn reduction (`self-clear` at `60%` vs `40%` vs default auto-compact) and published API list rates (`$4/M` input, `$5–$8/M` cache write, `$0.20–$0.40/M` cache read, `$20/M` output):

**1. Flat subscriptions (effective quota unlocked &amp; tier/seat savings)**

Cutting quota burn by `32%–46%` multiplies the turns you get out of the same weekly cap by **`1.47× – 1.85×`** (`1 / (1 - savings)`):

| Plan | Monthly fee | Effective quota unlocked | Same-workload quota used | Direct cash saved when… |
|---|---:|---:|---:|---|
| **Claude Max** | `$100/mo` | **`+$47 – $85/mo`** *(acts like `$147–$185/mo`)* | `$54 – $68` of cap | You avoid upgrading to Ultra (**`$100/mo`**) |
| **Claude Ultra** | `$200/mo` | **`+$94 – $170/mo`** *(acts like `$294–$370/mo`)* | `$108 – $136` of cap | You step down Ultra → Max (**`$100/mo`**) or avoid a 2nd Ultra seat (**`$200/mo`**) |

*(Using a wider `450k / 500k` mark on 1M Claude windows still cuts burn `~33%` vs default `900k` auto-compact → **`1.49×`** more weekly turns / **`+$98/mo`** effective value on Ultra.)*

**2. Extra Usage overage &amp; direct API pay-as-you-go**

Every dollar past your weekly subscription cap (or on direct API billing) saves **`32%–46%`** in cash:

| Monthly Opus 5.6 spend (API or Extra Usage) | Est. monthly cash saved (`32%–46%`) | Est. annual savings |
|---|---:|---:|
| **`$300/mo`** *(solo daily coding)* | **`$96 – $138/mo`** | `$1,150 – $1,650/yr` |
| **`$1,000/mo`** *(full-time heavy Claude Code)* | **`$320 – $460/mo`** | `$3,840 – $5,520/yr` |
| **`$5,000/mo`** *(multi-agent / parallel sessions)* | **`$1,600 – $2,300/mo`** | `$19,200 – $27,600/yr` |

Run `self-clear savings --days 30` on your own transcripts for your exact monthly figure.

### Claude Code head-to-head: native auto-compaction vs `self-clear`

<p align="center">
  <img src="assets/claude-autocompact-vs-self-clear.png" width="760" alt="Claude Code native auto-compact vs self-clear across 959 sessions and 192 compacts: $0.38 vs $0.86 per reset (2.3x cheaper), 66.9k vs 80.4k-160k real post-reset context, 7.5s vs 38.4s pause, 100% resumed.">
</p>

Measured across **959 Claude Code transcripts** (14 days: **192 native auto-compactions** + **193 hidden `source="compact"` API calls** from `subagents/model-calls/calls.jsonl.record` vs **146 `self-clear` resumes**). Comparing identical interactive **Opus 5.6** sessions (`$4/$20`, real `ephemeral_1h` cache write `$8/M`, cache read `$0.40/M`):

| Metric (Interactive Claude Opus 5.6) | Native Auto-Compact (`n=16` recent / `192` all) | `self-clear` (`n=28` recent) | Difference |
|---|---:|---:|---|
| **Hidden summarization API call** | **`$0.28–$0.37`** p50 (`9.2k` out tokens; **`$1.10–$1.47`** on cache miss) | **`$0.00`** *(state already in `PLAN.md`)* | No summarize call |
| **Turn-1 cache rebuild** | **`64.4k`** `cw_1h` p50 (**`$0.50`**; up to `137k` / `$1.12`) | **`44.4k`** `cw_1h` p50 (**`$0.37`**; tight `$0.34–$0.38`) | `-20k` cache write |
| **Total direct cost per reset** | **`$0.86`** p50 *(up to **`$1.82–$2.05`** on cache miss)* | **`~$0.38`** *(`$0.37` T1 + `~$0.01` plan edit)* | **`2.3×` cheaper** |
| **Actual post-reset context** | **`80.4k`** p50 *(up to **`101k–160k`**; metadata reports `21k–28k`)* | **`66.9k`** p50 *(`+3.5k` over blank start, flat forever)* | **`13.5k–93k` leaner** |
| **Wall-clock pause** | **`38.4s`** p50 interactive *(`64.7s` p50 all 192; mid-work freeze)* | **`7–8s`** mechanical *(`109ms` hooks + optional `15s` grace)* | **`5.1×` faster** |
| **Execution reliability** | **`100%`** *(in-process)* | **`25/25` (`100%`)** resumed on try 1 *(`0` killed jobs; `2` auto-holds for active tasks)* | Tied at `100%` |

Three non-obvious findings from inspecting raw Claude compaction telemetry:
1. **Compaction metadata under-reports real landing size by `35k–60k` tokens:** `compactMetadata.postTokens` reports `21k–28k`, but Claude re-attaches recently read files (`<system-reminder>` attachments up to `40k+` chars) + preserved tail + a `~21k`-char summary—so actual next-turn API context is **`80.4k` p50** (spiking to **`160.1k`**).
2. **Prompt-cache misses on compaction spike reset cost to `$1.82–$2.05`:** On 4 of 15 recent interactive compactions, the hidden summarize call missed cache and paid full `$4/M` input across `200k–309k` tokens (`$1.10–$1.47` before the Turn+1 rebuild).
3. **Background `precomputed` compaction cuts visible pause (`0.3–0.5s`) but still burns full tokens:** Sessions with `precomputed: true` still ran `47–68s` Opus summarize calls in the background—including extra speculative calls that cost `~$0.36` each—and landed at `155k–160k` tokens.

**Post-reset cold start (cache rebuild &amp; first 3 turns, Opus 5.6 1h cache):**

Both `/clear` and auto-compaction invalidate the prompt prefix cache after the static system/tools block (`~22k` tokens), so Turn 1 after either reset pays a cold prefill (`cache_creation_input_tokens`). Auto-compaction's cold start is heavier and slower—on top of its summarization pass:

| Cold-start metric (Interactive Claude Opus 5.6) | `self-clear` (`n=28`) | Native Auto-Compact (`n=18`) |
|---|---:|---:|
| **Turn-1 cold prefill (`cache_write`)** | **`44.4k` tokens** (`$0.37`) | **`64.4k` tokens** (`$0.50`, up to `137k` / `$1.12`) |
| **Turn-1 digest latency** | **`4.1s`** p50 (`max 16s`) | **`7.4s`** p50 **on top of `38.4s` compacting** (`~46s` total) |
| **First 3 turns total cost** | **`$0.62`** p50 (`mean $0.65`) | **`$0.79`** p50 **+ `$0.33` summarize call = `$1.12`** (`~1.8×` higher) |
| **Extra `PLAN.md` re-reads (T1–T3)** | **`0 / 28`** sessions *(when within cap)* | N/A *(re-attaches files automatically, adding `+20k` cold prefill)* |

*(On `agy` across `n=163` clears, Turn-1 cold prefill is **`29.4k`** tokens and **`1.0s`** p50 to first planner response.)*

**Calibrated 200-turn Opus 5.6 burn (`+5k tok/turn`, 1h cache):**

| Regime | Resets | Avg Ctx | Cache Read | 1h-Cache API-equiv | vs AC @ 500k | Total Pause |
|---|---:|---:|---:|---:|---:|---:|
| Native auto-compact @ **900k** *(1M default)* | 1 | `431k` | `86.2M` | `$47.01` | `+36.0%` | `38s` |
| Native auto-compact @ **500k** | 2 | `267k` | `53.5M` | `$34.58` | baseline | `77s` |
| **`self-clear` @ 500k** | 2 | `260k` | `51.9M` | **`$33.27`** | **`-3.8%`** | `15s` |
| **`self-clear` @ 450k** | 2 | `235k` | `47.0M` | **`$31.31`** | **`-9.5%`** | `15s` |
| **`self-clear` @ 300k** | 4 | `174k` | `34.9M` | **`$27.10`** | **`-21.6%`** | `30s` |

*(Across all 3 CLIs post-v1.1: **`50/50` (`100%`)** cleared & resumed cleanly with `0` timeouts and `0` resume failures; `4` explicit user `'w'` holds canceled cleanly.)*

### Live v1.1 continuity &amp; reliability (`agy`)

Graded on live post-update production sessions (**4 consecutive v1.1 clears across 2 active Antigravity CLI (`agy`) workflows, 549 turns**) on the same multi-hour engineering task:

| Metric | v1.1 `self-clear` (4 live clears) | Native `512k` auto-compaction (2 compactions) |
|---|---:|---:|
| **Handoff continuity (1–100)** | **`98.8 / 100`** (`100, 95, 100, 100`) | `93.5 / 100` (`91, 96`) |
| **Forgotten-decision corrections** | **0** | 0 *(with bounded `PLAN.md` hook)* |
| **Reset pause** | **`7–13s`** (`2.8–3.3s` hooks) | `50–52s` (**6× slower**) |
| **Post-clear Turn-1 context** | **`27.0k – 34.0k`** (avg `32.1k`) | `30.5k – 31.3k` (climbed faster after CP #1) |
| **Bounded `PLAN.md` size** | **`4.8 – 9.0 KB`** (zero truncation) | `5.8 KB` |
| **Reliability / background safety** | **`4/4` (100%)** resumed on try 1 · **0 killed jobs** *(auto-waited 43s &amp; 4m17s for active runs)* | 2/2 resumed *(preserves in-process tasks)* |

*(Codex post-update continuity audits are being collected next.)*

Run `self-clear savings` on **your own local transcripts** (or `self-clear estimate` for an instant what-if calculation without transcripts—even before installing):

```bash
# Measure your actual last 14 days of Claude Code / Codex / agy logs:
self-clear savings              # or --days 30 / --json

# Instant what-if estimate (no transcripts needed):
self-clear estimate --turns 5000 --cli claude --clear 40

# Try right now without installing:
curl -sL https://raw.githubusercontent.com/mavxdegods/self-clear/main/self-clear | python3 - savings --days 7
```

## How it works

<p align="center">
  <img src="assets/self-clear-pty-hook-architecture.png" width="760" alt="4-step hook-driven PTY self-clear architecture: 01 Monitor live transcript tokens, 02 Bound PLAN.md to 16 KB with archive.md and SQLite FTS5, 03 Safe PTY /clear guarding typing and dialogs, 04 Auto-resume with PLAN.md, last 2 min, 5 user messages, entity anchors, and optional FTS5 recall.">
</p>

A program cannot press keys in the terminal it runs in. `self-clear run` starts your CLI inside a pseudo-terminal and passes everything through. The CLI's own hooks report when a turn ends, a session starts, and a prompt is accepted, so it never guesses from screen text.

- Clears are **never forced** — agents only clear when convenient for both you and the agent (never right after a long report or open question), with a **15s cancelable grace window** (`'w'` or `'wait'` to hold).
- Waits for the turn and any running in-harness background commands (`Claude` / `agy`) to finish before clearing, and snapshots standing crons/logs for Turn 1 resume.
- Pauses while you are actively typing, verifies its typed word appears in the prompt box before pressing Enter (never answers an open dialog), preserves **queued user messages** and unsent drafts across `/clear`, and delivers resumes via **atomic bracketed paste**.
- Names exact truncated or omitted sections in the `PARTIAL PLAN` banner whenever `PLAN.md` exceeds injection caps, so the agent knows immediately whether to read the full file.
- Cancels cleanly if you send a message before the clear fires (Claude Code and Codex).
- Refuses to clear while live subagents are running unless `--force` is passed.
- Deterministically extracts **entity anchors** (touched file paths, ticket/URL refs, commit SHAs, recent errors) before every clear with zero LLM cost—so exact identifiers survive even if omitted from `PLAN.md`.
- Includes zero-dep **SQLite FTS5 recall** (`self-clear recall "topic"`), opt-in **auto-recall** (`auto_recall_chars: 1200`), and **cross-CLI `takeover` / `trace`** so switching CLIs mid-project (e.g. hitting a quota limit) carries the same `PLAN.md` and lineage forward.
- Leaves background runs (`claude -p`, `codex exec`) untouched.
- **Tip for small Turn-1 baselines:** keep your repo's `AGENTS.md` / `CLAUDE.md` lean (`<= 15 KB`, no appended progress diaries) so every clear starts sharp instead of re-reading tens of thousands of tokens on Turn 1.

Nothing leaves your machine. Plans, archives, metrics, and state are plain files in `~/.self-clear`.

## Install

Needs Python 3.9+ on macOS or Linux. Zero external dependencies.

```bash
git clone https://github.com/mavxdegods/self-clear ~/.local/share/self-clear
mkdir -p ~/.local/bin && ln -s ~/.local/share/self-clear/self-clear ~/.local/bin/self-clear
self-clear install            # installs for every CLI found (or: self-clear install claude codex agy)
```

`install` adds hooks to each CLI's own settings file, leaves everything else alone, and saves a backup beside it (`*.before-self-clear`). It also links the skill for Claude Code and Codex. **Codex runs new hooks only after you trust them:** open `codex` and run `/hooks`.

## Use

Start your CLI through `self-clear run` (all normal CLI arguments pass through):

```bash
self-clear run claude
self-clear run codex
self-clear run agy
```

Then work normally. The agent clears itself when context hits the clear mark or when you ask it to (`"clear yourself"`). Without `self-clear run`, reminders and automatic plan/chat restoration still work whenever you type `/clear` yourself.

| Command | What it does |
|---|---|
| `self-clear run <cli> [args]` | start a CLI that can clear itself |
| `self-clear` | for the agent: clear when this turn ends, then resume |
| `self-clear [--force] -m "note"` | same, with a resume note (or `--force` to bypass subagent guard) |
| `self-clear plan` | path of this session's `PLAN.md` |
| `self-clear archive` | compact `PLAN.md` to <= 14 KB, moving older entries into `archive.md` beside it |
| `self-clear recall "query" [--limit N]` | zero-dep SQLite FTS5 search across all past `PLAN.md` and `archive.md` files |
| `self-clear takeover <old-session-id>` | adopt an older session's `PLAN.md` + last turns + anchors across Claude / Codex / `agy` |
| `self-clear trace [session-id] [--depth N]` | trace the multi-clear / cross-CLI lineage chain |
| `self-clear context` | tokens currently in context |
| `self-clear savings [--days N] [--cli CLI]` | quantify real token, quota %, and API-equivalent `$` savings from your transcripts |
| `self-clear estimate [--turns N] [--cli CLI]` | instant what-if savings estimate (works without transcripts or installing) |
| `self-clear health [--last N]` | inspect recent clears (`metrics.jsonl`) and surface health alerts |
| `self-clear config` / `config init` | show settings / write `~/.self-clear/config.json` |
| `self-clear uninstall` | remove hooks and skill |

## Configure

`self-clear config init` writes defaults to `~/.self-clear/config.json`. Keep only what you want to override; changes take effect immediately (except `clear_command`, read when `self-clear run` starts).

```json
{
  "marks": {
    "claude": { "save": "45%", "clear": "50%", "window": 1000000 },
    "codex": { "save": "50%", "clear": "60%", "window": 475000 }
  },
  "show_last_seconds": 120,
  "show_last_user_messages": 5
}
```

| Setting | Default | Meaning |
|---|---|---|
| `marks.<cli>.save` | 60 / 70 / 75% | remind the agent to update `PLAN.md` |
| `marks.<cli>.clear` | 75 / 82 / 85% | remind the agent to clear at the next good stopping point |
| `marks.<cli>.window` | 200k / 258k / 512k | fallback context size (**set `1000000` for 1M Claude models**) |
| `remind_every` | 10 | tool calls between repeated reminders |
| `min_turns_after_user` | 2 | suppress clear reminders within N assistant turns of a human message |
| `subagent_active_seconds` | 60 | block clear + suppress clear reminder while subagent logs are active |
| `plan` | `{home}/plans/{project}-{session}/PLAN.md` | plan path (`{cwd}/PLAN.md` shares per project) |
| `sections` | Goal, Key decisions, Do not do / rejected, Next steps, Key links | newest-first plan sections |
| `section_caps` | 300 / 4k / 2k / 4k / 2k | per-section character budgets enforced before clearing |
| `require_filled_plan` | true | refuse to clear while a section is blank (`"none"` is valid) |
| `auto_archive` | true | automatically archive overflow entries into `archive.md` before clearing when `PLAN.md` exceeds caps (`false` refuses instead) |
| `max_plan_bytes` | 16000 | hard cap on `PLAN.md` before clearing (`archive` trims to `14000`) |
| `max_post_clear_tokens` | 50000 | `self-clear health` alert threshold for post-clear Turn-1 context (`0` disables) |
| `show_plan_chars` | 9000 | characters of `PLAN.md` injected after clear (under 10k hook limit) |
| `show_last_seconds` | 120 | seconds of previous session restored (`0` disables) |
| `show_last_user_messages` | 5 | verbatim human messages always preserved even if older than `show_last_seconds` |
| `show_last_chars` | 5000 | budget for restored chat + commands (human messages prioritized) |
| `show_anchors_chars` | 900 | deterministic entity anchors (files, refs, SHAs, errors) injected after clear (`0` disables) |
| `auto_recall_chars` | 0 | **opt-in** auto-recall: set e.g. `1200` to auto-inject matching `archive.md` / past plan hits on user prompts (deduped per session) |
| `clear_command` | `/clear` | command typed to clear |
| `texts.*` | | customizable hook & resume templates |

Set `SELF_CLEAR_HOME` to store state somewhere other than `~/.self-clear`.

## Tested

| CLI | Version | Verified |
|---|---|---|
| Claude Code | 2.1.358 | full live loop: plan, clear, resume, next task completed |
| Codex | 0.180.0 | clear, plan + chat restoration, resume prompt accepted |
| Antigravity CLI (`agy`) | 1.6.4 | clear, plan + chat restoration, resume prompt accepted |

Tested on macOS and Linux (Python 3.10 & 3.13 in GitHub Actions).

## Troubleshooting

Logs live at `~/.self-clear/log`, metrics at `~/.self-clear/metrics.jsonl`.

| Code | Meaning |
|---|---|
| `SELF_CLEAR_RESUMED` | clear and resume succeeded |
| `SELF_CLEAR_NOT_WRAPPED` | CLI was not started with `self-clear run` |
| `SELF_CLEAR_NO_SESSION` | hooks did not fire (run `self-clear install`, trust in Codex via `/hooks`, restart CLI) |
| `SELF_CLEAR_PLAN_INCOMPLETE` | a section of `PLAN.md` is blank (`"none"` is valid) |
| `SELF_CLEAR_PLAN_TOO_LARGE` | `PLAN.md` or a section exceeds its cap; run `self-clear archive` |
| `SELF_CLEAR_SUBAGENTS_ACTIVE` | live subagents detected; wait for them or pass `--force` |
| `SELF_CLEAR_BLOCKED` | a dialog is open; close it and clearing continues |
| `SELF_CLEAR_FAILED` | CLI did not start a new session |
| `SELF_CLEAR_RESUME_FAILED` | cleared, but resume prompt was not accepted: type `"resume from <path>"` |
| `SELF_CLEAR_HEALTH_ALERT` | logged when a clear had oversized plan, `< 8 min` duration, or non-resumed outcome |

If you pass your own `--settings` to Claude Code, `self-clear` does not override it, so Claude may prompt before editing `PLAN.md` or running `self-clear`.

## License

MIT
