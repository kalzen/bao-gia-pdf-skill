# Cấu trúc file JSON báo giá

Mẫu đầy đủ: `assets/example/example.json` (báo giá thi công nội thất, 5 dịch vụ, 6 giai đoạn, có ảnh và logo tạm).
Bắt buộc: `seller.name`, `customer.name` và ít nhất một hạng mục. Khối nào bỏ trống thì phần đó tự ẩn.
Đường dẫn ảnh tính tương đối với file JSON.

```jsonc
{
  "watermark": "",                                    // "BẢN NHÁP" khi gửi duyệt nội bộ; rỗng khi gửi khách
  "theme": { "color": "#1f4e5f", "accent": "#c08a52", "font": "Be Vietnam Pro" },

  "seller": {
    "name": "Tên pháp lý", "brand": "Tên thương hiệu", "tagline": "Dòng nhỏ dưới tên",
    "logo": "img/logo.png",                           // PNG/JPG/SVG/WebP; viền trắng tự cắt
    "tax_code": "", "address": "", "phone": "", "email": "", "website": "",
    "representative": "Người ký", "representative_title": "Giám đốc",
    "signature": "img/chu-ky.png",                    // tùy chọn: chữ ký/con dấu nền trong
    "bank": { "name": "", "account": "", "holder": "", "memo": "", "qr": "img/qr.png" }
  },

  "customer": { "name": "", "contact": "", "phone": "", "email": "", "address": "", "tax_code": "" },

  "quote": {
    "no": "NM-2026-042", "date": "2026-12-03", "valid_days": 20,
    "kicker": "Báo giá thiết kế & thi công", "title": "Tiêu đề lớn trên bìa", "subtitle": "Một câu tóm tắt gói",
    "cover_image": "img/cover.png", "prepared_by": "Người lập", "currency": "đ"
  },

  "project": {                                        // trang "Hiểu nhu cầu"
    "name": "Tên công trình/dự án", "image": "img/hientrang.png", "image_caption": "",
    "facts": { "Diện tích": "75 m²", "Hiện trạng": "Bàn giao thô" },   // cặp nhãn - giá trị tùy ý
    "needs": ["Điều khách cần 1", "..."], "goals": ["Mục tiêu 1", "..."]
  },
  "intro": "Đoạn mở (chuỗi hoặc danh sách đoạn)",
  "highlights": [ { "value": "8 tuần", "label": "Từ ký hợp đồng đến bàn giao" } ],   // 2-4 ô

  "services": [                                       // mỗi dịch vụ: một khối có ảnh + một nhóm trong bảng giá
    {
      "code": "TK", "name": "Thiết kế nội thất 3D", "image": "img/s1.png",
      "summary": "1-2 câu", "includes": ["..."], "deliverables": ["..."],
      "items": [
        { "name": "", "desc": "quy cách một dòng", "unit": "m²", "qty": 75, "price": 150000, "discount_percent": 50 },
        { "name": "", "unit": "Gói", "qty": 1, "price": 0, "gift": true, "list_price": 1500000 },
        { "name": "", "unit": "Gói", "qty": 1, "price": 12000000, "optional": true },   // tùy chọn: hiện nhưng không cộng
        { "name": "", "unit": "Bộ", "qty": 1, "price": null }                            // chưa có giá: ô Chờ báo giá
      ]
    }
  ],
  "items": [],                                        // dùng thay cho services khi báo giá đơn giản một nhóm

  "discount": { "percent": 3, "label": "Ưu đãi ..." },  // hoặc { "amount": 500000, "label": "..." }
  "vat_percent": 8,                                   // null/0: không cộng VAT
  "vat_note": "Giá đã gồm VAT",                       // hiện khi không cộng VAT
  "price_note": "Ghi chú dưới bảng giá",

  "phase_unit": "Tuần",                               // hoặc "Ngày", "Tháng"
  "phases": [
    { "id": "ks", "name": "Khảo sát", "start": 1, "end": 1, "tasks": ["..."], "deliverables": ["..."] }
  ],
  "phase_note": "",

  "payments": [                                       // percent cộng đủ 100, hoặc dùng "amount"
    { "label": "Ký hợp đồng", "percent": 30, "phase": "ks" }   // phase = id giai đoạn (hiện trên biểu đồ tiến độ)
    // thêm "when": "end" nếu đợt này trả khi giai đoạn xong (mặc định "start": trả khi bắt đầu giai đoạn)
  ],

  "why_us": [ { "title": "", "desc": "" } ],          // 3-4 điểm mạnh thật, tùy chọn
  "terms": ["..."],

  "overview_title": "", "services_title": "", "phases_title": "", "pricing_title": "", "terms_title": ""
}
```

## Thứ tự trang
1. Bìa: ảnh bìa, logo, tiêu đề, kính gửi, số và ngày báo giá.
2. Tổng quan: đoạn mở, dự án (ảnh hiện trạng, thông số, nhu cầu, mục tiêu), ô số nổi bật, thông tin hai bên.
3. Dịch vụ đề xuất (khi có `services`): mục lục dịch vụ, mỗi dịch vụ một khối ảnh + bao gồm + bàn giao + chi phí.
4. Triển khai (khi có `phases`): biểu đồ tiến độ có đánh dấu đợt thanh toán, thẻ từng giai đoạn.
5. Bảng giá chi tiết: nhóm theo dịch vụ, cộng từng nhóm, cơ cấu chi phí, tổng, bằng chữ, tiến độ thanh toán.
6. Xác nhận: vì sao chọn, điều khoản, chuyển khoản, ô ký.

## Cách tính
- Thành tiền = SL × đơn giá × (1 − discount_percent/100). `gift` = 0 (có thể gạch `list_price`). `optional` không cộng.
- Cộng nhóm = tổng thành tiền các dòng không tùy chọn của dịch vụ. Tạm tính = tổng các nhóm.
- Giảm giá theo `percent` (trên tạm tính) hoặc `amount`. VAT tính trên (tạm tính − giảm giá).
- Có dòng không tùy chọn mà `price: null` thì cộng nhóm, tạm tính, VAT, tổng, số tiền các đợt hiện [Chờ đủ giá].
