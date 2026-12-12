"""Đo latency tự động cho từng lượt (bài nâng cao C).

Latency của một lượt = từ lúc người dùng THỰC SỰ ngừng nói đến lúc bot bắt đầu phát âm thanh.

- Lúc ngừng nói: ``VADUserStoppedSpeakingFrame.timestamp - stop_secs`` (VAD chỉ báo "đã dừng"
  sau khi nghe đủ ``VAD_STOP_SECS`` im lặng, nên phải trừ lại khoảng chờ đó).
- Lúc bot nói: thời điểm ``BotStartedSpeakingFrame`` được đẩy lần đầu (transport output
  bắt đầu phát audio).

Logic tính toán (``TurnLatencyTracker``, ``summarize``, ``load_latencies``) là Python thuần để
test offline; ``LatencyObserver`` chỉ là lớp mỏng nối với Pipecat.
"""

from __future__ import annotations

import glob
import json
import math
import time
from collections.abc import Callable, Iterable
from pathlib import Path

LATENCY_ROLE = "metric"
LATENCY_TEXT = "turn_latency"


class TurnLatencyTracker:
    """Ghép "người dùng ngừng nói" với "bot bắt đầu nói" thành một lượt.

    - Người dùng nói tiếp trước khi bot trả lời: huỷ mốc cũ, chờ lần ngừng nói sau.
    - Bot nói mà không có mốc người dùng (câu chào): không tính.
    """

    def __init__(self) -> None:
        self._speech_end: float | None = None
        self.turns = 0

    def user_started(self) -> None:
        self._speech_end = None

    def user_stopped(self, speech_end: float) -> None:
        self._speech_end = speech_end

    def bot_started(self, at: float) -> float | None:
        if self._speech_end is None:
            return None
        latency = max(0.0, at - self._speech_end)
        self._speech_end = None
        self.turns += 1
        return latency


def percentile(values: list[float], pct: float) -> float:
    """Percentile kiểu nearest-rank (p90 của 10 giá trị = giá trị lớn thứ 9)."""
    if not values:
        raise ValueError("Không có giá trị nào")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(values: list[float]) -> dict[str, float]:
    if not values:
        return {"n": 0}
    return {
        "n": len(values),
        "mean": sum(values) / len(values),
        "p50": percentile(values, 50),
        "p90": percentile(values, 90),
        "max": max(values),
    }


def expand_paths(patterns: Iterable[str]) -> list[Path]:
    """Tự mở rộng glob (PowerShell không mở rộng ``logs/transcript-*.jsonl`` như bash)."""
    paths: list[Path] = []
    for pattern in patterns:
        matches = sorted(glob.glob(pattern)) if glob.has_magic(pattern) else [pattern]
        paths.extend(Path(m) for m in matches)
    return paths


def load_latencies(paths: Iterable[Path]) -> list[float]:
    values: list[float] = []
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("role") == LATENCY_ROLE and row.get("text") == LATENCY_TEXT:
                values.append(float(row["latency_s"]))
    return values


def make_latency_observer(on_latency: Callable[[float, int], None]):
    """Tạo observer Pipecat; ``on_latency(latency_s, turn)`` được gọi mỗi lượt đo được."""
    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        VADUserStartedSpeakingFrame,
        VADUserStoppedSpeakingFrame,
    )
    from pipecat.observers.base_observer import BaseObserver, FramePushed

    class LatencyObserver(BaseObserver):
        def __init__(self) -> None:
            super().__init__()
            self.tracker = TurnLatencyTracker()

        async def on_push_frame(self, data: FramePushed) -> None:
            # Mỗi frame đi qua nhiều processor; chỉ xét lần đẩy đầu tiên.
            if not data.first_push:
                return
            frame = data.frame
            if isinstance(frame, VADUserStartedSpeakingFrame):
                self.tracker.user_started()
            elif isinstance(frame, VADUserStoppedSpeakingFrame):
                self.tracker.user_stopped(frame.timestamp - frame.stop_secs)
            elif isinstance(frame, BotStartedSpeakingFrame):
                latency = self.tracker.bot_started(time.time())
                if latency is not None:
                    on_latency(latency, self.tracker.turns)

    return LatencyObserver()
