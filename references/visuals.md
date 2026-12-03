# Hình ảnh và logo tạm

Báo giá có hình (ảnh bìa, ảnh hiện trạng, ảnh từng dịch vụ, logo) trông chuyên nghiệp hơn hẳn bảng chữ. Thứ tự ưu tiên nguồn ảnh:

1. **Ảnh thật của người dùng**: công trình, sản phẩm, xưởng, đội ngũ. Luôn hỏi trước.
2. **Ảnh tạo bằng AI** khi người dùng chưa có ảnh hoặc đồng ý dùng ảnh minh họa.
3. Không có cách tạo ảnh thì để trống: bố cục tự thay bằng ô màu và mã dịch vụ, báo giá vẫn đầy đủ.

Không dùng ảnh tải trên mạng khi không rõ bản quyền. Ảnh do AI tạo dùng cho bìa và minh họa thì ghi chú "ảnh minh họa" ở chú thích ảnh hiện trạng hoặc trong `price_note`/điều khoản nếu dễ gây hiểu nhầm là công trình thật.

## Cách tạo ảnh
- Agent **có sẵn công cụ tạo ảnh**: dùng công cụ đó với các mô tả bên dưới.
- Agent không có nhưng máy có **Codex CLI** đã đăng nhập: `python <skill>/scripts/gen_image.py <ảnh-ra.png> <prompt.txt>`. Chạy **tuần tự** từng ảnh (mỗi ảnh 1-3 phút). Nếu báo lỗi model không hỗ trợ, đặt biến môi trường `CODEX_IMAGE_MODEL` sang model tài khoản dùng được.
- Không có cả hai: hỏi người dùng gửi ảnh, hoặc bỏ ảnh.
- Lưu ảnh cạnh file JSON (ví dụ `bao-gia/img/`), trong JSON ghi đường dẫn tương đối.
- **Xem lại từng ảnh** trước khi dùng: không chữ méo, không logo lạ, không bàn tay/khuôn mặt biến dạng, đúng ngành. Ảnh lỗi thì tạo lại.

## Bộ ảnh cần cho một báo giá
| Ảnh | Trường JSON | Tỉ lệ | Gợi ý |
|---|---|---|---|
| Logo tạm | `seller.logo` | 1:1 | Chỉ biểu tượng, không chữ; tên thương hiệu do báo giá tự in bằng phông chữ đẹp bên cạnh. |
| Ảnh bìa | `quote.cover_image` | 16:9 hoặc 4:3 | Kết quả đẹp nhất của dịch vụ (căn phòng hoàn thiện, sản phẩm, sự kiện). |
| Ảnh hiện trạng / bối cảnh | `project.image` | 4:3 | Tình trạng trước khi làm, hoặc bối cảnh khách. Không bắt buộc. |
| Ảnh từng dịch vụ | `services[].image` | 4:3 | Mỗi dịch vụ một ảnh, cùng phong cách ánh sáng. |

## Mẫu mô tả (prompt)
Viết bằng tiếng Anh cho kết quả ổn định. Luôn kết thúc bằng câu cấm chữ.

**Logo tạm**
```
Minimal modern logo mark for a <ngành> business named "<tên>": <ý tưởng hình, ví dụ house outline + wood grain stroke>, <1-2 màu hex>, flat vector style, centered on a plain white background, square 1:1, lots of padding. Icon only. NO text, NO letters, NO numbers, NO watermark.
```
Gợi ý ý tưởng hình theo ngành: nội thất → mái nhà + vân gỗ; in ấn → tờ giấy gấp + giọt mực; sự kiện → ngôi sao + ruy băng; vận tải → mũi tên + bánh xe; thực phẩm → lá + bát; công nghệ → khối lục giác + điểm nối.

**Ảnh chụp thực tế (bìa, dịch vụ)**
```
Landscape 4:3 photo. <cảnh cụ thể, vật liệu, ánh sáng>. Photorealistic, natural daylight, full-frame camera, 35mm lens, realistic materials, Vietnamese context. NO text, NO letters, NO numbers, NO logos, NO watermark, NO people faces.
```

## Phối màu
- `theme.color`: màu chính (bìa, tiêu đề, bảng), nên đậm để chữ trắng đọc rõ.
- `theme.accent`: màu nhấn (thanh tiến độ xen kẽ, nhãn nhỏ), thường lấy màu thứ hai của logo.
- Màu sáng như vàng chanh, xanh nhạt không dùng làm `color` (chữ trắng không đọc được); dùng làm `accent`.
