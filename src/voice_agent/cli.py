"""CLI: voice-agent {check, ask, eval, run, talk, latency, submission-check}."""

from __future__ import annotations

import argparse
import contextlib
import os
import re
import subprocess
import sys
import time
import webbrowser

from .config import PROJECT_ROOT, ConfigError, load_config
from .evaluation import accuracy, load_cases, run_eval
from .knowledge import KnowledgeBase
from .latency import expand_paths, load_latencies, summarize
from .session import (
    PRESETS,
    format_conversation,
    format_summary,
    read_rows,
    record_session,
    report_by_preset,
    summarize_session,
)
from .tools import search_knowledge
from .transcript import LOG_DIR

EVAL_PATH = PROJECT_ROOT / "eval" / "questions.json"
SESSIONS_INDEX = LOG_DIR / "sessions.jsonl"

# Ngưỡng của checklist nộp bài (xem README, mục "Nộp bài").
MIN_KB_ENTRIES = 15
MIN_EVAL_CASES = 15
MIN_OUT_OF_SCOPE = 3
MIN_EVAL_ACCURACY = 0.8
VIDEO_REPORT = "report/README.md"
DRIVE_FILE_LINK = re.compile(r"https://drive\.google\.com/(?:file/d/|open\?id=)[\w-]+")


def count_todos(text: str) -> int:
    """Số chỗ còn ``TODO`` chưa điền. Chữ ``TODO`` nằm trong dấu backtick chỉ là lời giải thích."""
    return re.sub(r"`[^`\n]*`", "", text).count("TODO")


def cmd_check(args: argparse.Namespace) -> int:
    try:
        cfg = load_config()
        for key, value in cfg.summary().items():
            print(f"  {key:<18} {value}")
        cfg.validate()
        kb = KnowledgeBase.from_file(cfg.knowledge_path)
    except (ConfigError, ValueError) as exc:
        print(f"\n✗ {exc}")
        return 1
    print(f"\n✓ Cấu hình hợp lệ. Knowledge base: {len(kb)} mục.")
    if args.online:
        failed = 0
        for env_name, provider, key in cfg.key_requirements():
            # Key dùng cho LLM thì gọi thử endpoint của LLM (LLM_BASE_URL nếu có).
            for_llm = env_name == "LLM_API_KEY" or (
                provider == cfg.llm_provider and not cfg.llm_api_key
            )
            base_url = cfg.llm_base_url if for_llm else ""
            ok, detail = ping_provider(provider, key, base_url)
            failed += not ok
            print(f"{'✓' if ok else '✗'} {env_name} ({provider}): {detail}")
        if failed:
            return 1
    print("Chạy: voice-agent run")
    return 0


def ping_provider(provider: str, key: str, base_url: str = "") -> tuple[bool, str]:
    """Gọi một API rẻ (liệt kê model) để xác nhận key dùng được. Không tốn token."""
    import httpx

    requests = {
        "openai": (
            (base_url.rstrip("/") if base_url else "https://api.openai.com/v1") + "/models",
            {"Authorization": f"Bearer {key}"},
        ),
        "anthropic": (
            "https://api.anthropic.com/v1/models",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
        ),
        "deepgram": ("https://api.deepgram.com/v1/projects", {"Authorization": f"Token {key}"}),
        "cartesia": (
            "https://api.cartesia.ai/voices",
            {"X-API-Key": key, "Cartesia-Version": "2025-04-16"},
        ),
    }
    url, headers = requests[provider]
    try:
        status = httpx.get(url, headers=headers, timeout=15).status_code
    except httpx.HTTPError as exc:
        return False, f"không kết nối được ({exc.__class__.__name__})"
    if status == 200:
        return True, "key hợp lệ"
    if status in (401, 403):
        return False, f"key bị từ chối (HTTP {status})"
    if status == 429:
        return False, "hết quota / bị giới hạn (HTTP 429)"
    return False, f"HTTP {status}"


