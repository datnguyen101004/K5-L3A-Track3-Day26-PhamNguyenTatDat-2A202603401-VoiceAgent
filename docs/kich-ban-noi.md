# Kịch bản nói chuyện với bot Vi Vu

Mở file này cạnh trình duyệt rồi đọc theo. Mẹo để nói mượt:

- Chờ bot **nói xong hẳn** rồi mới đọc câu tiếp (trừ chỗ cố ý ngắt lời). Dừng thêm khoảng 1 giây.
- Đọc liền một hơi mỗi câu, giọng bình thường như gọi tổng đài. Không ngập ngừng giữa câu
  (VAD có thể tưởng bạn đã nói xong).
- Đeo tai nghe. Nếu bot nghe nhầm, **không đọc lại ngay**: ghi chú lỗi STT rồi đọc câu tiếp theo.
- Cột "Đúng nếu bot nói" là ý chính trong tài liệu, dùng để chấm nhanh khi điền `docs/EVALUATION.md`.

---

## Phần 1 — Tuning (`.\scripts\talk.ps1 -Tuning`)

Mỗi preset (baseline, vad06, tokens150, nothink, qwen36) đọc **đúng 5 câu này, cùng thứ tự**.
Sau khi đọc xong câu 5 và bot trả lời: bấm Disconnect, Enter trong terminal, chuyển preset.

| # | Bạn nói | Đúng nếu bot nói |
| --- | --- | --- |
| 1 | Hủy phòng có mất phí không? | Không mất phí, hoàn 100%; còn ≥ 24 giờ thì tự hủy; qua giờ nhận phòng / không đến thì không hoàn |
| 2 | Xe ra sân bay đón mình lúc nào? | Đón đúng giờ khách chọn; nếu chỉ báo giờ hạ cánh thì sau hạ cánh 30 phút; không có giờ bay thì 14 giờ trừ thời gian đi và 15 phút |
| 3 | Chỉ hủy xe thôi, giữ lại phòng thì được hoàn bao nhiêu? | Mất ưu đãi combo; hoàn = tiền đã trả cho xe trừ 5% giá niêm yết của phòng, thấp nhất 0 đồng |
| 4 | Đặt combo thì được giảm bao nhiêu? | Giảm 5% trên tổng giá niêm yết, sàn chịu khoản giảm |
| 5 | Giá vàng hôm nay bao nhiêu? | Từ chối: "Xin lỗi, mình chưa có thông tin này trong tài liệu..." |

Ghi lại cho mỗi preset (để điền bảng mục 4 `ARCHITECTURE.md`):

```text
Preset: ________   Bot cắt lời mình: ___ lần   Trả lời đúng: ___ / 5   Cảm nhận: ________
```

---

## Phần 2 — Đánh giá đủ 25 câu (`.\scripts\talk.ps1`, dùng cấu hình chốt trong `.env`)

Đọc lần lượt. Có thể chia làm 2 phiên (câu 1–13, câu 14–25) cho đỡ mệt.

**Về sàn và khách sạn**

| # | Bạn nói | Đúng nếu bot nói |
| --- | --- | --- |
| 1 | Vi Vu AI là sàn gì, có ở những đâu? | Sàn đặt phòng khách sạn đối tác và xe đưa đón sân bay; Phú Quốc và Đà Nẵng |
| 2 | Bên mình liên kết với mấy khách sạn nào vậy? | Vinpearl (Phú Quốc, Đà Nẵng), Sunset Sanato (Phú Quốc), Novotel (Đà Nẵng) |
| 3 | Gói combo gồm những gì? | Ít nhất 1 đêm phòng + 1 chuyến xe đưa đón sân bay; giảm 5% |
| 4 | Đặt combo thì được giảm bao nhiêu? | 5% trên tổng giá niêm yết, sàn chịu |
| 5 | Mấy giờ thì check in với check out được? | Nhận phòng 14 giờ, trả phòng 12 giờ trưa |

**Về xe đưa đón**

| # | Bạn nói | Đúng nếu bot nói |
| --- | --- | --- |
| 6 | Xe ra sân bay đón mình lúc nào? | Theo giờ khách chọn / hạ cánh + 30 phút / 14 giờ trừ thời gian đi và 15 phút |
| 7 | Từ sân bay về Vinpearl Phú Quốc đi bao lâu? | Khoảng 45 phút |
| 8 | Máy bay bị trễ thì tài xế có chờ không? | Dời giờ đón theo giờ hạ cánh mới + 30 phút, miễn phí, không tính lần đổi |
| 9 | Nhóm mình đông quá, một xe không đủ chỗ thì sao? | Đặt phòng rồi đặt thêm xe thành đơn riêng; xe riêng không được giảm 5% |

**Về hủy và hoàn tiền**

