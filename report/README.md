# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Phạm Nguyễn Tất Đạt — 2A202603401
- Lớp (L3A / L3B): L3A
- Domain đã chọn: Tổng đài giọng nói chăm sóc khách hàng của sàn du lịch Vi Vu AI (đặt phòng,
  combo phòng + xe đưa đón sân bay, hủy, đổi lịch, hoàn tiền — Phú Quốc và Đà Nẵng)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1sOwp7RHEeOSqJu1i6Bbqa9SNUyXhQnvH/view?usp=sharing

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Claude Opus 5.5) | Viết lại quy tắc nghiệp vụ Vi Vu AI (dự án P-059) thành `knowledge/faq.md`; soạn `eval/questions.json`; chỉnh heading KB theo kết quả `voice-agent eval`; viết bài nâng cao C (`src/voice_agent/latency.py`, lệnh `voice-agent latency`, `tests/test_latency.py`); thêm `LLM_API_KEY` / `LLM_ENABLE_THINKING` để chạy Qwen (Alibaba) + Deepgram + Cartesia; sửa prompt từ chối; viết lệnh `voice-agent talk`, `scripts/talk.ps1` và kịch bản `docs/kich-ban-noi.md`; soạn phần mô tả và phân tích log trong `ARCHITECTURE.md`, `docs/EVALUATION.md` |
| — | Số liệu latency, transcript và kết quả đánh giá bằng giọng nói do người nộp tự đo khi chạy `voice-agent run`, không do AI tạo |
