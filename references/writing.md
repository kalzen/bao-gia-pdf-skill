# Viết phần chữ của báo giá

Khách đọc báo giá để trả lời ba câu: **tôi nhận được gì, hết bao nhiêu, khi nào xong**. Mọi câu chữ phục vụ ba câu đó.

## Bìa
- `title`: tên gói cụ thể theo việc của khách, không chung chung. Tốt: "Biển hiệu và hộp đèn mặt tiền". Tránh: "Báo giá dịch vụ".
- `subtitle`: một câu nêu phạm vi + mốc thời gian nếu đã có.

## Đoạn mở (`intro`)
2-3 câu: nhắc lại nhu cầu khách đã nói (để khách thấy được lắng nghe), phương án đề xuất, điểm khác biệt chính. Không khen bản thân chung chung.

## Ô số nổi bật (`highlights`)
2-4 con số có thật: diện tích, số lượng, thời gian, thời hạn bảo hành, số lần chỉnh sửa. Không có số thật thì bỏ khối này.

## Phạm vi công việc (`sections`)
- Mỗi thẻ là một hạng mục lớn: một câu mô tả (kích thước, chất liệu, thông số) và 3-5 gạch đầu dòng cụ thể.
- Nên có một thẻ "Bao gồm trong gói" (`wide: true`) liệt kê những gì đã tính vào giá, và nếu cần, một thẻ "Chưa bao gồm" để tránh tranh cãi về sau.

## Bảng giá (`items`)
- Tên hạng mục ngắn; `desc` một dòng thông số.
- Đơn vị tính rõ: m², cái, bộ, gói, tháng, giờ, buổi.
- Phí phát sinh có thể có nhưng chưa biết giá: thêm dòng với `price: null` và ghi điều kiện trong `desc`.

## Điều khoản mặc định (chỉnh theo ngành, nhờ người dùng xem lại)
- Báo giá có hiệu lực <N> ngày kể từ ngày lập.
- Giá đã gồm / chưa gồm VAT <…>; chưa gồm <các khoản ngoài phạm vi>.
- Thời gian thực hiện tính từ ngày khách xác nhận và thanh toán đợt 1 (nếu có).
- Hạng mục phát sinh ngoài báo giá được báo giá bổ sung và chỉ thực hiện khi khách đồng ý.
- Bảo hành <thời hạn, phạm vi> (chỉ ghi khi người dùng đã nói).

## Giọng văn
- Xưng hô theo cách người dùng nói chuyện với khách (anh/chị, quý công ty).
- Câu ngắn, động từ cụ thể, số liệu thật. Không dùng từ sáo rỗng ("giải pháp toàn diện", "chất lượng hàng đầu").
