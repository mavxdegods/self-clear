"""Run: pytest -q. Every test has its own home folder; no real settings are touched."""
import importlib.machinery, importlib.util, json, os
from pathlib import Path

import pytest

A, B, C = "aaaa1111-session-a", "bbbb2222-session-b", "cccc3333-session-c"
FILLED = (
    "# PLAN\n\n"
    "## Goal\nship it\n\n"
    "## Key decisions\nno new deps\n\n"
    "## Do not do / rejected\nno monkey-patching\n\n"
    "## Next steps\nrun tests\n\n"
    "## Key links\nnone\n"
)


@pytest.fixture
def sc(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("SELF_CLEAR_HOME", str(tmp_path / "sc"))
    for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "SELF_CLEAR_RUN"):
        monkeypatch.delenv(name, raising=False)
    loader = importlib.machinery.SourceFileLoader("self_clear", str(Path(__file__).resolve().parent.parent / "self-clear"))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("self_clear", loader))
    loader.exec_module(module)
    monkeypatch.setattr(module, "record_path", lambda pid: str(tmp_path / f"sc/state/process/{pid}.json"))
    return module


def payload(sid, transcript="", source="startup"):
    return {"sid": sid, "source": source, "transcript": str(transcript), "cwd": "/work/my app", "cancelled": False}


def start(sc, sid, cli="claude", pid=7, **kw):
    data = payload(sid, **kw)
    return sc.on_start(sc.config(), cli, pid, data), data


def plan_of(sc, pid=7):
    return Path(json.loads(Path(sc.record_path(pid)).read_text())["plan"])


def claude_line(second, role, content, **usage):
    return json.dumps({"type": role, "timestamp": f"2026-01-01T10:{second // 60:02}:{second % 60:02}.123Z",
                       "message": {"content": content, "usage": usage}})


@pytest.mark.parametrize("cli, source", [("claude", "clear"), ("codex", "clear"), ("agy", "")])
def test_the_plan_and_the_chat_come_back_after_a_clear(sc, tmp_path, cli, source):
    log = tmp_path / "old.jsonl"
    log.write_text("\n".join([
        claude_line(0, "user", "EARLIER ORDER"),
        claude_line(5, "assistant", "TOO OLD REPLY"),
        claude_line(200, "user", "ASKED"),
        claude_line(210, "assistant", "ANSWERED"),
    ]))
    start(sc, A, cli, transcript=log)
    plan = plan_of(sc)
    plan.write_text(FILLED)
    text, data = start(sc, B, cli, source=source)
    assert plan_of(sc) == plan and "ship it" in text and "no new deps" in text and "no monkey-patching" in text
    assert text.index("EARLIER ORDER") < text.index("ASKED") < text.index("ANSWERED")
    assert "TOO OLD REPLY" not in text and "ASKED" in data["show"]


def test_a_new_process_gets_a_new_plan_and_a_resumed_session_its_old_one(sc):
    start(sc, A, pid=7), start(sc, B, pid=8)
    assert plan_of(sc, 7) != plan_of(sc, 8)
    start(sc, A, pid=9, source="resume")
    assert plan_of(sc, 9) == plan_of(sc, 7)


def test_another_session_in_the_same_process_is_left_alone(sc):
    start(sc, A)
    assert sc.on_tool(sc.config(), "claude", 7, payload(C)) is None
    assert json.loads(Path(sc.record_path(7)).read_text())["sid"] == A


def test_chat_is_kept_before_commands(sc, tmp_path):
    log = tmp_path / "t.jsonl"
    noise = claude_line(20, "user", [{"type": "tool_result", "content": "x" * 5000}])
    log.write_text("\n".join([claude_line(10, "user", "ASKED"), *[noise] * 60, claude_line(30, "assistant", "ANSWERED")]))
    everything, chat = sc.last_words(sc.config(), str(log))
    assert "ASKED" in everything and "result:" in everything and len(everything) < 6000
    assert chat == "user: ASKED\nagent: ANSWERED"


@pytest.mark.parametrize("line, expected", [
    ({"type": "assistant", "message": {"usage": {"input_tokens": 5, "cache_read_input_tokens": 90, "output_tokens": 5}}}, (100, 0)),
    ({"type": "event_msg", "payload": {"type": "token_count", "info": {"last_token_usage": {"total_tokens": 100}, "model_context_window": 400}}}, (100, 400)),
    ({"step_index": 1, "type": "PLANNER_RESPONSE", "input_tokens": 60, "cache_read_tokens": 30, "output_tokens": 10}, (100, 0)),
    ({"step_index": 2, "type": "CHECKPOINT", "input_tokens": 900}, (0, 0)),
])
def test_context_is_read_from_each_cli(sc, tmp_path, line, expected):
    log = tmp_path / "t.jsonl"
    log.write_text(json.dumps(line) + "\n{broken\n")
    assert sc.context(str(log)) == expected


def test_reminders_save_first_then_clear_and_not_too_often(sc, tmp_path):
    log = tmp_path / "t.jsonl"
    start(sc, A, transcript=log)

    def at(tokens):
        log.write_text(claude_line(1, "assistant", "x", input_tokens=tokens))
        return sc.on_tool(sc.config(), "claude", 7, payload(A, log)) or ""
    assert at(10_000) == ""
    first = at(125_000)
    assert first.startswith("PLAN REMINDER") and "still blank: Goal" in first
    assert [bool(at(126_000)) for _ in range(5)] == [False] * 4 + [True]
    plan_of(sc).write_text(FILLED), os.utime(plan_of(sc), (4e9, 4e9))
    assert not any(at(130_000) for _ in range(15))
    assert at(160_000).startswith("CONTEXT REMINDER") and at(161_000) == ""


