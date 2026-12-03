---
name: bao-gia-pdf
description: Làm BÁO GIÁ chuyên nghiệp nhiều trang ra file PDF (kèm HTML) cho bất kỳ doanh nghiệp, cửa hàng, xưởng, đội thi công, agency, freelancer nào - kể cả khi chưa có mẫu báo giá hay bảng giá gọn: skill tự phỏng vấn từng vòng để lấy đủ thông tin, dùng logo và ảnh thật của người dùng, thiếu ảnh thì tạo ảnh minh họa bằng AI (công cụ tạo ảnh của agent hoặc Codex CLI). Báo giá có bìa ảnh lớn theo logo và màu thương hiệu, trang hiểu nhu cầu, nhiều dịch vụ có ảnh và phạm vi, giai đoạn triển khai có biểu đồ tiến độ, bảng giá chi tiết nhóm theo dịch vụ tự tính chiết khấu, VAT, tổng bằng chữ tiếng Việt, đợt thanh toán gắn giai đoạn, điều khoản, chuyển khoản, ô ký. PDF xem đúng trong Zalo, Messenger, Gmail. Không bao giờ tự bịa giá. Dùng skill này mỗi khi người dùng nói "làm báo giá", "báo giá cho khách", "gửi báo giá cho anh/chị X", "lên báo giá PDF", "xuất báo giá", "báo giá thi công / nội thất / sự kiện / dịch vụ / sản phẩm", "quote", "quotation", kể cả khi họ chỉ dán tin nhắn của khách hoặc gửi file bảng giá.
---

# Báo giá PDF chuyên nghiệp

Từ vài dòng nhu cầu của khách ra một báo giá nhiều trang có hình ảnh, nhiều dịch vụ, giai đoạn triển khai và bảng giá tính đúng.
Dữ liệu là một file JSON (`references/schema.md`); `scripts/build_quote.py` dựng HTML và in PDF bằng Chrome/Edge.

## Dùng với agent nào

Skill theo chuẩn mở Agent Skills: chạy với Claude Code, OpenAI Codex, Gemini CLI, GitHub Copilot (agent mode), Cursor và agent khác đọc được thư mục skill, chạy được lệnh trên máy.
- **Hỏi người dùng**: có công cụ hỏi dạng chọn phương án thì dùng cho câu có lựa chọn; không thì hỏi bằng tin nhắn, đánh số câu.
- **Tạo ảnh, logo tạm**: có công cụ tạo ảnh riêng thì dùng; không có thì `scripts/gen_image.py` (gọi Codex CLI); không có cả hai thì dùng ảnh người dùng gửi hoặc bỏ ảnh (bố cục tự thay bằng ô màu). Xem `references/visuals.md`.
- **Xem lại bằng mắt**: agent đọc được ảnh thì xuất trang PDF ra PNG để xem (bước 7). Không đọc được thì nhờ người dùng xem và nói rõ chưa tự kiểm tra hình.
- `<skill>` là thư mục chứa file SKILL.md này (ví dụ `~/.agents/skills/bao-gia-pdf` hoặc `~/.claude/skills/bao-gia-pdf`).

## Nguyên tắc không đổi
1. **Không bịa giá, khối lượng, thời gian, cam kết.** Thiếu giá thì `"price": null` (PDF hiện [Chờ báo giá]) và báo người dùng.
2. **Thông tin pháp lý và tài khoản ngân hàng** chỉ lấy từ người dùng. Không tra mạng rồi tự điền.
3. **Không viết điểm mạnh, bảo hành, chứng nhận người dùng chưa nói.** Phần "Vì sao chọn" chỉ dùng điều người dùng xác nhận.
4. Ảnh AI là ảnh minh họa, không giới thiệu như công trình thật. Không dùng ảnh mạng không rõ bản quyền.
5. Không hứa kết quả kiểu "tăng 50% doanh thu". Quà tặng, ưu đãi ghi rõ điều kiện.

## Quy trình

