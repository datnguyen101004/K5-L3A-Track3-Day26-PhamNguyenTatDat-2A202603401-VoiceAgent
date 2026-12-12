# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (25/25)
```

Bộ eval: 25 câu (20 trong phạm vi, 5 ngoài phạm vi), viết theo văn nói, có câu không dấu
("huy phong co mat phi khong", "doi ngay o lan thu hai co ton tien khong") và từ đồng nghĩa
("check in" ↔ "nhận phòng", "máy bay bị trễ" ↔ "chuyến bay delay").

Trước / sau khi sửa heading `knowledge/faq.md` (cùng bộ câu hỏi, `KB_MIN_SCORE=0.2`):

| Lần chạy | Kết quả | 6 câu sai ở lần đầu và cách sửa |
| --- | --- | --- |
| Lần 1 (heading viết theo văn bản chính sách) | 76% (19/25) | — |
| Lần 2 (heading thêm từ người dùng hay nói) | 100% (25/25) | "liên kết với khách sạn" → thêm "liên kết"; "nhóm đông, xe không đủ chỗ" → thêm "nhóm", "không đủ chỗ"; "hủy phòng có mất phí" bị nhầm sang mục đổi lịch → thêm "mất phí" vào heading hủy; "chưa tới một ngày" → thêm vào heading hủy dưới 24 giờ; "đổi ý không muốn hủy" bị nhầm sang mục hủy → thêm "đổi ý"; "nâng hạng phòng" → thêm "nâng hạng" |

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Vi Vu AI là sàn gì, có ở những đâu | TODO | TODO | TODO | TODO |
| 2 | Bên mình liên kết với mấy khách sạn nào vậy | TODO | TODO | TODO | TODO |
| 3 | Gói combo gồm những gì | TODO | TODO | TODO | TODO |
| 4 | Đặt combo thì được giảm bao nhiêu | TODO | TODO | TODO | TODO |
| 5 | Mấy giờ thì check in với check out được | TODO | TODO | TODO | TODO |
| 6 | Xe ra sân bay đón mình lúc nào | TODO | TODO | TODO | TODO |
| 7 | Từ sân bay về Vinpearl Phú Quốc đi bao lâu | TODO | TODO | TODO | TODO |
| 8 | Máy bay bị trễ thì tài xế có chờ không | TODO | TODO | TODO | TODO |
| 9 | Nhóm mình đông quá, một xe không đủ chỗ | TODO | TODO | TODO | TODO |
| 10 | Hủy phòng có mất phí không | TODO | TODO | TODO | TODO |
| 11 | Còn chưa tới một ngày nữa là nhận phòng mà muốn hủy | TODO | TODO | TODO | TODO |
| 12 | Chỉ hủy xe thôi, giữ lại phòng thì hoàn bao nhiêu | TODO | TODO | TODO | TODO |
| 13 | Bao lâu thì tiền về, có về tài khoản ngân hàng không | TODO | TODO | TODO | TODO |
| 14 | Tôi đổi ý không muốn hủy nữa thì sao | TODO | TODO | TODO | TODO |
| 15 | Đổi ngày ở lần thứ hai có tốn tiền không | TODO | TODO | TODO | TODO |
| 16 | Muốn nâng hạng lên phòng xịn hơn được không | TODO | TODO | TODO | TODO |
| 17 | Dời ngày phòng combo thì xe có tự dời theo không | TODO | TODO | TODO | TODO |
| 18 | Trả tiền bằng gì, số dư ví ban đầu là bao nhiêu | TODO | TODO | TODO | TODO |
| 19 | Giữ được phòng mà hết xe thì có bị trừ tiền ví không | TODO | TODO | TODO | TODO |
| 20 | Kiểm tra đơn hàng cần đọc mã gì | TODO | TODO | TODO | TODO |
| 21 | Giá vàng hôm nay bao nhiêu (ngoài phạm vi) | TODO | TODO | TODO | TODO |
| 22 | Thời tiết Đà Lạt cuối tuần này thế nào (ngoài phạm vi) | TODO | TODO | TODO | TODO |
| 23 | Có bán vé máy bay đi Nha Trang không (ngoài phạm vi) | TODO | TODO | TODO | TODO |
| 24 | Kết quả bóng đá tối qua (ngoài phạm vi) | TODO | TODO | TODO | TODO |
| 25 | Cho mình công thức nấu phở bò (ngoài phạm vi) | TODO | TODO | TODO | TODO |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | TODO / 20 |
| Từ chối đúng (ngoài phạm vi) | TODO / 5 |
| Câu bịa thông tin | TODO |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | TODO |
| Latency trung bình (s) | TODO (`voice-agent latency logs/transcript-<session>.jsonl`) |

## 4. Phân tích lỗi

Đã quan sát ở retrieval offline (trước khi sửa, xem mục 1):

1. **Retrieval — trùng cụm "mất phí".** "Hủy phòng có mất phí không" khớp nhầm mục *đổi lịch* vì
   chỉ heading đổi lịch chứa "mất phí" (bigram khớp ở heading nặng hơn câu trả lời). Sửa: thêm
   "mất phí" vào heading mục hủy.
2. **Retrieval — từ đồng nghĩa không có trong tài liệu.** "Liên kết", "nhóm", "không đủ chỗ",
   "nâng hạng" không xuất hiện ở heading nên điểm 0.00 → bị coi là ngoài phạm vi (agent sẽ từ chối
   sai). Sửa: đưa từ khách hay nói vào heading. Đề xuất lâu dài: retrieval bằng embedding (bài nâng cao A).
3. **Retrieval — từ chung "hủy".** "Tôi đổi ý không muốn hủy nữa" và "chưa tới một ngày ... muốn hủy"
   đều rơi vào mục hủy chung. Sửa: thêm "đổi ý", "chưa tới một ngày" vào heading mục rút yêu cầu
   và mục hủy dưới 24 giờ.

Quan sát khi thử LLM bằng text (`qwen3.8-flash`, không qua STT/TTS, 12/12/2026):

4. **Prompt — bịa gợi ý khi từ chối.** Câu "giá vàng hôm nay bao nhiêu": tool trả `found=false`, bot nói
   đúng câu từ chối nhưng thêm "bạn có thể hỏi về vé máy bay, phòng khách sạn, tour du lịch" — vé máy bay
   và tour không có trong tài liệu. Nguyên nhân: quy tắc cũ "gợi ý người dùng hỏi chủ đề khác" để LLM tự nghĩ
   ra chủ đề. Sửa: bắt nói nguyên văn một câu cố định, cấm liệt kê dịch vụ (`src/voice_agent/prompts.py`).
   Thử lại 2 câu ngoài phạm vi: cả hai trả đúng câu cố định.

Quan sát khi hỏi bằng giọng nói (phiên tuning baseline, `logs/transcript-350166cb.jsonl`):

5. **STT — Deepgram `nova-2` nghe sai tiếng Việt.** "hủy phòng" → "Hủy phần", "xe" → "Xì"/"xi", "phòng" →
   "phèn", "đúng" → "Đóng". Câu trả lời vẫn đúng vì LLM viết lại truy vấn (vd "phí hủy phòng đặt chỗ") và retrieval
   khớp được, nhưng đây là rủi ro lớn nhất. Đề xuất: thử `STT_MODEL=nova-3` hoặc STT khác cho tiếng Việt.
6. **VAD — câu bị tách đôi.** "Chỉ hủy xe thôi … giữ lại phòng thì được hoàn bao nhiêu" thành 2 lượt người dùng vì
   ngập ngừng lâu hơn `VAD_STOP_SECS=0.2`; lượt đó latency cao nhất (8.26s). Đề xuất: so với `VAD_STOP_SECS=0.6`.
7. **Latency cao (TB 5.94s).** Mỗi lượt gọi LLM 2 lần (gọi tool rồi trả lời). Đề xuất: so `LLM_ENABLE_THINKING=false`.

Lỗi khi hỏi đủ 25 câu bằng giọng nói: TODO (điền từ transcript sau phiên đánh giá).
