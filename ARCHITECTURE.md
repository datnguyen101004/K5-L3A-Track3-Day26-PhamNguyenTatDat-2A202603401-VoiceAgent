# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

```text
Mic ─► WebRTC ─► Silero VAD ─► STT ─► user aggregator ─► LLM ◄──► search_knowledge (knowledge/faq.md)
                     │                                    │
                     │                                    ▼
Loa ◄── WebRTC ◄─────┼────────────────────────────────── TTS
                     │
                     └─► LatencyObserver ─► logs/transcript-<session>.jsonl  (user / assistant / turn_latency)
```

- **Transport:** `SmallWebRTCTransport` của Pipecat runner, mở tại `http://localhost:7860/client`.
- **VAD / turn-taking:** Silero VAD nằm trong user aggregator (`LLMUserAggregatorParams.vad_analyzer`).
- **Tool:** LLM bắt buộc gọi `search_knowledge` trước khi trả lời câu hỏi kiến thức (`src/voice_agent/tools.py`).
- **Transcript:** `src/voice_agent/transcript.py` ghi lượt người dùng, lượt bot (kèm cờ `interrupted`)
  và latency từng lượt (`src/voice_agent/latency.py`, bài nâng cao C).

**Domain:** tổng đài giọng nói chăm sóc khách hàng của **Vi Vu AI** — sàn đặt phòng khách sạn và
xe đưa đón sân bay ở Phú Quốc và Đà Nẵng. Tài liệu được viết lại từ quy tắc nghiệp vụ của dự án
P-059 (Vi Vu AI).

**Người dùng mục tiêu:** khách du lịch gọi hỏi nhanh về chính sách trước hoặc sau khi đặt, thường
đang di chuyển nên cần câu trả lời ngắn bằng giọng nói.

**Phạm vi trả lời:** đối tác khách sạn, gói combo và mức giảm 5%, giờ nhận/trả phòng, giờ đón xe
và thời gian di chuyển, chuyến bay trễ, hủy và hoàn tiền (≥ 24 giờ, dưới 24 giờ, hủy một phần
combo, rút lại yêu cầu), đổi lịch và phí đổi, thanh toán bằng ví, thông tin cần để tra cứu đơn.
**Ngoài phạm vi:** tra cứu một đơn cụ thể, đặt/hủy thật, giá phòng theo ngày, vé máy bay, mọi chủ
đề không liên quan → agent từ chối lịch sự.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Deepgram `nova-2` (`STT_PROVIDER=deepgram`) | `AGENT_LANGUAGE=vi`, `DEEPGRAM_API_KEY` | Streaming, có hỗ trợ tiếng Việt; dùng tín dụng dùng thử của Deepgram vì không dùng key OpenAI |
| LLM | Alibaba Qwen `qwen3.8-flash` qua endpoint tương thích OpenAI của Model Studio (`LLM_BASE_URL` trong `.env`) | `LLM_API_KEY` (key Alibaba), `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300`, `LLM_ENABLE_THINKING` | Có function calling nên gọi được `search_knowledge`; dùng key Alibaba sẵn có; temperature thấp để bám tài liệu chính sách |
| TTS | Cartesia (model mặc định của Pipecat `sonic-3.6`), voice tiếng Việt "Tram - Pleasant Dispatcher" (`882d4b0b-d812-4252-8cd4-fbe25cb09f61`), chọn từ API `GET /voices?language=vi` | `TTS_VOICE` = voice id (UUID), `CARTESIA_API_KEY` | Streaming, hỗ trợ tiếng Việt. Lưu ý: `services.py` không truyền `TTS_SPEED`, `TTS_INSTRUCTIONS` cho Cartesia nên hai biến này không có tác dụng |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Giá trị `VAD_STOP_SECS` chốt theo thí nghiệm mục 4; bật barge-in để khách ngắt khi bot đọc chính sách dài |
| Knowledge base | `knowledge/faq.md`, 20 mục, nguồn: quy tắc nghiệp vụ Vi Vu AI (P-059) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | `KB_MIN_SCORE=0.2` cho retrieval 100% (25/25) với 5/5 câu ngoài phạm vi điểm 0.00; top 3 để LLM thấy cả mục liên quan (vd hủy combo và đổi lịch combo) |

## 3. Grounding và an toàn

- **System prompt** (`src/voice_agent/prompts.py`): luôn trả lời tiếng Việt; không markdown, emoji,
  gạch đầu dòng vì câu trả lời được đọc thành tiếng; tối đa 3 câu ngắn; **mọi câu hỏi kiến thức phải
  gọi `search_knowledge` trước và chỉ dùng thông tin tool trả về**; chào hỏi, cảm ơn thì trả lời tự
  nhiên không gọi tool; nghe không rõ thì hỏi lại một câu ngắn.