def cmd_ask(args: argparse.Namespace) -> int:
    cfg = load_config()
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    result = search_knowledge(kb, cfg, " ".join(args.question))
    if not result["found"]:
        print("found=false → agent sẽ trả lời: chưa có thông tin trong tài liệu.")
        return 0
    for hit in result["results"]:
        print(f"[{hit['score']:.2f}] {hit['question']}\n       {hit['answer'][:160]}")
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    cfg = load_config()
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    results = run_eval(kb, cfg, load_cases(args.path))
    for r in results:
        mark = "✓" if r.passed else "✗"
        print(f"{mark} [{r.score:.2f}] {r.case.question!r}\n    expect={r.case.expect!r}")
        if not r.passed:
            print(f"    got   ={r.got!r}")
    acc = accuracy(results)
    print(f"\nRetrieval accuracy: {acc:.0%} ({sum(r.passed for r in results)}/{len(results)})")
    return 0 if acc >= MIN_EVAL_ACCURACY else 1


def cmd_run(args: argparse.Namespace) -> int:
    """Chạy Pipecat runner. Runner cần ``bot()`` nằm trong module __main__."""
    try:
        load_config().validate()
    except ConfigError as exc:
        print(f"✗ {exc}\nSửa .env rồi chạy lại (kiểm tra bằng: voice-agent check).")
        return 1
    cmd = [sys.executable, "-m", "voice_agent.bot", "--host", args.host, "--port", str(args.port)]
    print(f"→ Mở trình duyệt: http://localhost:{args.port}/client  (Ctrl+C để dừng)")
    return subprocess.call(cmd, env=os.environ.copy())


def cmd_latency(args: argparse.Namespace) -> int:
    paths = expand_paths(args.paths)
    missing = [p for p in paths if not p.is_file()]
    if not paths or missing:
        print(f"✗ Không tìm thấy transcript: {', '.join(map(str, missing)) or args.paths}")
        return 1
    stats = summarize(load_latencies(paths))
    if not stats["n"]:
        print("✗ Transcript chưa có dòng latency (chạy voice-agent run và hỏi vài câu trước).")
        return 1
    print(
        f"{len(paths)} file · {stats['n']} lượt · trung bình {stats['mean']:.2f}s · "
        f"p50 {stats['p50']:.2f}s · p90 {stats['p90']:.2f}s · max {stats['max']:.2f}s"
    )
    return 0


def _wait_for_server(url: str, proc: subprocess.Popen, timeout: float = 90) -> bool:
    import httpx

    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            if httpx.get(url, timeout=2, follow_redirects=True).status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(1)
    return False


DISCONNECT_MARK = "Client disconnected"


def _wait_for_disconnect(bot_log, proc: subprocess.Popen, poll: float = 1.0) -> None:
    """Chờ đến khi bot ghi log 'Client disconnected' (bot.py) hoặc tiến trình bot kết thúc."""
    while proc.poll() is None:
        text = bot_log.read_text(encoding="utf-8", errors="replace")
        if DISCONNECT_MARK in text:
            time.sleep(1)  # cho transcript ghi nốt lượt cuối
            return
        time.sleep(poll)


