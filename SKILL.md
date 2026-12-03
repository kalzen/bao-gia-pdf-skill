---
name: bao-gia-pdf
description: Làm BÁO GIÁ chuyên nghiệp ra file PDF (kèm HTML) cho bất kỳ doanh nghiệp, cửa hàng, xưởng, agency, freelancer nào - từ tin nhắn khách, bảng giá Excel, ảnh chụp bảng giá hay vài dòng ghi chú. Bìa theo màu và logo thương hiệu, tổng quan, phạm vi công việc, bảng giá tự tính thành tiền, giảm giá, VAT, tổng bằng chữ tiếng Việt, tiến độ thanh toán, quy trình, điều khoản, thông tin chuyển khoản, ô ký. PDF "an toàn cho điện thoại" (xem đúng trong Zalo, Messenger, Gmail). Không bao giờ tự bịa giá. Dùng skill này mỗi khi người dùng nói "làm báo giá", "báo giá cho khách", "gửi báo giá cho anh/chị X", "lên báo giá PDF", "xuất báo giá", "báo giá thi công / sản phẩm / dịch vụ", "quote", "quotation", kể cả khi họ chỉ dán tin nhắn của khách hoặc gửi file bảng giá.
---

# Báo giá PDF chuyên nghiệp

Biến thông tin rời rạc (tin nhắn khách, bảng giá, ghi chú) thành một báo giá PDF có thương hiệu, tính tiền đúng, gửi khách được ngay.
Dựng bằng `scripts/build_quote.py` (Python + Chrome/Edge chạy ngầm), dữ liệu là một file JSON.

## Dùng với agent nào

Skill theo chuẩn mở Agent Skills: chạy với Claude Code, OpenAI Codex, Gemini CLI, GitHub Copilot (agent mode), Cursor và agent khác đọc được thư mục skill, chạy được lệnh trên máy.
- **Hỏi người dùng**: agent có công cụ hỏi đáp (chọn phương án) thì dùng; không thì hỏi bằng tin nhắn thường, gom câu hỏi một lần.
- **Xem lại PDF bằng mắt**: agent đọc được ảnh thì xuất trang PDF ra PNG rồi xem (bước 5). Agent không xem được ảnh thì gửi file cho người dùng và nhờ họ xem, nói rõ chưa tự kiểm tra hình.
- **Đường dẫn**: `<skill>` là thư mục chứa file SKILL.md này (ví dụ `~/.agents/skills/bao-gia-pdf` hoặc `~/.claude/skills/bao-gia-pdf`).

## Nguyên tắc không đổi
1. **Không bịa giá, số lượng, thời gian, cam kết.** Thiếu giá thì để `"price": null` (PDF hiện [Chờ báo giá], tổng hiện [Chờ đủ giá]) và báo người dùng.
2. **Số liệu của khách lấy đúng nguồn**: kích thước, số lượng, địa chỉ trong tin nhắn của khách. Chỗ nào agent suy ra thì nói rõ là suy ra.
3. **Thông tin bên bán** (tên pháp lý, MST, địa chỉ, tài khoản ngân hàng) chỉ lấy từ người dùng hoặc file hồ sơ họ đưa. Không tra trên mạng rồi tự điền tài khoản ngân hàng.
4. Không ghi lời hứa kết quả kiểu "tăng 50% doanh thu". Quà tặng, ưu đãi phải ghi rõ điều kiện.

## Quy trình

1. **Gom thông tin có sẵn**: đọc mọi thứ người dùng đưa (tin nhắn khách dán vào, file Excel/CSV bảng giá, ảnh chụp bảng giá, báo giá cũ, ghi chú). Kiểm tra trong thư mục làm việc có `seller.json` (hồ sơ bên bán đã lưu lần trước) không.
2. **Hỏi phần còn thiếu** theo `references/intake.md`. Hỏi một lần, chỉ những gì bắt buộc: tên khách, các hạng mục + đơn giá, VAT. Những thứ khác có mặc định hợp lý.
   Lần đầu dùng: hỏi hồ sơ bên bán (tên pháp lý, thương hiệu, logo, MST, địa chỉ, điện thoại, email, website, người đại diện, tài khoản ngân hàng, màu thương hiệu) rồi **lưu `seller.json`** cạnh báo giá để lần sau không hỏi lại.
3. **Viết file JSON** theo `references/schema.md` (mẫu đầy đủ: `assets/example.json`). Đặt tên `bao-gia/<so-bao-gia>-<ten-khach>.json` trong thư mục làm việc của người dùng.
   - Phần chữ (tiêu đề, đoạn mở, phạm vi công việc, quy trình, điều khoản) agent viết theo ngành của người dùng, theo `references/writing.md`: ngắn, cụ thể, dùng đúng số liệu khách đưa.
   - Số báo giá: nếu người dùng chưa có quy ước, dùng `BG-<năm>-<số thứ tự 3 chữ số>`, đếm tiếp từ các file trong thư mục `bao-gia/`.
4. **Chạy**:
   ```bash
   python <skill>/scripts/build_quote.py bao-gia/<file>.json bao-gia/out
   ```
   Script kiểm tra dữ liệu (thiếu tên khách, đợt thanh toán không cộng đủ 100%…) và in tổng thanh toán. Lỗi thì sửa JSON rồi chạy lại.
   Thiếu thư viện làm phẳng PDF thì cài: `pip install pymupdf pillow` (không cài vẫn ra PDF vector).
5. **Tự kiểm tra**:
   - Đối chiếu tổng tiền script in ra với phép tính tay: tổng các dòng, trừ giảm giá, cộng VAT.
   - Xuất trang ra ảnh và xem: không chữ bị cắt, bảng giá không vỡ, ô ký nằm trọn một trang.
     ```bash
     python -c "import fitz,sys; d=fitz.open(sys.argv[1]); [p.get_pixmap(dpi=80).save(f'{sys.argv[1]}-p{i+1}.png') for i,p in enumerate(d)]" bao-gia/out/<file>.pdf
     ```
6. **Giao file**: gửi đường dẫn PDF, tóm tắt tổng tiền và liệt kê những chỗ còn để trống hoặc agent đã giả định (giá chờ, VAT, điều kiện thanh toán). Nhắc người dùng đọc lại trước khi gửi khách.

## Sửa và làm lại
- Khách xin bớt giá, thêm hạng mục: sửa JSON, tăng phiên bản trong số báo giá (`BG-2026-015-v2`) để không lẫn bản cũ, chạy lại.
- Một khách nhiều phương án: mỗi phương án một file JSON và một số báo giá riêng.
- Cần bản in sắc nét: thêm `--keep-vector` (giữ thêm bản vector). Gửi khách qua Zalo/Messenger vẫn dùng bản mặc định.

## Bẫy đã gặp
- Phông Be Vietnam Pro tải từ Google Fonts nên cần Internet; mất mạng Chrome tự dùng Segoe UI/Arial (vẫn đủ dấu).
- Không thấy Chrome: đặt biến môi trường `CHROME_PATH` tới file chạy Chrome/Edge/Chromium.
- In tiếng Việt từ Python trên Windows lỗi `cp1252`: đặt `PYTHONIOENCODING=utf-8`.
- Hạng mục quá dài làm bảng giá sang trang: rút mô tả còn một dòng, chi tiết đưa vào `sections`.
- Tiền ngoại tệ: đặt `quote.currency` (ví dụ "USD"); dòng "Bằng chữ" chỉ hiện với tiền đồng.
