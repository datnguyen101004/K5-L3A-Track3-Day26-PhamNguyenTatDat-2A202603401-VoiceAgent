from __future__ import annotations

import pytest

import voice_agent.cli as cli
from voice_agent.config import load_config
from voice_agent.latency import LATENCY_ROLE, LATENCY_TEXT
from voice_agent.session import (
    PRESETS,
    format_conversation,
    format_summary,
    read_rows,
    record_session,
    report_by_preset,
    summarize_session,
)
from voice_agent.transcript import TranscriptLogger


def _session(log_dir, sid, latencies, interrupted=False):
    log = TranscriptLogger(sid, log_dir=log_dir)
    log.write("assistant", "Xin chào, mình là Vi Vu.", greeting=True)
    for i, value in enumerate(latencies, 1):
        log.write("user", f"câu hỏi {i}")
        log.write(LATENCY_ROLE, LATENCY_TEXT, latency_s=value, turn=i)
        log.write("assistant", f"trả lời {i}", interrupted=interrupted and i == 1)
    return log.path


def test_presets_are_valid_configs(base_env):
    for name, overrides in PRESETS.items():
        cfg = load_config({**base_env, **overrides})
        cfg.validate()
        assert name == "env" or set(overrides) == set(PRESETS["baseline"])
    assert PRESETS["vad06"]["VAD_STOP_SECS"] == "0.6"
    assert load_config({**base_env, **PRESETS["nothink"]}).llm_enable_thinking is False


def test_summarize_session_counts_turns_barge_ins_and_latency(tmp_path):
    rows = read_rows([_session(tmp_path, "a", [1.0, 3.0], interrupted=True)])
    s = summarize_session(rows)
    assert s["user_turns"] == 2 and s["bot_turns"] == 2  # câu chào không tính
    assert s["barge_ins"] == 1
    assert s["latency"]["mean"] == pytest.approx(2.0)
    text = format_conversation(rows)
    assert "🧑 câu hỏi 1" in text and "[bị ngắt]" in text and "1.00s" in text
    assert "1 lần bạn ngắt lời bot" in format_summary(s)


def test_summary_without_latency():
    s = summarize_session([{"role": "user", "text": "alo"}])
    assert "chưa đo được latency" in format_summary(s)


def test_report_groups_sessions_by_preset(tmp_path):
    index = tmp_path / "sessions.jsonl"
    record_session(index, "baseline", {}, [_session(tmp_path, "a", [1.0])])
    record_session(index, "baseline", {}, [_session(tmp_path, "b", [3.0])])
    record_session(index, "vad06", {"VAD_STOP_SECS": "0.6"}, [_session(tmp_path, "c", [2.5])])
    report = report_by_preset(index, tmp_path)
    assert report["baseline"]["latency"]["mean"] == pytest.approx(2.0)
    assert report["baseline"]["user_turns"] == 2
    assert report["vad06"]["latency"]["n"] == 1
    assert report_by_preset(tmp_path / "khong-co.jsonl", tmp_path) == {}


def test_cli_talk_list_report_and_unknown_preset(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "SESSIONS_INDEX", tmp_path / "sessions.jsonl")
    monkeypatch.setattr(cli, "LOG_DIR", tmp_path)
    assert cli.main(["talk", "--list"]) == 0
    assert "vad06" in capsys.readouterr().out
    assert cli.main(["talk", "--preset", "khong-co"]) == 1
    assert cli.main(["talk", "--report"]) == 1  # chưa có phiên
    record_session(cli.SESSIONS_INDEX, "baseline", {}, [_session(tmp_path, "a", [1.5])])
    capsys.readouterr()
    assert cli.main(["talk", "--report"]) == 0
    assert "baseline" in capsys.readouterr().out


def test_wait_for_disconnect_returns_on_log_mark(tmp_path, monkeypatch):
    log = tmp_path / "bot.log"
    log.write_text("INFO Client connected\n", encoding="utf-8")
    calls = {"n": 0}

    class FakeProc:
        def poll(self):
            return None

    def fake_sleep(_):
        calls["n"] += 1
        if calls["n"] == 2:
            log.write_text("INFO Client disconnected — transcript: x\n", encoding="utf-8")
        assert calls["n"] < 10

    monkeypatch.setattr(cli.time, "sleep", fake_sleep)
    cli._wait_for_disconnect(log, FakeProc())
    assert calls["n"] >= 2


def test_wait_for_disconnect_returns_when_bot_exits(tmp_path):
    log = tmp_path / "bot.log"
    log.write_text("", encoding="utf-8")

    class DeadProc:
        def poll(self):
            return 1

    cli._wait_for_disconnect(log, DeadProc())