def cmd_talk(args: argparse.Namespace) -> int:
    """Khởi động bot theo preset, mở trình duyệt, Enter để kết thúc, in hội thoại + latency."""
    if args.report:
        report = report_by_preset(SESSIONS_INDEX, LOG_DIR)
        if not report:
            print("Chưa có phiên nào. Chạy: voice-agent talk --preset baseline")
            return 1
        for preset, summary in report.items():
            print(f"{preset:<10} {format_summary(summary)}")
        return 0
    if args.list or args.preset not in PRESETS:
        if args.preset not in PRESETS:
            print(f"✗ Preset không có: {args.preset}")
        for name, overrides in PRESETS.items():
            desc = ", ".join(f"{k}={v or '(mặc định)'}" for k, v in overrides.items())
            print(f"  {name:<10} {desc or 'dùng nguyên .env'}")
        return 0 if args.list else 1

    from dotenv import load_dotenv

    load_dotenv(PROJECT_ROOT / ".env", override=False)  # biến shell vẫn được ưu tiên
    overrides = PRESETS[args.preset]
    # Log bot ghi ra file: ép UTF-8 để dòng tiếng Việt không lỗi encoding trên Windows.
    env = {**os.environ, **overrides, "PYTHONIOENCODING": "utf-8"}
    try:
        load_config(env).validate()
    except ConfigError as exc:
        print(f"✗ {exc}")
        return 1

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    before = set(LOG_DIR.glob("transcript-*.jsonl"))
    bot_log = LOG_DIR / f"bot-{args.preset}-{time.strftime('%Y%m%d-%H%M%S')}.log"
    url = f"http://localhost:{args.port}/client"
    cmd = [sys.executable, "-m", "voice_agent.bot", "--host", "localhost", "--port", str(args.port)]
    print(f"▶ Preset {args.preset}: {overrides or 'dùng nguyên .env'}")
    print(f"  Log bot (có dòng TTFB): {bot_log}")
    with bot_log.open("w", encoding="utf-8") as log_fh:
        proc = subprocess.Popen(cmd, env=env, stdout=log_fh, stderr=subprocess.STDOUT)
        try:
            if not _wait_for_server(url, proc):
                print(f"✗ Bot không khởi động được, xem {bot_log}")
                return 1
            print(f"✓ Bot sẵn sàng: {url}")
            if not args.no_browser:
                webbrowser.open(url)
            print("  Kịch bản câu nói: docs/kich-ban-noi.md")
            print("  Bấm Connect, cho phép micro rồi nói chuyện (nên đeo tai nghe).")
            if args.auto_stop:
                print("  Nói xong: bấm Disconnect trên trang, bot tự dừng.", flush=True)
                with contextlib.suppress(KeyboardInterrupt):
                    _wait_for_disconnect(bot_log, proc)
            else:
                print("  Nói xong: bấm Disconnect trên trang, rồi Enter ở đây (hoặc Ctrl+C).")
                with contextlib.suppress(KeyboardInterrupt, EOFError):
                    input()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    transcripts = sorted(set(LOG_DIR.glob("transcript-*.jsonl")) - before)
    if not transcripts:
        print("Không có transcript mới (chưa bấm Connect / chưa nói câu nào).")
        return 0
    rows = read_rows(transcripts)
    print("\n" + format_conversation(rows))
    print("\n" + format_summary(summarize_session(rows)))
    record_session(SESSIONS_INDEX, args.preset, overrides, transcripts)
    names = ", ".join(p.name for p in transcripts)
    print(f"Đã lưu phiên vào {SESSIONS_INDEX} · transcript: {names}")
    print("Tổng hợp theo preset: voice-agent talk --report")
    return 0


def has_video_link(text: str) -> bool:
    """Có link file Google Drive không (chỉ kiểm tra dạng link, không kiểm tra quyền xem)."""
    return DRIVE_FILE_LINK.search(text) is not None


