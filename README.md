# Skill AI làm báo giá PDF chuyên nghiệp

> **Mỗi ngày 1 Skill AI — Day 2.** Skill theo chuẩn mở [Agent Skills](https://agentskills.io), dùng được với Claude Code, OpenAI Codex, Gemini CLI, GitHub Copilot, Cursor và các AI agent khác. Chưa có mẫu báo giá cũng được: AI phỏng vấn bạn từng bước, dùng logo và màu của công ty bạn, rồi xuất một báo giá PDF nhiều trang. Báo giá có nhiều dịch vụ, giai đoạn triển khai có biểu đồ tiến độ, bảng giá chi tiết tự tính, đợt thanh toán gắn với từng giai đoạn.

![Báo giá mẫu thi công nội thất: bìa, dịch vụ, tiến độ, bảng giá](preview.jpg)

## Dùng để làm gì

- Thiết kế và thi công: nội thất, sửa nhà, cảnh quan, biển hiệu, điện nước
- Sản xuất theo đơn: đồ gỗ, in ấn, đồng phục, quà tặng doanh nghiệp
- Agency, freelancer: website, quay chụp, sự kiện, chạy quảng cáo, đào tạo
- Dịch vụ trọn gói nhiều giai đoạn: lắp đặt hệ thống, tư vấn, triển khai phần mềm
- Bất kỳ ai đang gõ báo giá bằng Word/Excel và chỉnh tay mỗi lần

## Báo giá tạo ra có gì

Bản mẫu thi công nội thất căn hộ 75 m² dài 8 trang A4:

1. **Bìa ảnh lớn** theo màu thương hiệu: logo, tên gói, "Kính gửi" khách, số báo giá, ngày lập, hạn hiệu lực.
2. **Hiểu nhu cầu:** ảnh hiện trạng, thông số dự án, điều khách cần, mục tiêu, các con số nổi bật, thông tin hai bên.
3. **Dịch vụ đề xuất:** mục lục dịch vụ, mỗi dịch vụ một khối có ảnh, mô tả, phần đã gồm trong giá, phần bàn giao và chi phí.
4. **Lộ trình triển khai:** biểu đồ tiến độ theo tuần, đánh dấu các đợt thanh toán; thẻ từng giai đoạn ghi rõ việc làm và kết quả.
5. **Bảng giá chi tiết:**
   - Nhóm theo dịch vụ, có tổng từng nhóm và cơ cấu chi phí.
   - Tính chiết khấu, ưu đãi, VAT, tổng và số tiền bằng chữ tiếng Việt.
   - Hạng mục tặng kèm, hạng mục tùy chọn (hiện nhưng không cộng), hạng mục chưa có giá (hiện [Chờ báo giá], không tự điền).
6. **Xác nhận:** vì sao chọn bạn, điều khoản, thông tin chuyển khoản, ô ký hai bên.

PDF mặc định "an toàn cho điện thoại": mở trong Zalo, Messenger, Gmail không vỡ bố cục, chữ vẫn chọn và tìm được, số điện thoại và email bấm được. Cần in sắc nét thì xuất thêm bản vector.

## AI hỏi những gì

Người dùng mới được phỏng vấn 5 vòng, mỗi vòng vài câu, câu nào có mặc định thì chỉ cần "ok":
1. Bên bán: tên, lĩnh vực, mã số thuế, liên hệ, người ký, tài khoản, logo, màu thương hiệu, điểm mạnh. Lưu vào `seller.json`, lần sau bỏ qua.
2. Khách hàng và nhu cầu: quy mô, hiện trạng, điều khách nhấn mạnh.
3. Dịch vụ và hạng mục: phạm vi, quy cách, khối lượng, đơn giá, hạng mục tặng hoặc tùy chọn.
4. Triển khai và thanh toán: các giai đoạn, thời gian, số đợt và tỉ lệ, VAT, ưu đãi.
5. Điều khoản: hiệu lực, bảo hành, những gì chưa gồm, phát sinh.

Lệnh `--check` liệt kê những gì còn thiếu cho một báo giá chuẩn để AI hỏi nốt.

## Hình ảnh trong báo giá

AI dùng logo và ảnh công trình, sản phẩm thật của bạn. Thiếu ảnh cho bìa hay từng dịch vụ thì AI tạo ảnh minh họa bằng công cụ tạo ảnh của agent (đơn vị mới chưa có logo cũng có thể nhờ AI làm logo tạm). Nếu agent không có công cụ này nhưng máy cài [Codex CLI](https://developers.openai.com/codex), skill có sẵn `scripts/gen_image.py`. Ảnh thật của bạn luôn được ưu tiên. Không tạo được ảnh thì bố cục tự thay bằng ô màu, báo giá vẫn đầy đủ.

## Cài đặt

Cần có:
- Một AI agent đọc được skill dạng `SKILL.md` và chạy được lệnh terminal: Claude Code, OpenAI Codex, Gemini CLI, GitHub Copilot (agent mode), Cursor…
- Python 3.9 trở lên, Google Chrome hoặc Microsoft Edge
- Tùy chọn: Codex CLI (tạo ảnh minh họa khi agent không tự tạo được ảnh)

| Agent | Thư mục cá nhân (dùng cho mọi dự án) |
|---|---|
| OpenAI Codex, Gemini CLI, GitHub Copilot | `~/.agents/skills/bao-gia-pdf` |
| Claude Code | `~/.claude/skills/bao-gia-pdf` |
| Agent khác hỗ trợ Agent Skills | thư mục skills theo hướng dẫn của agent đó |

```bash
# macOS / Linux, dùng chung cho Codex, Gemini CLI, Copilot
git clone https://github.com/kalzen/bao-gia-pdf-skill ~/.agents/skills/bao-gia-pdf

# Claude Code
git clone https://github.com/kalzen/bao-gia-pdf-skill ~/.claude/skills/bao-gia-pdf

# Windows (PowerShell): thay ~ bằng $env:USERPROFILE, ví dụ
git clone https://github.com/kalzen/bao-gia-pdf-skill "$env:USERPROFILE\.agents\skills\bao-gia-pdf"

# Làm PDF an toàn cho điện thoại, thu nhỏ ảnh, cắt viền logo
pip install pymupdf pillow
```

Không quen git: trên trang này chọn **Code › Download ZIP**, giải nén, đổi tên thư mục thành `bao-gia-pdf` rồi chép vào thư mục ở bảng trên.

**Agent chưa hỗ trợ skill?** Để thư mục ở đâu cũng được, rồi nhắn agent: `Đọc file <đường dẫn>/bao-gia-pdf/SKILL.md và làm theo để làm báo giá cho khách này`.

## Cách dùng

Mở agent trong thư mục bạn muốn lưu báo giá rồi nhắn, ví dụ:

```
Làm báo giá cho khách này: <dán tin nhắn của khách>
```

hoặc khi chưa có gì:

```
Mình làm thi công nội thất, chưa có mẫu báo giá. Làm giúp mình báo giá cho anh Minh, căn hộ 75 m².
```

Muốn xem thử ngay: `python scripts/build_quote.py --example ./out` dựng báo giá mẫu trong ảnh trên.

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `SKILL.md` | Hướng dẫn chính agent đọc |
| `references/intake.md` | Phỏng vấn 5 vòng cho người chưa có thông tin |
| `references/visuals.md` | Ảnh minh họa, mẫu mô tả ảnh theo ngành, phối màu, logo tạm khi cần |
| `references/schema.md` | Cấu trúc file JSON, thứ tự trang, cách tính tiền |
| `references/writing.md` | Cách viết bìa, nhu cầu, dịch vụ, giai đoạn, điều khoản |
| `scripts/build_quote.py` | Kiểm tra dữ liệu (`--check`), dựng HTML, in PDF, làm phẳng cho điện thoại |
| `scripts/gen_image.py` | Tạo ảnh minh họa bằng Codex CLI |
| `assets/example/` | Báo giá mẫu thi công nội thất kèm logo và ảnh minh họa |

## Lưu ý

- Skill **không tự bịa giá**. Giá, VAT, điều khoản thanh toán do bạn quyết định; AI chỉ trình bày và tính.
- Phần "Vì sao chọn" và bảo hành chỉ ghi những gì bạn xác nhận.
- Ảnh do AI tạo là ảnh minh họa; đừng giới thiệu như công trình thật.
- Đọc lại báo giá trước khi gửi khách, nhất là thông tin pháp lý và tài khoản ngân hàng.
- Báo giá trong ảnh là **dữ liệu mẫu**: công ty, mã số thuế, tài khoản, khách hàng đều là giả, giá chỉ để minh họa, ảnh và logo do AI tạo.

## Series "Mỗi ngày 1 Skill AI"

Mỗi ngày một skill giúp cá nhân và doanh nghiệp đưa AI vào công việc thật. Bài hướng dẫn và các tập tiếp theo đăng tại [magentic.vn](https://magentic.vn/kien-thuc). Bạn cần AI làm giúp việc gì thì mở [Issue](https://github.com/kalzen/bao-gia-pdf-skill/issues) để gợi ý chủ đề.

## Giấy phép

[MIT](LICENSE). Bạn được tự do dùng, sửa và dùng cho mục đích thương mại, chỉ cần giữ dòng bản quyền.