- **Khi nào gọi tool:** mọi câu hỏi về chính sách, giá, giờ giấc, quy trình. Mô tả tool cũng yêu cầu
  LLM viết lại câu hỏi thành truy vấn ngắn đủ từ khoá.
- **`found=false`:** tool không trả về đoạn văn nào (`results=[]`), nên LLM không có dữ liệu để bịa;
  prompt bắt nói **nguyên văn** "Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn muốn hỏi điều gì khác không?"
  và cấm tự liệt kê dịch vụ/chủ đề. Lý do: khi thử bằng text với `qwen3.8-flash`, bản prompt cũ ("gợi ý chủ đề khác")
  khiến bot tự gợi ý "vé máy bay, tour du lịch" — những dịch vụ không có trong tài liệu (xem `docs/EVALUATION.md` mục 4).
- **Tránh trả lời ngoài tài liệu:** ngưỡng `KB_MIN_SCORE=0.2`; các n-gram không có trong tài liệu nhận
  IDF cao nhất nên câu ngoài phạm vi (giá vàng, thời tiết, vé máy bay, bóng đá, nấu ăn) đều có điểm 0.00
  (`voice-agent eval`). Persona chỉ mô tả giọng điệu, không chứa kiến thức.
- **Dữ liệu cá nhân:** KB không chứa thông tin khách thật; agent không tra cứu đơn và không hỏi số tài
  khoản ngân hàng (mục cuối KB). Transcript chỉ ghi văn bản (không ghi audio, không ghi key); khi đưa
  trích đoạn vào `docs/EVALUATION.md` phải xoá mã đơn, số điện thoại nếu người thử có đọc.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot. Số đo lấy tự động bằng
`LatencyObserver` (mục 7) rồi tổng hợp bằng `voice-agent latency logs/transcript-<session>.jsonl`;
đối chiếu thêm dòng `TTFB` trong `logs/bot-<preset>-*.log`. Chạy bằng `.\scripts\talk.ps1 -Tuning`: mỗi preset
(`voice-agent talk --list`, định nghĩa trong `src/voice_agent/session.py`) ghi đủ các biến đang thí nghiệm nên
không phụ thuộc `.env`; `voice-agent talk --report` gộp latency và số lần ngắt lời theo preset. Số lần bot
cắt lời người dùng không đo tự động được, phải tự đếm khi nói. Mỗi cấu hình hỏi cùng 5 câu:
(1) "hủy phòng có mất phí không", (2) "xe ra sân bay đón mình lúc nào",
(3) "chỉ hủy xe thôi giữ lại phòng thì hoàn bao nhiêu", (4) "đặt combo được giảm bao nhiêu",
(5) "giá vàng hôm nay bao nhiêu".

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`qwen3.8-flash` thinking mặc định + Deepgram `nova-2` + Cartesia, `VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=300`) | 5.94 (p50 5.64, p90 8.26; 6 lượt) | 0 | 5 / 5 | Phiên 12/12/2026, `logs/transcript-350166cb.jsonl`. Mỗi lượt gọi LLM 2 lần (chọn tool rồi trả lời), mỗi lần TTFB 0.5–1.1s; STT TTFB ~0.45s, TTS TTFB ~0.18s. Câu "chỉ hủy xe … giữ lại phòng" bị VAD tách thành 2 lượt (ngập ngừng > 0.2s) nhưng bot chưa nói chen. STT `nova-2` nghe sai nhiều từ ("hủy phần", "xì", "phèn") nhưng LLM vẫn đoán đúng ý; câu 2 bot hỏi lại để làm rõ |
| 1 | `VAD_STOP_SECS=0.6` | TODO | TODO | TODO / 5 | TODO |
| 2 | `LLM_MAX_TOKENS=150` | TODO | TODO | TODO / 5 | TODO |
| 3 | `LLM_ENABLE_THINKING=false` | TODO | TODO | TODO / 5 | TODO |
| 4 | `LLM_ENABLE_THINKING=false` + `LLM_MODEL=qwen3.6-flash` | TODO | TODO | TODO / 5 | TODO |