def test_config_changes_marks_texts_and_sections_and_names_mistakes(sc):
    sc.write(sc.CONFIG, json.dumps({"marks": {"claude": {"clear": 5}}, "texts": {"start": "HI {plan}"}, "sections": {"Todo": "x"}}))
    cfg = sc.config()
    assert cfg["marks"]["claude"] == {"save": "60%", "clear": 5, "window": 200_000} and list(cfg["sections"]) == ["Todo"]
    assert start(sc, A)[0].startswith("HI /")
    sc.write(sc.CONFIG, '{"remind_evry": 3}')
    with pytest.raises(sc.Refused, match="remind_evry"):
        sc.config()


def test_clear_refuses_a_blank_plan_and_an_unwrapped_session(sc, monkeypatch):
    start(sc, A)
    monkeypatch.setattr(sc, "cli_process", lambda: ("claude", 7, True))
    with pytest.raises(sc.Refused, match="PLAN_INCOMPLETE.*Goal, Key decisions"):
        sc.clear("")
    plan_of(sc).write_text(FILLED)
    with pytest.raises(sc.Refused, match="NOT_WRAPPED"):
        sc.clear("")


def test_plan_size_cap_and_archive_compacts_to_archive_md(sc, tmp_path, monkeypatch, capsys):
    start(sc, A)
    monkeypatch.setattr(sc, "cli_process", lambda: ("claude", 7, True))
    monkeypatch.setattr(sc, "tell_runner", lambda pid, event: str(tmp_path))
    plan = plan_of(sc)
    big_dec = "\n".join(
        f"- {'[superseded] ' if i >= 5 else ''}decision {i}: " + ("x" * 120) for i in range(60)
    )
    extra = "\n## Old Dump\n" + ("legacy line\n" * 1500)
    oversized_body = (
        f"# PLAN\n\n## Goal\n{'g' * 350}\n\n## Key decisions\n{big_dec}\n\n"
        "## Do not do / rejected\n- no dead ends\n\n## Next steps\n- ship\n\n## Key links\nnone\n" + extra
    )
    plan.write_text(oversized_body)

    # With auto_archive=false, clear refuses with SELF_CLEAR_PLAN_TOO_LARGE
    sc.write(sc.CONFIG, json.dumps({"auto_archive": False}))
    with pytest.raises(sc.Refused, match="PLAN_TOO_LARGE.*archive"):
        sc.clear("")

    # With default auto_archive=true, clear automatically archives overflow to archive.md and proceeds
    sc.write(sc.CONFIG, json.dumps({"auto_archive": True}))
    sc.clear("")
    out = capsys.readouterr().out
    assert "SELF_CLEAR_AUTO_ARCHIVED" in out and "SELF_CLEAR_ARMED" in out
    arch = plan.parent / "archive.md"
    assert len(plan.read_bytes()) <= 14_000 and arch.is_file() and "Old Dump" in arch.read_text()
    assert "- decision 0:" in plan.read_text()
    assert sc.oversized(sc.config(), str(plan)) == []


def test_subagent_guard_and_recent_user_turn_suppression(sc, tmp_path, monkeypatch):
    log = tmp_path / f"{A}.jsonl"
    log.write_text(claude_line(1, "assistant", "x", input_tokens=160_000))
    start(sc, A, transcript=log)
    plan_of(sc).write_text(FILLED)
    monkeypatch.setattr(sc, "cli_process", lambda: ("claude", 7, True))
    monkeypatch.setattr(sc, "tell_runner", lambda pid, event: str(tmp_path))

    # Active subagent transcript (<60s old) blocks clear (unless --force) AND suppresses clear reminder
    sub = tmp_path / A / "subagents/worker-1.jsonl"
    sub.parent.mkdir(parents=True)
    sub.write_text("{}\n")
    with pytest.raises(sc.Refused, match="SUBAGENTS_ACTIVE"):
        sc.clear("")
    assert sc.on_tool(sc.config(), "claude", 7, payload(A, log)) is None
    sc.clear("ok", force=True)
    assert (tmp_path / "request").is_file()
    sub.unlink()

    # Opt-in min_turns_after_user=2 suppresses clear reminder within <2 assistant turns; >=2 turns triggers it
    sc.write(sc.CONFIG, json.dumps({"min_turns_after_user": 2}))
    log.write_text("\n".join([claude_line(10, "user", "keep working"), claude_line(15, "assistant", "ok", input_tokens=160_000)]))
    assert sc.on_tool(sc.config(), "claude", 7, payload(A, log)) is None
    log.write_text("\n".join([
        claude_line(10, "user", "keep working"),
        claude_line(15, "assistant", "step 1", input_tokens=155_000),
        claude_line(20, "assistant", "step 2", input_tokens=160_000),
    ]))
    assert (sc.on_tool(sc.config(), "claude", 7, payload(A, log)) or "").startswith("CONTEXT REMINDER")


def test_metrics_and_health_check(sc, tmp_path):
    plan = tmp_path / "PLAN.md"
    plan.write_text("x" * 17_000)
    log = tmp_path / "t.jsonl"
    log.write_text("\n".join([claude_line(0, "assistant", "a", input_tokens=30_000), claude_line(120, "assistant", "b", input_tokens=160_000)]))
    alerts = sc.record_metric(sc.config(), "claude", A, B, str(plan), str(log), "SELF_CLEAR_FAILED")
    assert any("plan_bytes=" in a for a in alerts) and any("duration_min=" in a for a in alerts) and any("outcome=" in a for a in alerts)
    assert sc.show_health([]) == 1
    Path(sc.ROOT, "metrics.jsonl").unlink()
    plan.write_text(FILLED)
    log.write_text("\n".join([claude_line(0, "assistant", "a", input_tokens=30_000), claude_line(900, "assistant", "b", input_tokens=160_000)]))
    assert sc.record_metric(sc.config(), "claude", A, B, str(plan), str(log), "SELF_CLEAR_RESUMED") == []
    assert sc.show_health([]) == 0