def submission_checks() -> list[tuple[str, bool, str]]:
    """Checklist tự động trước khi nộp. Trả về (tên, pass?, chi tiết)."""
    checks: list[tuple[str, bool, str]] = []

    def doc_done(rel: str) -> None:
        path = PROJECT_ROOT / rel
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        todos = count_todos(text)
        checks.append((f"{rel} đã hoàn thiện", bool(text) and todos == 0, f"còn {todos} TODO"))

    doc_done("ARCHITECTURE.md")
    doc_done("docs/EVALUATION.md")

    report = PROJECT_ROOT / VIDEO_REPORT
    report_text = report.read_text(encoding="utf-8") if report.exists() else ""
    checks.append(
        (
            f"{VIDEO_REPORT} có link video Google Drive",
            has_video_link(report_text),
            "chưa thấy link https://drive.google.com/file/d/...",
        )
    )

    try:
        cfg = load_config()
        kb = KnowledgeBase.from_file(cfg.knowledge_path)
        checks.append(
            (
                f"Knowledge base ≥ {MIN_KB_ENTRIES} mục",
                len(kb) >= MIN_KB_ENTRIES,
                f"{len(kb)} mục",
            )
        )
        cases = load_cases(EVAL_PATH)
        out_of_scope = sum(c.expect is None for c in cases)
        checks.append(
            (
                f"Eval ≥ {MIN_EVAL_CASES} câu, ≥ {MIN_OUT_OF_SCOPE} câu ngoài phạm vi",
                len(cases) >= MIN_EVAL_CASES and out_of_scope >= MIN_OUT_OF_SCOPE,
                f"{len(cases)} câu, {out_of_scope} ngoài phạm vi",
            )
        )
        acc = accuracy(run_eval(kb, cfg, cases))
        label = f"Retrieval accuracy ≥ {MIN_EVAL_ACCURACY:.0%}"
        checks.append((label, acc >= MIN_EVAL_ACCURACY, f"{acc:.0%}"))
    except (ConfigError, ValueError, OSError) as exc:
        checks.append(("Đọc được config/KB/eval", False, str(exc)))

    tracked = subprocess.run(
        ["git", "ls-files", ".env"], cwd=PROJECT_ROOT, capture_output=True, text=True
    ).stdout.strip()
    checks.append(("Không commit .env", not tracked, "file .env đang bị track!"))
    return checks


def cmd_submission_check(args: argparse.Namespace) -> int:
    checks = submission_checks()
    for name, ok, detail in checks:
        print(f"{'✓' if ok else '✗'} {name}" + ("" if ok else f"  — {detail}"))
    failed = sum(not ok for _, ok, _ in checks)
    print("\nSẵn sàng nộp bài." if not failed else f"\nCòn {failed} mục chưa đạt.")
    return 0 if not failed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="voice-agent", description="Day 26 Voice Agent hỏi đáp")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="Kiểm tra .env, API key, knowledge base")
    check.add_argument("--online", action="store_true", help="Gọi thử API để xác nhận key")
    check.set_defaults(func=cmd_check)

    ask = sub.add_parser("ask", help="Thử tool search_knowledge bằng text (offline)")
    ask.add_argument("question", nargs="+")
    ask.set_defaults(func=cmd_ask)

    ev = sub.add_parser("eval", help="Đo retrieval accuracy trên eval/questions.json (offline)")
    ev.add_argument("--path", default=EVAL_PATH)
    ev.set_defaults(func=cmd_eval)

    run = sub.add_parser("run", help="Chạy voice agent, mở http://localhost:7860/client")
    run.add_argument("--host", default="localhost")
    run.add_argument("--port", type=int, default=7860)
    run.set_defaults(func=cmd_run)

    talk = sub.add_parser("talk", help="Nói chuyện với bot theo preset, in hội thoại + latency")
    talk.add_argument("--preset", default="env", help="xem --list")
    talk.add_argument("--list", action="store_true", help="Liệt kê preset")
    talk.add_argument("--report", action="store_true", help="Tổng hợp các phiên đã lưu theo preset")
    talk.add_argument("--port", type=int, default=7860)
    talk.add_argument("--no-browser", action="store_true", help="Không tự mở trình duyệt")
    talk.add_argument(
        "--auto-stop", action="store_true", help="Tự dừng khi bấm Disconnect (không cần Enter)"
    )
    talk.set_defaults(func=cmd_talk)

    lat = sub.add_parser("latency", help="Latency trung bình / p90 từ transcript JSONL")
    lat.add_argument("paths", nargs="+", help="vd: logs/transcript-*.jsonl")
    lat.set_defaults(func=cmd_latency)

    sub.add_parser("submission-check", help="Checklist trước khi nộp bài").set_defaults(
        func=cmd_submission_check
    )
    return parser


def _use_utf8_output() -> None:
    """Windows redirect/pipe dùng cp1252 sẽ crash khi in ✓ ✗ tiếng Việt; ép UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    _use_utf8_output()
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
