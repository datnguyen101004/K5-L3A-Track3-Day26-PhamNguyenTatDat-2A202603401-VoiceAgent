"""Phiên nói chuyện với bot theo cấu hình tuning (lệnh ``voice-agent talk``).

Một lệnh: khởi động bot với preset, mở trình duyệt, chờ người dùng nói xong (Enter), dừng bot,
in lại hội thoại + latency và ghi phiên vào ``logs/sessions.jsonl`` để tổng hợp theo preset
(``voice-agent talk --report``). Phần logic ở đây là Python thuần để test offline.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from .latency import LATENCY_ROLE, LATENCY_TEXT, summarize

# Mỗi preset ghi ĐỦ các biến đang thí nghiệm, để kết quả không phụ thuộc giá trị trong .env.
# Chuỗi rỗng = để mặc định (vd LLM_ENABLE_THINKING trống = provider tự quyết).
_BASE = {
    "VAD_STOP_SECS": "0.2",
    "LLM_MAX_TOKENS": "300",
    "LLM_ENABLE_THINKING": "",
    "LLM_MODEL": "qwen3.8-flash",
}
PRESETS: dict[str, dict[str, str]] = {
    "baseline": dict(_BASE),
    "vad06": {**_BASE, "VAD_STOP_SECS": "0.6"},
    "tokens150": {**_BASE, "LLM_MAX_TOKENS": "150"},
    "nothink": {**_BASE, "LLM_ENABLE_THINKING": "false"},
    "qwen36": {**_BASE, "LLM_ENABLE_THINKING": "false", "LLM_MODEL": "qwen3.6-flash"},
}
# Preset "env": không ghi đè gì, dùng nguyên .env (cấu hình chốt / quay video).
PRESETS["env"] = {}


def read_rows(paths: list[Path]) -> list[dict]:
    rows: list[dict] = []
    for path in paths:
        rows += [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    return rows


def summarize_session(rows: list[dict]) -> dict:
    latencies = [
        float(r["latency_s"])
        for r in rows
        if r.get("role") == LATENCY_ROLE and r.get("text") == LATENCY_TEXT
    ]
    return {
        "user_turns": sum(r.get("role") == "user" for r in rows),
        "bot_turns": sum(r.get("role") == "assistant" and not r.get("greeting") for r in rows),
        # interrupted=true: người dùng nói chen khi bot đang nói (barge-in), KHÔNG phải bot cắt
        # lời người dùng. Số lần bot cắt lời phải tự đếm khi nghe lại.
        "barge_ins": sum(r.get("role") == "assistant" and bool(r.get("interrupted")) for r in rows),
        "latency": summarize(latencies),
    }


def format_conversation(rows: list[dict]) -> str:
    lines = []
    for r in rows:
        role = r.get("role")
        if role == "user":
            lines.append(f"  🧑 {r['text']}")
        elif role == "assistant":
            mark = " [bị ngắt]" if r.get("interrupted") else ""
            lines.append(f"  🤖 {r['text']}{mark}")
        elif role == LATENCY_ROLE and r.get("text") == LATENCY_TEXT:
            lines.append(f"     ⏱  {float(r['latency_s']):.2f}s")
    return "\n".join(lines)


def format_summary(summary: dict) -> str:
    lat = summary["latency"]
    lat_text = (
        f"latency TB {lat['mean']:.2f}s · p50 {lat['p50']:.2f}s · p90 {lat['p90']:.2f}s "
        f"({lat['n']} lượt đo)"
        if lat["n"]
        else "chưa đo được latency"
    )
    return (
        f"{summary['user_turns']} câu hỏi · {summary['bot_turns']} câu trả lời · "
        f"{summary['barge_ins']} lần bạn ngắt lời bot · {lat_text}"
    )


def record_session(index: Path, preset: str, overrides: dict, transcripts: list[Path]) -> dict:
    entry = {
        "ts": round(time.time(), 3),
        "preset": preset,
        "overrides": overrides,
        "transcripts": [p.name for p in transcripts],
    }
    index.parent.mkdir(parents=True, exist_ok=True)
    with index.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def report_by_preset(index: Path, log_dir: Path) -> dict[str, dict]:
    """Gộp mọi phiên đã ghi theo preset -> summary (dùng điền bảng tuning)."""
    if not index.is_file():
        return {}
    grouped: dict[str, list[Path]] = {}
    for line in index.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        paths = [log_dir / name for name in entry["transcripts"] if (log_dir / name).is_file()]
        grouped.setdefault(entry["preset"], []).extend(paths)
    return {preset: summarize_session(read_rows(paths)) for preset, paths in grouped.items()}