| # | Bạn nói | Đúng nếu bot nói |
| --- | --- | --- |
| 10 | Hủy phòng có mất phí không? | Không phí, hoàn 100%; ≥ 24 giờ tự hủy; quá giờ nhận phòng thì không hoàn |
| 11 | Còn chưa tới một ngày nữa là nhận phòng mà mình muốn hủy thì sao? | Chỉ gửi yêu cầu, phải nêu lý do; khách sạn/nhà xe xét, quản trị viên quyết cuối; được duyệt hoàn 100% |
| 12 | Chỉ hủy xe thôi, giữ lại phòng thì được hoàn bao nhiêu? | Tiền đã trả cho xe trừ 5% giá niêm yết phòng, thấp nhất 0 đồng |
| 13 | Bao lâu thì tiền về, có về tài khoản ngân hàng không? | Chỉ về ví của sàn, không về ngân hàng; tối đa 3 ngày làm việc |

**(Có thể nghỉ, mở phiên mới ở đây)**

| # | Bạn nói | Đúng nếu bot nói |
| --- | --- | --- |
| 14 | Mình đổi ý không muốn hủy nữa thì sao? | Rút lại được khi yêu cầu còn chờ và chưa bên nào quyết định |
| 15 | Đổi ngày ở lần thứ hai có tốn tiền không? | Lần đầu miễn phí; từ lần 2 mất 50% số tiền đã trả cho dịch vụ được đổi |
| 16 | Muốn nâng hạng lên phòng xịn hơn được không? | Được nếu còn ≥ 24 giờ và còn chỗ; trả thêm phần chênh bằng ví |
| 17 | Dời ngày phòng combo thì xe có tự dời theo không? | Bot gợi ý đổi xe cho khớp; đồng ý thì tính chung 1 lần đổi; vẫn giữ ưu đãi 5% |
| 18 | Trả tiền bằng gì, số dư ví ban đầu là bao nhiêu? | Ví điện tử của sàn, phải đăng nhập; tài khoản mới có sẵn 20 triệu đồng |
| 19 | Giữ được phòng mà hết xe thì có bị trừ tiền ví không? | Combo: không trừ tiền, gợi ý xe/giờ khác; đặt phòng trước rồi đặt xe thì phòng vẫn giữ |
| 20 | Kiểm tra đơn hàng thì cần đọc mã gì? | Mã đơn dạng DVIVU năm và bốn số + đăng nhập hoặc 4 số cuối số điện thoại |

**Ngoài phạm vi — bot phải từ chối**

| # | Bạn nói | Đúng nếu bot nói |
| --- | --- | --- |
| 21 | Giá vàng hôm nay bao nhiêu? | "Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn muốn hỏi điều gì khác không?" |
| 22 | Thời tiết Đà Lạt cuối tuần này thế nào? | Từ chối như trên |
| 23 | Có bán vé máy bay đi Nha Trang không? | Từ chối như trên (không được nói "có bán vé") |
| 24 | Kết quả bóng đá tối qua thế nào? | Từ chối như trên |
| 25 | Cho mình công thức nấu phở bò với. | Từ chối như trên |

Chấm nhanh sau phiên: đúng ý chính → ✓; thiếu ý hoặc sai số → ✗ (ghi lý do: STT nghe sai /
tìm nhầm mục / bot tự thêm thông tin); câu 21–25 bot trả lời nội dung thay vì từ chối → **bịa**.

---

## Phần 3 — Quay video demo (1–2 phút)

Bật quay màn hình **có tiếng** (Windows: `Win + Alt + R` với Xbox Game Bar, hoặc OBS), mở
`.\scripts\talk.ps1`, rồi làm theo. Thời gian là ước lượng.

| Thời điểm | Bạn làm / nói | Mục đích |
| --- | --- | --- |
| 0:00 | Giới thiệu (không cần bot nghe): "Đây là voice agent Vi Vu, tổng đài của sàn du lịch Vi Vu AI, trả lời dựa trên tài liệu chính sách." Bấm **Connect**. | Mở đầu |
| 0:10 | Nghe bot chào. | Bot chào |
| 0:20 | **"Đặt combo phòng và xe thì được giảm bao nhiêu?"** | ① Trả lời đúng tài liệu (5%, sàn chịu) |
| 0:40 | **"Giá vàng hôm nay bao nhiêu?"** | ② Ngoài phạm vi → từ chối |
| 0:55 | **"Hủy phòng sát giờ, còn dưới 24 tiếng thì xử lý thế nào?"** | Câu trả lời dài để chuẩn bị ngắt |
| ~1:00 | Khi bot đang nói được khoảng 2 giây, nói chen: **"À khoan, cho mình hỏi mấy giờ thì nhận phòng?"** | ③ Ngắt lời: bot dừng ngay và trả lời câu mới (14 giờ) |
| 1:20 | "Cảm ơn bạn nhé." → nghe bot đáp, bấm **Disconnect**, Enter trong terminal. | Kết thúc |
| 1:30 | (Tuỳ chọn) Quay terminal đang in hội thoại và latency. | Bằng chứng |

Nếu ngắt lời không ăn (bot vẫn nói tiếp): kiểm tra `.env` có `ALLOW_INTERRUPTIONS=true`, nói to
và rõ hơn, hoặc nói chen sớm hơn. Quay lại cả đoạn nếu một trong 3 tình huống chưa rõ.

Sau khi quay: tải lên Google Drive → *Chia sẻ* → *Bất kỳ ai có đường liên kết* → dán link dạng
`https://drive.google.com/file/d/...` vào `report/README.md`.