def test_savings_computes_real_transcript_metrics_across_clis(sc, tmp_path, capsys):
    # Create synthetic transcripts for claude and agy inside isolated HOME
    claude_log = tmp_path / ".claude/projects/demo/s1.jsonl"
    claude_log.parent.mkdir(parents=True)
    claude_log.write_text("\n".join(
        json.dumps({"type": "assistant", "message": {"usage": {
            "input_tokens": 50, "cache_creation_input_tokens": 2000,
            "cache_read_input_tokens": 40_000 + i * 5_000, "output_tokens": 500,
        }}}) for i in range(40)
    ))
    agy_log = tmp_path / ".gemini/antigravity-cli/brain/a1/.system_generated/logs/transcript.jsonl"
    agy_log.parent.mkdir(parents=True)
    agy_log.write_text("\n".join(
        json.dumps({"step_index": i, "type": "PLANNER_RESPONSE",
                    "input_tokens": 1000, "cache_read_tokens": 30_000 + i * 4_000, "output_tokens": 400})
        for i in range(20)
    ))
    assert sc.show_savings(["--days", "30", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert set(out["clis"]) == {"claude", "agy"}
    assert out["clis"]["claude"]["turns"] == 40 and out["clis"]["agy"]["turns"] == 20
    assert out["clis"]["claude"]["projected_clear_40pct"]["saved_pct"] > 0
    assert sc.show_savings(["--days", "30", "--cli", "claude"]) == 0
    txt = capsys.readouterr().out
    assert "[claude]" in txt and "Projected self-clear @ 40%" in txt


def test_estimate_savings_works_without_transcripts(sc, capsys):
    res = sc.estimate_savings(turns=5000, cli="claude", clear_pct=40)
    assert res["saved_pct"] > 30 and res["saved_cache_read_pct"] > 45 and res["saved_usd"] > 0
    assert sc.show_estimate(["--turns", "5000", "--cli", "claude", "--clear", "40%"]) == 0
    txt = capsys.readouterr().out
    assert "Estimated savings:" in txt and "Opus 5.6" in txt
    assert sc.show_estimate(["--turns", "2000", "--cli", "codex", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["cli"] == "codex"


def test_deterministic_entity_anchors_injected_on_clear(sc, tmp_path):
    log = tmp_path / "old.jsonl"
    log.write_text("\n".join([
        json.dumps({"type": "assistant", "timestamp": "2026-01-01T10:03:00Z", "message": {"content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "/repo/src/auth.py"}},
            {"type": "text", "text": "Fixed ABC-42 at commit deadbeef1 (see https://example.com/pr/9)"},
        ]}}),
        json.dumps({"type": "user", "timestamp": "2026-01-01T10:03:05Z", "message": {"content": [
            {"type": "tool_result", "content": "FAILED tests/test_auth.py::test_login\nAssertionError: token expired"},
        ]}}),
    ]))
    start(sc, A, "claude", transcript=log)
    plan_of(sc).write_text(FILLED)
    text, _ = start(sc, B, "claude", source="clear")
    assert "Auto-captured anchors" in text
    for expected in ("/repo/src/auth.py", "ABC-42", "sha:deadbeef1", "https://example.com/pr/9", "AssertionError: token expired"):
        assert expected in text


def test_recall_searches_plans_and_archives_with_sqlite_fts5(sc, capsys):
    start(sc, A)
    plan = plan_of(sc)
    plan.write_text(FILLED.replace("no new deps", "use postgres advisory locks for billing"))
    arch = plan.parent / "archive.md"
    arch.write_text("# Archived\n\n## Archived 2026-01-01\n- Rejected Redis lock because of failover race\n")

    hits = sc.recall_search("advisory locks")
    assert len(hits) == 1 and hits[0]["path"] == str(plan) and "Key decisions" in hits[0]["heading"]
    arch_hits = sc.recall_search("failover race")
    assert len(arch_hits) == 1 and arch_hits[0]["path"] == str(arch)

    assert sc.show_recall(["failover", "race", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert len(out["hits"]) == 1 and "failover" in out["hits"][0]["snippet"].lower()


def test_opt_in_auto_recall_on_prompt_is_off_by_default_and_deduped_when_on(sc):
    start(sc, A)
    plan = plan_of(sc)
    plan.write_text(FILLED.replace("no new deps", "active session advisory locks"))
    (plan.parent / "archive.md").write_text("# Archived\n\n## Archived 2026-01-01\n- Rejected Redis lock because of failover race\n")

    # Off by default (auto_recall_chars == 0)
    p = {**payload(A), "prompt": "why did we reject redis failover race earlier?"}
    assert sc.on_prompt(sc.config(), "claude", 7, p) is None

    # Turn on opt-in auto_recall_chars
    sc.write(sc.CONFIG, json.dumps({"auto_recall_chars": 1200}))
    cfg = sc.config()
    # Short chatter is skipped
    assert sc.on_prompt(cfg, "claude", 7, {**payload(A), "prompt": "ok do it"}) is None
    # Matching archived memory is injected once, then deduplicated on repeat
    first = sc.on_prompt(cfg, "claude", 7, p)
    assert first and "auto-recall" in first and "failover" in first.lower()
    assert sc.on_prompt(cfg, "claude", 7, p) is None
    # Current session's own PLAN.md is never duplicated by auto-recall
    assert sc.on_prompt(cfg, "claude", 7, {**payload(A), "prompt": "tell me about active session advisory locks"}) is None


def test_clear_leaves_one_line_for_the_runner_and_a_user_message_calls_it_off(sc, tmp_path, monkeypatch):
    start(sc, A)
    plan_of(sc).write_text(FILLED)
    monkeypatch.setattr(sc, "cli_process", lambda: ("claude", 7, True))
    monkeypatch.setattr(sc, "tell_runner", lambda pid, event: str(tmp_path))
    sc.clear("check\nCI")
    request = tmp_path / "request"
    assert "\n" not in request.read_text() and "check CI" in request.read_text()
    assert "called off" in sc.on_prompt(sc.config(), "claude", 7, payload(A)) and not request.exists()


@pytest.mark.parametrize("cli", ["claude", "codex", "agy"])
def test_install_keeps_other_hooks_and_uninstall_restores_the_file(sc, cli):
    path = Path(sc.hooks_file(cli))
    path.parent.mkdir(parents=True)
    mine = {"mine": {"Stop": []}} if cli == "agy" else {"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}]}}
    path.write_text(json.dumps(mine))
    for _ in range(2):  # twice changes nothing more
        sc.install([cli], True)
    assert sc.installed(cli) and path.read_text().count("hook stop") == 1 and "mine" in path.read_text()
    sc.install([cli], False)
    assert json.loads(path.read_text()) == mine and not sc.installed(cli)


class TestRunner:
    @pytest.fixture
    def runner(self, sc, tmp_path, monkeypatch):
        self.now, self.sent = 1000.0, b""
        monkeypatch.setattr(sc.time, "time", lambda: self.now)
        self.dialog = False

        def write(fd, data):
            self.sent += data
            if not self.dialog:
                self.r.saw(data)  # the prompt box shows what is typed
            return len(data)
        monkeypatch.setattr(sc.os, "write", write)
        run = tmp_path / "123"
        run.mkdir()
        os.makedirs(sc.ROOT, exist_ok=True)
        runner = sc.Runner("claude", 99, str(run), "/clear")
        self.run, self.r = run, runner
        self.event(f"start {A}")
        return runner

    def event(self, text):
        with open(self.run / "events", "a") as f:
            f.write(text + "\n")
        self.r.step()

    def wait(self, seconds):
        for _ in range(int(seconds * 10)):
            self.now += 0.1
            self.r.step()

    def ask(self):
        (self.run / "request").write_text("resume from PLAN")

    def test_the_whole_loop_puts_an_unsent_draft_back(self, runner):
        self.ask()
        self.wait(5)
        assert self.sent == b""  # the turn has not ended
        runner.from_person(b"dra")
        runner.from_person(b"ft")
        self.sent = b""
        self.event("stop")
        self.wait(17)
        assert b"/clear" in self.sent and self.sent.endswith(b"\r")
        runner.from_person(b"!")  # typed while it clears
        self.event(f"start {B}")
        self.wait(3)
        assert b"resume from PLAN" in self.sent
        self.event("prompt")
        self.wait(2)
        assert self.sent.endswith(b"draft!") and runner.state == "idle"

    def test_it_waits_for_a_person_who_is_typing(self, runner):
        self.ask()
        self.event("stop")
        for _ in range(10):
            runner.from_person(b"x")
            self.wait(1)
        assert b"/clear" not in self.sent

    def test_an_open_dialog_is_never_answered(self, runner, sc):
        self.ask()
        self.dialog = True
        self.event("stop")
        self.wait(20)
        assert b"/clear" in self.sent and b"\r" not in self.sent
        self.sent = b""
        runner.from_person(b"2")  # the person can answer it
        assert self.sent == b"2"
        self.dialog = False
        self.wait(10)
        assert self.sent.endswith(b"/clear\r")
        assert Path(sc.ROOT, "log").read_text().count("BLOCKED") == 1

    def test_a_clear_that_does_not_happen_is_tried_again_then_given_up(self, runner, sc):
        self.ask()
        self.event("stop")
        self.wait(80)
        assert self.sent.count(b"/clear") == 3 and runner.state == "idle"
        assert "SELF_CLEAR_FAILED" in Path(sc.ROOT, "log").read_text() and b"resume" not in self.sent

    def test_it_waits_for_running_background_tasks_before_clearing(self, runner, sc, tmp_path):
        tx = tmp_path / "agy-tx.jsonl"
        log1 = tmp_path / "task-10.log"
        log1.write_text("pytest running...\n")
        tx.write_text(json.dumps({
            "step_index": 10,
            "content": f"Tool is running as a background task with task id: {A}/task-10\nTask logs are available at: file://{log1}",
        }) + "\n")
        plan = tmp_path / "PLAN.md"
        plan.write_text("## Goal\nShip it\n")
        (self.run / "meta.json").write_text(json.dumps({"plan": str(plan), "transcript": str(tx), "force": False}))
        self.ask()
        self.event("stop")
        self.wait(18)
        assert b"/clear" not in self.sent
        assert "SELF_CLEAR_WAITING_TASKS" in Path(sc.ROOT, "log").read_text()
        # Once the task finishes, the next check proceeds cleanly to /clear
        with tx.open("a") as f:
            f.write(json.dumps({"step_index": 12, "content": f'Task id "{A}/task-10" finished with result: ok'}) + "\n")
        self.wait(8)
        assert b"/clear" in self.sent and self.sent.endswith(b"\r")

    def test_grace_window_holds_for_15s_and_cancels_on_w_or_wait(self, runner, sc):
        self.ask()
        self.event("stop")
        self.wait(10)
        assert b"/clear" not in self.sent
        runner.from_person(b"w")
        self.wait(1)
        assert b"/clear" not in self.sent and runner.state == "idle"
        assert "SELF_CLEAR_CANCELLED" in Path(sc.ROOT, "log").read_text()


def test_open_background_tasks_snapshot_and_on_start_resume(sc, tmp_path):
    tx = tmp_path / "tx.jsonl"
    log1 = tmp_path / "task-1.log"
    log1.write_text("running\n")
    tx.write_text("\n".join([
        json.dumps({"content": f"Tool is running as a background task with task id: {A}/task-1\nTask logs are available at: file://{log1}"}),
        json.dumps({"content": f"Tool is running as a background task with task id: {A}/task-2\nTask Description: Timer: 5m, Prompt: ping"}),
        json.dumps({"content": f'{{"taskId": "{A}/task-3", "toolName": "schedule", "description": "Cron: */30 * * * *, Prompt: monitor CI"}}'}),
    ]) + "\n")
    info = sc.open_background_tasks(str(tx))
    assert [r["id"] for r in info["running"]] == [f"{A}/task-1"]
    assert [s["id"] for s in info["schedules"]] == [f"{A}/task-3"]
    plan = tmp_path / "PLAN.md"
    plan.write_text("## Goal\nKeep CI green\n")
    snap = sc.save_task_snapshot(str(plan), str(tx))
    assert snap and Path(snap).is_file()
    restored = sc.consume_task_snapshot(str(plan))
    assert "standing cron" in restored and "monitor CI" in restored and "task-1" in restored
    assert not Path(snap).exists()


def test_cross_cli_takeover_and_trace(sc, tmp_path, capsys, monkeypatch):
    old_tx = tmp_path / "old-claude.jsonl"
    old_tx.write_text("\n".join([
        json.dumps({"type": "user", "timestamp": "2026-12-25T08:00:00Z", "message": {"content": "Keep API contract strict"}}),
        json.dumps({"type": "assistant", "timestamp": "2026-12-25T08:01:00Z", "message": {"usage": {"input_tokens": 50000, "output_tokens": 200}, "content": [{"type": "text", "text": "Updated src/api/handler.py"}]}}),
    ]) + "\n")
    plan = tmp_path / "shared" / "PLAN.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("## Goal\nShip strict contract\n\n## Key decisions\n- Keep API contract strict\n")
    sc.record_lineage(A, cli="claude", plan=str(plan), transcript=str(old_tx))

    # Simulate an active codex session taking over from claude session A
    cur_tx = tmp_path / "cur-codex.jsonl"
    cur_tx.write_text(json.dumps({"type": "event_msg", "payload": {"type": "token_count", "info": {"last_token_usage": {"input_tokens": 12000, "output_tokens": 100}}}}) + "\n")
    monkeypatch.setattr(sc, "current", lambda: {"cli": "codex", "pid": 99999, "sid": B, "plan": str(tmp_path / "other.md"), "transcript": str(cur_tx)})

    assert sc.do_takeover([A[:8]]) == 0
    out = capsys.readouterr().out
    assert "TAKEOVER_LINKED" in out and "Ship strict contract" in out and "Keep API contract strict" in out
    assert sc.read_json(sc.record_path(99999))["plan"] == str(plan)

    assert sc.do_trace([B[:8]]) == 0
    tr = capsys.readouterr().out
    assert f"#0 [claude] {A[:8]}" in tr and f"#1 [codex] {B[:8]}" in tr and "<-- target" in tr


def test_health_tracks_and_alerts_on_post_clear_t1_over_50k(sc, tmp_path, capsys):
    old_tx = tmp_path / "old.jsonl"
    old_tx.write_text("\n".join([
        json.dumps({"type": "assistant", "timestamp": "2026-12-25T08:00:00Z", "message": {"usage": {"input_tokens": 30000, "output_tokens": 100}}}),
        json.dumps({"type": "assistant", "timestamp": "2026-12-25T08:20:00Z", "message": {"usage": {"input_tokens": 250000, "output_tokens": 100}}}),
    ]) + "\n")
    new_tx = tmp_path / "new.jsonl"
    new_tx.write_text(json.dumps({
        "type": "assistant", "timestamp": "2026-12-25T08:21:00Z",
        "message": {"usage": {"input_tokens": 62000, "output_tokens": 100}},
    }) + "\n")
    plan = tmp_path / "PLAN.md"
    plan.write_text("## Goal\nok\n")
    # Record metric BEFORE new session finishes Turn 1, then register new_tx in lineage and verify `health` backfills & alerts!
    alerts = sc.record_metric(sc.config(), "claude", A, B, str(plan), str(old_tx), "SELF_CLEAR_RESUMED")
    assert alerts == []
    sc.record_lineage(B, parent_sid=A, cli="claude", plan=str(plan), transcript=str(new_tx))
    rc = sc.show_health([])
    out = capsys.readouterr().out
    assert rc == 1 and "post_clear_t1=62100>50000" in out and "post-clear T1 avg=62,100" in out


def test_archive_never_evicts_open_tasks_and_ignores_ancestor_task_ids(sc, tmp_path):
    plan = tmp_path / "PLAN.md"
    done_lines = "\n".join(f"- [x] finished item {i} {'z' * 160}" for i in range(30))
    open_lines = "- [ ] low-priority polish task\n- [ ] wait on CI build\n- [ ] fix edge case"
    big_links = "\n".join(f"- https://example.com/{'y' * 160}/{i}" for i in range(35))
    plan.write_text(
        "# PLAN\n\n"
        "## Goal\nKeep open tasks safe\n\n"
        "## Key decisions\n- Never prune active tasks\n\n"
        "## Do not do / rejected\n- none\n\n"
        f"## Next steps\n{done_lines}\n{open_lines}\n\n"
        f"## Key links\n{big_links}\n"
    )
    sc.archive_plan(sc.config(), str(plan))
    kept = plan.read_text()
    arch = (tmp_path / "archive.md").read_text()
    for must_keep in ("low-priority polish task", "wait on CI build", "fix edge case"):
        assert must_keep in kept and must_keep not in arch
    assert "finished item 29" in arch

    # Ancestor task ID quoted in an agy session transcript must not count as running for the child session
    brain_dir = tmp_path / "brain" / B / ".system_generated" / "logs"
    brain_dir.mkdir(parents=True)
    tx = brain_dir / "transcript.jsonl"
    tx.write_text(json.dumps({
        "step_index": 0, "type": "SYSTEM_MESSAGE",
        "content": f"Tool is running as a background task with task id: {A}/task-999",
    }) + "\n")
    assert sc.open_background_tasks(str(tx))["running"] == []


def test_archive_never_evicts_active_decisions(sc, tmp_path):
    plan = tmp_path / "PLAN.md"
    sup = "\n".join(f"- [superseded] old idea {i} {'z' * 240}" for i in range(32))
    active = "- 2026-12-25 user: remove tasks tab completely"
    plan.write_text(
        "# PLAN\n\n"
        "## Goal\nKeep decisions safe\n\n"
        f"## Key decisions\n{sup}\n{active}\n\n"
        "## Do not do / rejected\n- none\n\n"
        "## Next steps\n- [ ] ship it\n\n"
        "## Key links\n- none\n"
    )
    sc.archive_plan(sc.config(), str(plan))
    kept = plan.read_text()
    arch = (tmp_path / "archive.md").read_text()
    assert "remove tasks tab completely" in kept and "remove tasks tab completely" not in arch
    assert "old idea 31" in arch


def test_clear_reminder_no_chatty_turn_blackout_and_time_re_remind(sc, tmp_path):
    """Advisory clear reminders must not black out on new human turns and must re-remind after remind_interval_seconds."""
    cfg = sc.config()
    assert cfg["min_turns_after_user"] == 0 and cfg["remind_every"] == 5 and cfg["remind_interval_seconds"] == 120
    tr = tmp_path / "sess.jsonl"
    tr.write_text(
        json.dumps({"type": "user", "message": {"role": "user", "content": "next step"}}) + "\n"
        + json.dumps({"type": "assistant", "message": {"usage": {"input_tokens": 160_000, "output_tokens": 200}}}) + "\n"
    )
    plan = tmp_path / "PLAN.md"
    plan.write_text(FILLED)
    sid = "sess-chatty-1"
    sc.write(sc.record_path(99901), json.dumps({"sid": sid, "plan": str(plan), "cwd": str(tmp_path), "cli": "claude"}))
    p = {"sid": sid, "transcript": str(tr), "cwd": str(tmp_path)}
    first = sc.on_tool(cfg, "claude", 99901, p)
    assert first and "convenient for BOTH" in first and "15s" in first
    # Debounced on immediate next call
    assert sc.on_tool(cfg, "claude", 99901, p) is None
    # After 120s elapsed, next tool call re-reminds even with calls < remind_every
    seen_p = os.path.join(sc.STATE, "reminded", sid)
    seen = sc.read_json(seen_p)
    seen["last_at"] = sc.time.time() - 130
    sc.write(seen_p, json.dumps(seen))
    again = sc.on_tool(cfg, "claude", 99901, p)
    assert again and "convenient for BOTH" in again


def test_stop_hook_one_shot_end_of_turn_nudge(sc, tmp_path):
    """Stop hook blocks ONCE at/above clear mark when self-clear is not armed, and exits cleanly when stop_hook_active."""
    cfg = sc.config()
    tr = tmp_path / "stop.jsonl"
    tr.write_text(json.dumps({"type": "assistant", "message": {"usage": {"input_tokens": 160_000, "output_tokens": 200}}}) + "\n")
    plan = tmp_path / "PLAN.md"
    plan.write_text(FILLED)
    sid = "sess-stop-1"
    sc.write(sc.record_path(99902), json.dumps({"sid": sid, "plan": str(plan), "cwd": str(tmp_path), "cli": "claude"}))
    p = {"sid": sid, "transcript": str(tr), "cwd": str(tmp_path), "cancelled": False, "stop_hook_active": False}
    res = sc.on_stop(cfg, "claude", 99902, p)
    assert isinstance(res, dict) and res.get("decision") == "block" and "without self-clearing" in res.get("reason", "")
    # Second stop with stop_hook_active=True never loops
    assert sc.on_stop(cfg, "claude", 99902, {**p, "stop_hook_active": True}) is None


def test_runner_waits_for_pty_echo_to_settle_before_enter_and_retries_enter(sc, tmp_path):
    """Long prompts must not send Enter while the TUI is still streaming echo; if unaccepted, tap Enter once more."""
    r_fd, w_fd = os.pipe()
    try:
        os.makedirs(sc.ROOT, exist_ok=True)
        folder = tmp_path / "run"
        folder.mkdir()
        runner = sc.Runner("codex", w_fd, str(folder), "/clear")
        runner.go("resuming")
        runner.type_line("resume from /tmp/PLAN.md " + ("x" * 600))
        # Non-slash resume prompt is queued as a single atomic bracketed paste (\x1b[200~ ... \x1b[201~)
        assert any(payload.startswith(b"\x1b[200~resume from /tmp/PLAN.md") and payload.endswith(b"\x1b[201~") for _, payload in runner.keys)
        # Flush paste to pipe and simulate echo back before check_echo runs at now+1.3
        for i in range(len(runner.keys)):
            runner.keys[i] = (0.0, runner.keys[i][1])
        runner.step()
        chunk = os.read(r_fd, 4096)
        assert b"\x1b[200~resume from /tmp/PLAN.md" in chunk and chunk.endswith(b"\x1b[201~") and b"\r" not in chunk
        runner.saw(b"resume")
        now = sc.time.time()
        runner.check_echo(now)
        runner.step()

        # While TUI is still echoing frames (last_output fresh), Enter must wait even past ENTER_QUIET
        runner.last_output = sc.time.time()
        runner.pending_enter = (sc.time.time() - 0.1, sc.time.time() + 5.0, 1)
        runner.step()
        # Non-blocking check: nothing written yet
        assert not sc.select.select([r_fd], [], [], 0.01)[0]

        # Once PTY output has been quiet >= ENTER_QUIET, Enter is sent and 1 fallback retry is armed
        runner.last_output = sc.time.time() - (runner.ENTER_QUIET + 0.2)
        runner.step()
        assert os.read(r_fd, 16) == b"\r"
        assert runner.pending_enter is not None and runner.pending_enter[2] == 0

        # When prompt event arrives, fallback retry is cancelled immediately (no stray Enter)
        runner.old_sid, runner.sid = "old", "new"
        runner.on_event("prompt ")
        assert runner.pending_enter is None
    finally:
        os.close(r_fd)
        os.close(w_fd)
def test_restored_plan_prioritizes_tasks_ahead_of_decisions(sc, tmp_path):
    cfg = json.loads(json.dumps(sc.DEFAULTS))
    plan = tmp_path / "PLAN.md"
    big_decisions = "\n".join(f"- Decision #{i}: " + ("x" * 220) for i in range(25))
    plan.write_text(
        "# PLAN\n\n"
        "## Goal\nKeep tasks visible across clears.\n\n"
        f"## Key decisions\n{big_decisions}\n\n"
        "## Do not do / rejected\n- None\n\n"
        "## Next steps\n"
        "- [wait] Rename legacy endpoints to v2\n"
        "- [in_progress] Ship compound tool batch\n\n"
        "## Key links\n- /tmp/spec.md\n"
    )
    rendered, cuts = sc.render_restored_plan(cfg, str(plan), limit=3500)
    assert rendered.index("## Next steps") < rendered.index("## Key decisions")
    assert "Rename legacy endpoints to v2" in rendered
    assert "Ship compound tool batch" in rendered
    assert any("Key decisions" in c for c in cuts)


def test_dropped_open_task_detected_before_clear(sc, tmp_path):
    cfg = json.loads(json.dumps(sc.DEFAULTS))
    plan = tmp_path / "PLAN.md"
    plan.write_text(
        "# PLAN\n\n"
        "## Goal\nShip v2.\n\n"
        "## Key decisions\n- Decouple legacy-to-v2 rename.\n\n"
        "## Do not do / rejected\n- none\n\n"
        "## Next steps\n"
        "- [in_progress] Build thin proxy\n"
        "- [blocked] Rename legacy endpoints to v2\n\n"
        "## Key links\n- /tmp/spec.md\n"
    )
    sc.snapshot_open_tasks(cfg, str(plan))

    # Silently drop the blocked task while leaving a mention in Key decisions
    plan.write_text(
        "# PLAN\n\n"
        "## Goal\nShip v2.\n\n"
        "## Key decisions\n- Decouple legacy-to-v2 rename.\n\n"
        "## Do not do / rejected\n- none\n\n"
        "## Next steps\n"
        "- [in_progress] Build thin proxy\n\n"
        "## Key links\n- /tmp/spec.md\n"
    )
    dropped = sc.dropped_open_tasks(cfg, str(plan))
    assert any("Rename legacy endpoints" in d for d in dropped)

    # Marking it [done] accounts for it cleanly
    plan.write_text(
        "# PLAN\n\n"
        "## Goal\nShip v2.\n\n"
        "## Key decisions\n- Decouple legacy-to-v2 rename.\n\n"
        "## Do not do / rejected\n- none\n\n"
        "## Next steps\n"
        "- [in_progress] Build thin proxy\n"
        "- [done] Rename legacy endpoints to v2\n\n"
        "## Key links\n- /tmp/spec.md\n"
    )
    assert sc.dropped_open_tasks(cfg, str(plan)) == []


def test_undelivered_queued_messages_preserved_across_clear(sc, tmp_path, monkeypatch):
    """Queued messages dropped by /clear are detected across agy/claude/codex and injected on resume."""
    # 1. agy
    agy_sid = "11111111-2222-3333-4444-555555555555"
    agy_dir = tmp_path / ".gemini" / "antigravity-cli"
    (agy_dir / "brain" / agy_sid / ".system_generated" / "logs").mkdir(parents=True)
    agy_tp = agy_dir / "brain" / agy_sid / ".system_generated" / "logs" / "transcript.jsonl"
    agy_tp.write_text(
        json.dumps({"step_index": 0, "type": "USER_INPUT", "created_at": "2026-12-28T04:20:00Z", "content": "<USER_REQUEST>\nyes\n</USER_REQUEST>"}) + "\n"
    )
    (agy_dir / "history.jsonl").write_text(
        "\n".join([
            json.dumps({"conversationId": agy_sid, "timestamp": 1798431600000, "display": "yes"}),
            json.dumps({"conversationId": agy_sid, "timestamp": 1798432132000, "display": "yes"}),
            json.dumps({"conversationId": agy_sid, "timestamp": 1798432133000, "display": "follow up task"}),
            json.dumps({"conversationId": agy_sid, "timestamp": 1798432134000, "display": "/clear", "type": "slash_command"}),
        ]) + "\n"
    )
    assert sc.undelivered_queued("agy", agy_sid, str(agy_tp), home=str(tmp_path)) == ["yes", "follow up task"]

    # 2. Claude Code
    claude_sid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    c_tp = tmp_path / ".claude" / "projects" / "demo" / f"{claude_sid}.jsonl"
    c_tp.parent.mkdir(parents=True)
    c_tp.write_text(
        "\n".join([
            json.dumps({"type": "queue-operation", "operation": "enqueue", "timestamp": "2026-12-28T04:20:00Z", "content": "done msg"}),
            json.dumps({"type": "queue-operation", "operation": "remove", "timestamp": "2026-12-28T04:20:05Z", "content": "done msg"}),
            json.dumps({"type": "queue-operation", "operation": "enqueue", "timestamp": "2026-12-28T04:28:00Z", "content": "queued claude msg"}),
        ]) + "\n"
    )
    assert sc.undelivered_queued("claude", claude_sid, str(c_tp), home=str(tmp_path)) == ["queued claude msg"]

    # 3. Codex
    codex_sid = "01a2b999-1111-7777-8888-999999999999"
    x_tp = tmp_path / ".codex" / "sessions" / "2026" / "12" / "28" / f"rollout-2026-12-28T04-20-00-{codex_sid}.jsonl"
    x_tp.parent.mkdir(parents=True)
    x_tp.write_text(
        json.dumps({"timestamp": "2026-12-28T04:20:01Z", "type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "run $skill"}]}}) + "\n"
    )
    (tmp_path / ".codex" / "history.jsonl").write_text(
        "\n".join([
            json.dumps({"session_id": codex_sid, "ts": 1798431600, "text": "run [$skill](/tmp/skill/SKILL.md)"}),
            json.dumps({"session_id": codex_sid, "ts": 1798432100, "text": "queued codex msg"}),
        ]) + "\n"
    )
    assert sc.undelivered_queued("codex", codex_sid, str(x_tp), home=str(tmp_path)) == ["queued codex msg"]

    # 4. Runner.resume() injects queued messages right into the Turn 1 prompt and sets dedup flag
    folder = tmp_path / "run-q"
    folder.mkdir()
    (folder / "meta.json").write_text(json.dumps({"transcript": str(agy_tp)}))
    monkeypatch.setenv("HOME", str(tmp_path))
    orig_uq = sc.undelivered_queued
    monkeypatch.setattr(sc, "undelivered_queued", lambda cli, sid, tp=None, home=None: orig_uq(cli, sid, tp, home=str(tmp_path)))
    r_fd, w_fd = os.pipe()
    try:
        p = sc.Runner("agy", w_fd, str(folder), "/clear")
        p.old_sid = agy_sid
        p.prompt = "resume from PLAN.md"
        p.resume()
        assert "follow up task" in p.prompt
        assert sc.queued_already_injected(agy_sid)
    finally:
        os.close(r_fd)
        os.close(w_fd)


def test_exited_background_task_output_and_taskstop_do_not_block_clear(sc, tmp_path):
    """Killed/exited background Bash tasks append '[exited with code N]' bumping mtime; never stall /clear for 10m."""
    out_exited = tmp_path / "bdkest5nj.output"
    out_exited.write_text("127.0.0.1 GET / 200\n\n[exited with code 143]\n")
    assert sc._task_output_exited(str(out_exited)) is True

    out_running = tmp_path / "brunning1.output"
    out_running.write_text("server listening on :4321\n")
    assert sc._task_output_exited(str(out_running)) is False

    tp = tmp_path / "sess.jsonl"
    tp.write_text(
        "\n".join([
            json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "tu_1", "name": "Bash", "input": {"command": "serve", "run_in_background": True}},
            ]}}),
            json.dumps({"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "tu_1", "content": "Command running in background with ID: bdkest5nj"},
            ]}}),
            json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "tu_stop", "name": "TaskStop", "input": {"task_id": "bdkest5nj"}},
            ]}}),
        ]) + "\n"
    )
    info = sc.open_background_tasks(str(tp))
    assert info["running"] == []


