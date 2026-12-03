# Phỏng vấn thu thập thông tin

Mục tiêu: người dùng **chưa có gì** (chưa có logo, chưa có mẫu báo giá, chỉ biết mình bán gì) vẫn ra được một báo giá chuẩn. Agent dẫn dắt theo 5 vòng, mỗi vòng một lượt hỏi gọn.

## Cách hỏi
- **Đọc trước, hỏi sau**: tin nhắn khách, bảng giá, báo giá cũ, website, `seller.json` đã có thì lấy từ đó, chỉ hỏi phần còn trống.
- Agent có công cụ hỏi dạng chọn phương án (ví dụ AskUserQuestion, menu chọn) thì dùng cho câu có lựa chọn (VAT, thanh toán, phong cách). Không có thì hỏi bằng tin nhắn, đánh số câu để người dùng trả lời nhanh.
- Mỗi vòng tối đa 6-8 câu. Câu nào có mặc định thì ghi kèm mặc định, người dùng chỉ cần "ok".
- Người dùng trả lời "chưa có", "chưa biết": dùng mặc định hoặc để ô chờ, ghi vào danh sách "cần xác nhận" khi giao file. **Riêng giá thì không bao giờ tự điền.**
- Sau mỗi vòng, tóm tắt lại những gì đã hiểu trong 3-5 dòng trước khi sang vòng sau.
- Ghi dữ liệu dần vào file JSON; cuối cùng chạy `build_quote.py <file> --check` để xem còn thiếu gì, hỏi nốt.

## Vòng 1 · Bên bán (lần đầu, lưu `seller.json` để lần sau bỏ qua)
1. Tên công ty theo giấy phép kinh doanh, tên thương hiệu dùng với khách (nếu khác)?
2. Bạn làm lĩnh vực gì, một câu mô tả ngắn (dùng làm dòng tagline dưới logo)?
3. Mã số thuế, địa chỉ, điện thoại, email, website?
4. Ai ký báo giá, chức danh gì?
5. Tài khoản nhận tiền: ngân hàng, số tài khoản, chủ tài khoản? (có thể bỏ qua)
6. **Logo**: có sẵn file không? Nếu chưa có: "Mình tạo logo tạm nhé?" và hỏi màu yêu thích hoặc 2-3 tính từ thương hiệu (ấm áp, sang trọng, trẻ trung…). Xem `visuals.md`.
7. Màu thương hiệu (mã màu hoặc mô tả)? Mặc định lấy từ logo.
8. 3-4 điểm mạnh thật của bạn để đưa vào phần "Vì sao chọn" (năm kinh nghiệm, xưởng riêng, bảo hành…). Không có thì bỏ phần này.

## Vòng 2 · Khách hàng và nhu cầu
1. Tên khách (công ty hoặc cá nhân), người liên hệ, điện thoại, email, địa chỉ, MST nếu cần xuất hóa đơn công ty?
2. Khách cần làm gì, ở đâu, quy mô bao nhiêu (diện tích, số lượng, số người, số trang…)?
3. Hiện trạng hoặc bối cảnh (đang có gì, vấn đề gì)? Có ảnh hiện trạng không?
4. Khách nhấn mạnh điều gì: hạn chót, ngân sách, phong cách, chất lượng?
5. Báo giá cần gửi khi nào?

## Vòng 3 · Dịch vụ và hạng mục
1. Gói này gồm những dịch vụ lớn nào? (mỗi dịch vụ thành một phần có ảnh minh họa, ví dụ: Thiết kế / Sản xuất / Lắp đặt)
2. Với mỗi dịch vụ: gồm những việc gì, bàn giao gì cho khách?
3. Hạng mục chi tiết: tên, quy cách (vật liệu, kích thước, thông số), đơn vị tính, khối lượng.
4. Đơn giá từng hạng mục (hoặc file bảng giá). Hạng mục nào tặng, giảm giá, hay để khách tự chọn (tùy chọn)?
5. Ảnh minh họa dịch vụ: có ảnh công trình/sản phẩm thật không? Nếu không, mình tạo ảnh minh họa (ghi "ảnh minh họa").

## Vòng 4 · Triển khai và thanh toán
1. Công việc chia mấy giai đoạn, mỗi giai đoạn làm gì, kéo dài bao lâu (tính theo ngày hay tuần)?
2. Giai đoạn nào chạy song song?
3. Thanh toán mấy đợt, mỗi đợt bao nhiêu phần trăm, gắn với giai đoạn nào? Gợi ý theo ngành: thi công 30-50-20, dịch vụ trọn gói 50-50, bán hàng 100% khi giao.
4. VAT: giá đã gồm VAT, cộng 8%/10%, hay không xuất hóa đơn? (không tự chọn)
5. Ưu đãi cho khách này (phần trăm hoặc số tiền, điều kiện)?

## Vòng 5 · Điều khoản và trình bày
1. Hiệu lực báo giá (mặc định 15 ngày)?
2. Bảo hành: thời hạn, phạm vi, trường hợp không bảo hành?
3. Những gì **chưa bao gồm** trong giá cần ghi rõ?
4. Quy định phát sinh, đổi trả, tiến độ phụ thuộc khách?
5. Số báo giá theo quy ước riêng? (mặc định `<MÃ>-<năm>-<số thứ tự>`)
6. Bản nháp có cần chữ "BẢN NHÁP" mờ không?

## Kết thúc phỏng vấn
- Đọc lại cho người dùng bảng tóm tắt: các dịch vụ và tổng từng dịch vụ, tổng tiền dự kiến, các đợt thanh toán, tiến độ.
- Liệt kê những chỗ đang dùng mặc định hoặc đang chờ, hỏi lần cuối trước khi dựng.
