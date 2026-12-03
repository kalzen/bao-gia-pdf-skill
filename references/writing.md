# Viết phần chữ của báo giá

Khách đọc báo giá để trả lời bốn câu: **tôi nhận được gì, hết bao nhiêu, khi nào xong, trả tiền thế nào**. Mọi câu chữ phục vụ bốn câu đó.

## Bìa
- `kicker`: loại báo giá ("Báo giá thiết kế & thi công nội thất").
- `title`: cụ thể theo việc của khách. Tốt: "Căn hộ 2 phòng ngủ 75 m², phong cách hiện đại gỗ sồi". Tránh: "Báo giá dịch vụ".
- `subtitle`: một câu phạm vi + mốc thời gian.

## Tổng quan (`intro`, `project`, `highlights`)
- `intro` 2-3 câu: cảm ơn, nhắc lại nhu cầu khách đã nói, tóm phương án và cách chia hạng mục, giai đoạn.
- `project.facts`: 3-6 thông số khách đã cung cấp (diện tích, hiện trạng, số người, hạn chót).
- `project.needs`: viết từ góc nhìn khách, dùng chính ý khách nói. `goals`: 1-3 mục tiêu đo được (thời hạn, ngân sách).
- `highlights`: 2-4 con số thật (khối lượng, thời gian, số phương án, thời hạn bảo hành).

## Dịch vụ (`services`)
- Chia theo cách khách hiểu công việc, thường 3-6 dịch vụ: thiết kế / sản xuất / thi công / lắp đặt / hậu mãi; hoặc theo khu vực, theo hạng mục sản phẩm.
- `code` 2-3 ký tự dễ nhớ (TK, DG, LĐ), dùng chung ở mục lục, ảnh và bảng giá.
- `summary` 1-2 câu nói vật liệu, quy cách, điểm khác biệt.
- `includes` 3-5 việc cụ thể đã tính trong giá. `deliverables` là thứ khách cầm được khi xong (bản vẽ, file, sản phẩm, biên bản).
- Hạng mục: tên ngắn, `desc` một dòng quy cách, đơn vị rõ (m², md, cái, bộ, gói, tháng, buổi). Hạng mục khách có thể chọn thêm đánh `optional`.

## Giai đoạn (`phases`)
- 3-7 giai đoạn, mỗi giai đoạn có kết quả nhìn thấy được. Giai đoạn chạy song song thì cho thời gian chồng nhau.
- `tasks` 2-4 việc, `deliverables` là kết quả để nghiệm thu giai đoạn.
- Gắn mỗi đợt thanh toán vào một giai đoạn (`payments[].phase`) để khách thấy trả tiền lúc nào, đổi lấy kết quả gì.
- Ghi `phase_note` về điều kiện tiến độ (tính từ khi nào, phụ thuộc khách duyệt).

## Vì sao chọn (`why_us`)
3-4 ý **người dùng đã xác nhận là đúng**, mỗi ý một tiêu đề và một câu bằng chứng. Không có thì bỏ.

## Điều khoản mặc định (chỉnh theo ngành, nhờ người dùng xem lại)
- Báo giá có hiệu lực <N> ngày kể từ ngày lập.
- Giá đã gồm <…>; chưa gồm <các khoản ngoài phạm vi>.
- Khối lượng thực tế đo lại khi <…>; chênh lệch tính theo đơn giá trong báo giá.
- Tiến độ tính từ ngày khách xác nhận và thanh toán đợt 1.
- Hạng mục phát sinh được báo giá bổ sung và chỉ thực hiện khi khách đồng ý bằng văn bản.
- Bảo hành <thời hạn, phạm vi, trường hợp loại trừ> (chỉ ghi khi người dùng đã nói).

## Giọng văn
- Xưng hô theo cách người dùng nói với khách (anh chị, quý công ty).
- Câu ngắn, động từ cụ thể, số liệu thật. Tránh từ sáo rỗng ("giải pháp toàn diện", "chất lượng hàng đầu", "uy tín số 1").