Kết luận cấu hình chốt và trade-off: TODO (điền sau khi đo; ghi cấu hình chốt vào mục 2 và `.env`).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Tool trả `found=false` → "Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn muốn hỏi điều gì khác không?" | Retrieval: 5/5 câu ngoài phạm vi `found=false` (`voice-agent eval`). Bằng text với `qwen3.8-flash`: 2/2 câu (giá vàng, vé máy bay) trả đúng câu từ chối. Bằng giọng nói: TODO |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn (quy tắc 6 của system prompt), không đoán | Có (giọng nói, phiên baseline): STT nghe "Xì ra sân bay đón mình lúc nào", bot hỏi lại "Ý bạn là xe đưa đón ra sân bay sẽ đón bạn lúc mấy giờ, đúng không ạ?" rồi trả lời đúng sau khi xác nhận |
| Người dùng ngắt lời | `ALLOW_INTERRUPTIONS=true`: bot dừng phát ngay, nghe câu mới; transcript ghi lượt bot với `interrupted=true` | TODO |
| Provider lỗi 401/429/timeout | `voice-agent check --online` gọi thử từng key cần dùng (`LLM_API_KEY` gọi `/models` của DashScope) để phát hiện key sai/hết quota trước khi chạy; lỗi giữa phiên được Pipecat ghi ra log terminal, người dùng cần kết nối lại | TODO |
| Người dùng im lặng lâu | Chưa xử lý (bài nâng cao D chưa làm): bot chờ, không tự nói; người dùng tự Disconnect | Không áp dụng |

## 6. Reproducibility

- Python 3.12.2 (Windows 11), `pipecat-ai` 1.18.0, cài bằng `python -m pip install -e ".[dev]"`.
- Model: STT Deepgram `nova-2`, LLM Qwen `qwen3.8-flash` (Alibaba Model Studio, endpoint tương thích OpenAI), TTS Cartesia `sonic-3.6` (voice id ghi trong `.env`, không commit). Key: `LLM_API_KEY`, `DEEPGRAM_API_KEY`, `CARTESIA_API_KEY`; không cần `OPENAI_API_KEY`.
- Lệnh: `voice-agent check --online` → `voice-agent run` → mở `http://localhost:7860/client` →
  sau phiên: `voice-agent latency logs/transcript-*.jsonl`. Offline: `voice-agent eval`, `pytest -q`.
- Phần cứng khi đo latency: laptop Intel Core i5-12500H, RAM 16 GB, Windows 11, Chrome 158 (WebRTC tới `localhost`). Mạng / tai nghe: TODO.

## 7. Thay đổi provider: key riêng cho LLM

Thêm biến `LLM_API_KEY` (`config.py`: `llm_key()`, `key_requirements()`) để LLM dùng key Alibaba DashScope
qua `LLM_BASE_URL` trong khi STT/TTS dùng key của Deepgram/Cartesia. Khi có `LLM_API_KEY`, `OPENAI_API_KEY`
chỉ bắt buộc nếu STT hoặc TTS vẫn dùng OpenAI. Test: `tests/test_config.py` (3 test), `tests/test_pipeline.py`.

Thêm `LLM_ENABLE_THINKING` (true/false, trống = mặc định provider): gửi `enable_thinking` qua `extra_body` cho
Qwen3. Model Qwen3 trên Model Studio bật thinking mặc định (phản hồi có `reasoning_content`), làm chậm token đầu;
biến này để so sánh ở mục 4 mà không sửa code. Test: `tests/test_pipeline.py`.

## 8. Bài nâng cao C — Đo latency tự động

- `src/voice_agent/latency.py`:
  - `TurnLatencyTracker` (Python thuần): ghép mốc "người dùng ngừng nói" với "bot bắt đầu nói";
    bỏ qua câu chào (không có lượt người dùng) và huỷ mốc nếu người dùng nói tiếp trước khi bot trả lời.
  - `make_latency_observer()` trả về một `BaseObserver` của Pipecat: lúc ngừng nói =
    `VADUserStoppedSpeakingFrame.timestamp - stop_secs` (VAD chỉ báo dừng sau `VAD_STOP_SECS` im
    lặng, nên trừ lại để không bỏ sót khoảng chờ này); lúc bot nói = lần đẩy đầu tiên của
    `BotStartedSpeakingFrame`. Chỉ xét `first_push` để mỗi frame đi qua nhiều processor chỉ tính một lần.
- `src/voice_agent/bot.py`: đăng ký observer vào `PipelineWorker(observers=[...])`; mỗi lượt ghi
  `{"role": "metric", "text": "turn_latency", "latency_s": ..., "turn": n}` vào transcript và log
  `Turn n latency x.xxs`.
- `voice-agent latency <file|glob>...`: in số lượt, trung bình, p50, p90, max (tự mở rộng glob vì
  PowerShell không làm việc đó).
- Test: `tests/test_latency.py` (7 test: ghép lượt, câu chào, nói tiếp, percentile, đọc JSONL, CLI,
  observer chạy với frame Pipecat thật).
