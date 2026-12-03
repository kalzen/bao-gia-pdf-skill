# Câu hỏi thu thập thông tin

Đọc hết những gì người dùng đã đưa trước, chỉ hỏi phần còn thiếu, gom vào **một lượt hỏi**. Phần nào có mặc định thì nói luôn mặc định để người dùng chỉ cần gật đầu.

## Bắt buộc (không có thì không làm)
| Thông tin | Ghi chú |
|---|---|
| Tên khách hàng | Công ty hoặc cá nhân. Có người liên hệ thì càng tốt. |
| Các hạng mục | Tên, đơn vị tính, số lượng. Lấy từ tin nhắn khách nếu có. |
| Đơn giá từng hạng mục | Từ người dùng hoặc bảng giá họ đưa. Chưa có thì để `null`, không đoán. |

## Hỏi nếu chưa rõ (có mặc định)
| Thông tin | Mặc định nếu người dùng không nói |
|---|---|
| VAT | Hỏi: giá đã gồm VAT, cộng VAT 8%/10%, hay không xuất hóa đơn. Không tự chọn. |
| Giảm giá, ưu đãi | Không có. |
| Thanh toán | Một đợt 100% khi bàn giao. Ngành thi công, dự án thường 50% tạm ứng + 50% nghiệm thu, hãy gợi ý. |
| Hiệu lực báo giá | 15 ngày. |
| Thời gian thực hiện, quy trình | Bỏ trống phần quy trình nếu người dùng không có. Không bịa số ngày. |
| Bảo hành, điều khoản riêng | Dùng bộ điều khoản chung trong `writing.md`, đánh dấu để người dùng xem lại. |
| Số báo giá | `BG-<năm>-<số thứ tự>`. |

## Hồ sơ bên bán (hỏi lần đầu, lưu `seller.json`)
- Tên pháp lý (đúng như giấy phép kinh doanh) và tên thương hiệu
- Logo (file PNG/JPG/SVG/WebP). Không có logo thì dùng chữ viết tắt trên nền màu
- Màu thương hiệu (mã hex). Không có: lấy màu chủ đạo của logo, hoặc dùng mặc định
- MST, địa chỉ, điện thoại, email, website
- Người đại diện ký và chức danh
- Tài khoản ngân hàng nhận tiền (ngân hàng, số tài khoản, chủ tài khoản). Không bắt buộc
- Ảnh chữ ký/con dấu (nếu muốn in sẵn). Không bắt buộc

## Mẫu câu hỏi gửi người dùng
> Mình đã đọc tin nhắn khách và bảng giá. Để lên báo giá, cho mình xin:
> 1. Hạng mục "<tên>" chưa có giá trong bảng, giá bao nhiêu?
> 2. Giá đã gồm VAT chưa, hay cộng thêm 8%/10%?
> 3. Thanh toán thế nào? (mặc định 50% khi ký, 50% khi bàn giao)
> 4. Có ưu đãi gì cho khách này không?
> Những phần khác mình dùng mặc định: hiệu lực 15 ngày, số báo giá BG-2026-016.
