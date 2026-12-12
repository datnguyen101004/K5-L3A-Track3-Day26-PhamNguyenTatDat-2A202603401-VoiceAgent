from __future__ import annotations

import time
from types import SimpleNamespace

import pytest

from voice_agent.cli import main
from voice_agent.latency import (
    LATENCY_ROLE,
    LATENCY_TEXT,
    TurnLatencyTracker,
    expand_paths,
    load_latencies,
    make_latency_observer,
    percentile,
    summarize,
)
from voice_agent.transcript import TranscriptLogger


def test_tracker_pairs_user_stop_with_bot_start():
    t = TurnLatencyTracker()
    t.user_stopped(10.0)
    assert t.bot_started(11.25) == pytest.approx(1.25)
    assert t.turns == 1


def test_tracker_ignores_greeting_and_resets_when_user_keeps_talking():
    t = TurnLatencyTracker()
    assert t.bot_started(5.0) is None  # câu chào: không có lượt người dùng
    t.user_stopped(10.0)
    t.user_started()  # người dùng nói tiếp trước khi bot trả lời
    assert t.bot_started(11.0) is None
    t.user_stopped(12.0)
    assert t.bot_started(13.5) == pytest.approx(1.5)
    assert t.bot_started(14.0) is None  # bot nói tiếp (câu 2) không tính thêm lượt


def test_percentile_and_summary():
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert percentile(values, 90) == 9.0
    assert percentile(values, 50) == 5.0
    s = summarize(values)
    assert s["n"] == 10 and s["mean"] == pytest.approx(5.5) and s["max"] == 10.0
    assert summarize([]) == {"n": 0}


def _write_session(tmp_path, session, latencies):
    log = TranscriptLogger(session, log_dir=tmp_path)
    log.write("user", "hủy phòng có mất phí không")
    for i, value in enumerate(latencies, 1):
        log.write(LATENCY_ROLE, LATENCY_TEXT, latency_s=value, turn=i)
    log.write("assistant", "Hủy hợp lệ được hoàn 100 phần trăm.")
    return log.path


def test_load_latencies_from_transcripts(tmp_path):
    _write_session(tmp_path, "a", [1.2, 1.4])
    _write_session(tmp_path, "b", [2.0])
    paths = expand_paths([str(tmp_path / "transcript-*.jsonl")])
    assert len(paths) == 2
    assert sorted(load_latencies(paths)) == [1.2, 1.4, 2.0]


def test_cli_latency_prints_mean_and_p90(tmp_path, capsys):
    _write_session(tmp_path, "a", [1.0, 2.0, 3.0])
    assert main(["latency", str(tmp_path / "transcript-*.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "3 lượt" in out and "trung bình 2.00s" in out and "p90 3.00s" in out


def test_cli_latency_fails_without_data(tmp_path):
    empty = tmp_path / "transcript-x.jsonl"
    empty.write_text('{"role": "user", "text": "xin chào"}\n', encoding="utf-8")
    assert main(["latency", str(empty)]) == 1
    assert main(["latency", str(tmp_path / "khong-co.jsonl")]) == 1


async def test_pipecat_observer_records_turn_latency():
    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        VADUserStartedSpeakingFrame,
        VADUserStoppedSpeakingFrame,
    )

    recorded: list[tuple[float, int]] = []
    observer = make_latency_observer(lambda s, turn: recorded.append((s, turn)))

    def pushed(frame, first_push=True):
        return SimpleNamespace(frame=frame, first_push=first_push)

    await observer.on_push_frame(pushed(BotStartedSpeakingFrame()))  # câu chào
    await observer.on_push_frame(pushed(VADUserStartedSpeakingFrame()))
    # VAD báo dừng lúc now với stop_secs=0.6 -> người dùng thực sự ngừng nói ~0.6s trước.
    stop = VADUserStoppedSpeakingFrame(stop_secs=0.6, timestamp=time.time())
    await observer.on_push_frame(pushed(stop))
    await observer.on_push_frame(pushed(BotStartedSpeakingFrame()))
    await observer.on_push_frame(pushed(BotStartedSpeakingFrame(), first_push=False))

    assert len(recorded) == 1
    latency, turn = recorded[0]
    assert turn == 1 and 0.59 <= latency < 1.0