1. **Gom thông tin có sẵn**: tin nhắn khách, bảng giá (Excel/CSV/ảnh), báo giá cũ, website, ghi chú. Tìm `seller.json` trong thư mục làm việc (hồ sơ bên bán đã lưu).
2. **Phỏng vấn theo `references/intake.md`**: 5 vòng (bên bán → khách và nhu cầu → dịch vụ và hạng mục → triển khai và thanh toán → điều khoản). Bỏ qua câu đã có câu trả lời. Người dùng chưa có gì thì đi đủ 5 vòng; lần sau chỉ còn vòng 2-5. Lưu hồ sơ bên bán vào `seller.json` ngay sau vòng 1.
3. **Hình ảnh** theo `references/visuals.md`: hỏi ảnh thật trước; người dùng đồng ý thì tạo logo tạm (nếu chưa có logo), ảnh bìa, ảnh hiện trạng (tùy chọn) và mỗi dịch vụ một ảnh. Tạo tuần tự, xem lại từng ảnh, ảnh lỗi thì tạo lại. Gửi logo tạm cho người dùng duyệt trước khi dùng.
4. **Viết file JSON** `bao-gia/<so-bao-gia>-<ten-khach>.json` theo `references/schema.md`, phần chữ theo `references/writing.md`. Ảnh để ở `bao-gia/img/`.
   - Số báo giá: theo quy ước người dùng, mặc định `<MÃ>-<năm>-<số thứ tự 3 chữ số>`, đếm tiếp các file trong `bao-gia/`.
5. **Kiểm tra độ đủ**: `python <skill>/scripts/build_quote.py bao-gia/<file>.json --check`. Còn mục thiếu thì hỏi nốt người dùng (hoặc ghi vào danh sách cần xác nhận nếu họ chấp nhận để trống).
6. **Dựng**: `python <skill>/scripts/build_quote.py bao-gia/<file>.json bao-gia/out`. Script báo lỗi dữ liệu (đợt thanh toán không đủ 100%, đợt gắn giai đoạn không tồn tại…) và in tổng từng dịch vụ, tạm tính, giảm, VAT, tổng.
   Thiếu thư viện thì `pip install pymupdf pillow` (không cài vẫn ra PDF vector).
7. **Tự kiểm tra**:
   - Cộng tay tổng từng dịch vụ, tạm tính, giảm giá, VAT, tổng; so với số script in ra.
   - Xuất trang ra ảnh và xem từng trang: ảnh đúng chỗ, chữ không bị cắt, bảng giá không vỡ, biểu đồ tiến độ đúng tuần, ô ký trọn một trang.
     ```bash
     python -c "import fitz,sys; d=fitz.open(sys.argv[1]); [p.get_pixmap(dpi=70).save(f'{sys.argv[1]}-p{i+1}.png') for i,p in enumerate(d)]" bao-gia/out/<file>.pdf
     ```
8. **Giao file**: đường dẫn PDF, tóm tắt tổng tiền theo dịch vụ, tiến độ, các đợt thanh toán, và danh sách chỗ đang dùng mặc định, ảnh minh họa AI, hoặc còn chờ. Nhắc đọc lại trước khi gửi khách.

## Sửa và làm lại
- Khách xin bớt giá, thêm hạng mục: sửa JSON, thêm hậu tố phiên bản vào số báo giá (`-v2`), dựng lại.
- Nhiều phương án (tiết kiệm / tiêu chuẩn / cao cấp): mỗi phương án một file JSON, một số báo giá.
- Báo giá đơn giản (vài dòng hàng): bỏ `services`, `phases`, dùng `items`; báo giá còn 3 trang.
- Bản in sắc nét: thêm `--keep-vector`. Gửi qua Zalo/Messenger dùng bản mặc định.

## Bẫy đã gặp
- Codex báo model không hỗ trợ khi tạo ảnh: cấu hình Codex của máy đang ghim model khác; đặt `CODEX_IMAGE_MODEL`.
- Phông Be Vietnam Pro tải từ Google Fonts (cần Internet); mất mạng thì dùng Segoe UI/Arial.
- Không thấy Chrome: đặt `CHROME_PATH`.
- In tiếng Việt từ Python trên Windows lỗi `cp1252`: đặt `PYTHONIOENCODING=utf-8`.
- Tên hạng mục dài làm bảng xấu: tên ngắn, quy cách để vào `desc` một dòng.
- Màu `theme.color` quá sáng làm chữ trắng khó đọc: dùng màu đậm, màu sáng để làm `accent`.
- Tiền ngoại tệ: đặt `quote.currency`; dòng "Bằng chữ" chỉ hiện với tiền đồng.