def test_queue_operation_task_notification_and_carried_queued_messages(sc, tmp_path, monkeypatch):
    """Modern Claude Code emits <task-notification> in queue-operation/attachment rows, and Runner carries pre_q across /clear."""
    tp = tmp_path / "sess2.jsonl"
    tp.write_text(
        "\n".join([
            json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "tu_bg2", "name": "Bash", "input": {"command": "sleep 1", "run_in_background": True}},
            ]}}),
            json.dumps({"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "tu_bg2", "content": '{"resultType":"task","taskId":"b1ehecz1v","status":"working"}'},
            ]}}),
            json.dumps({
                "type": "queue-operation", "operation": "enqueue",
                "content": "<task-notification>\n<task-id>b1ehecz1v</task-id>\n<tool-use-id>tu_bg2</tool-use-id>\n<status>completed</status>\n</task-notification>",
            }),
        ]) + "\n"
    )
    assert sc.open_background_tasks(str(tp))["running"] == []

    # Verify Runner preserves pre_q even if post-clear undelivered_queued returns []
    folder = tmp_path / "run_carry"
    folder.mkdir()
    (folder / "meta.json").write_text(json.dumps({"plan": str(tmp_path / "PLAN.md"), "transcript": str(tp)}))
    monkeypatch.setattr(sc, "undelivered_queued", lambda cli, sid, tp=None, home=None: [])
    r_fd, w_fd = os.pipe()
    try:
        p = sc.Runner("claude", w_fd, str(folder), "/clear")
        p.old_sid = "old-sid-carry"
        p.prompt = "resume from PLAN.md"
        p.pre_q = ["carry this across clear"]
        p.resume()
        assert "carry this across clear" in p.prompt
    finally:
        os.close(r_fd)
        os.close(w_fd)

    # Voluntary cancel/defer outcomes do not trigger health alerts
    alerts = sc.record_metric(sc.config(), "claude", "old-sid", "", None, None, "SELF_CLEAR_CANCELLED")
    assert not any("outcome=" in a for a in alerts)




