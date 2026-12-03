# Cấu trúc file JSON báo giá

Mẫu đầy đủ: `assets/example.json`. Chỉ `seller.name`, `customer.name`, `items` là bắt buộc; khối nào bỏ trống thì trang đó tự ẩn.

```jsonc
{
  "theme": { "color": "#0f6e5c", "font": "Be Vietnam Pro" },   // màu chủ đạo (hex), phông Google Fonts có tiếng Việt
  "watermark": "",                                              // ví dụ "BẢN NHÁP"; để rỗng cho bản gửi khách

  "seller": {                                                   // có thể chép nguyên từ seller.json
    "name": "Tên pháp lý", "brand": "Tên thương hiệu",
    "logo": "logo.png",                                         // đường dẫn tương đối với file JSON
    "tax_code": "", "address": "", "phone": "", "email": "", "website": "",
    "representative": "Người ký", "representative_title": "Giám đốc",
    "signature": "chu-ky.png",                                  // tùy chọn: ảnh chữ ký/con dấu nền trong
    "bank": { "name": "", "account": "", "holder": "", "memo": "Nội dung chuyển khoản" }
  },

  "customer": { "name": "", "contact": "", "phone": "", "email": "", "address": "", "tax_code": "" },

  "quote": {
    "no": "BG-2026-015", "date": "2026-12-03", "valid_days": 15,
    "kicker": "Báo giá", "title": "Tiêu đề lớn trên bìa", "subtitle": "Một câu tóm tắt gói",
    "prepared_by": "Người lập", "currency": "đ"
  },

  "intro": "Đoạn mở đầu (chuỗi hoặc danh sách đoạn).",
  "highlights": [ { "value": "7 ngày", "label": "Thời gian thực hiện" } ],   // 2-4 ô số nổi bật, tùy chọn

  "sections": [                                                 // phạm vi công việc, mỗi mục một thẻ
    { "title": "", "desc": "", "items": ["", ""], "wide": false }
  ],

  "items": [
    { "name": "", "desc": "", "unit": "Gói", "qty": 1, "price": 1000000 },
    { "name": "", "unit": "Cái", "qty": 2, "price": 500000, "discount_percent": 10 },
    { "name": "Quà tặng", "unit": "Gói", "qty": 1, "price": 0, "gift": true, "list_price": 1500000 },
    { "name": "Chưa có giá", "unit": "Bộ", "qty": 1, "price": null }
  ],
  "discount": { "percent": 5, "label": "Ưu đãi khai trương 5%" },   // hoặc { "amount": 500000 }
  "vat_percent": 8,                                             // null/0: không cộng VAT
  "vat_note": "Giá đã gồm VAT",                                 // hiện khi không cộng VAT
  "total_label": "Tổng thanh toán",
  "price_note": "Ghi chú dưới bảng giá",
  "pricing_same_page": false,                                   // true: bảng giá không sang trang mới

  "payments": [                                                 // percent cộng đủ 100, hoặc dùng "amount"
    { "label": "Tạm ứng khi ký", "percent": 50 },
    { "label": "Khi bàn giao", "percent": 50 }
  ],

  "timeline": [ { "step": "", "detail": "", "duration": "Ngày 1-2" } ],
  "terms": [ "Điều khoản 1", "Điều khoản 2" ],

  "overview_title": "Tổng quan", "scope_title": "Phạm vi công việc",
  "pricing_title": "Bảng giá", "timeline_title": "Quy trình và thời gian",
  "terms_title": "Điều khoản và xác nhận"
}
```

## Cách tính
- Thành tiền = SL × đơn giá × (1 − discount_percent/100). Dòng `gift` = 0, có thể gạch `list_price`.
- Tạm tính = tổng thành tiền. Giảm giá theo `percent` (trên tạm tính) hoặc `amount`.
- VAT tính trên (tạm tính − giảm giá). Tổng = tạm tính − giảm giá + VAT.
- Có dòng `price: null` thì tạm tính, VAT, tổng, số tiền từng đợt hiện ô [Chờ đủ giá].
