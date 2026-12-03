# Skill AI làm báo giá PDF chuyên nghiệp

> **Mỗi ngày 1 Skill AI — Day 2.** Skill theo chuẩn mở [Agent Skills](https://agentskills.io), dùng được với Claude Code, OpenAI Codex, Gemini CLI, GitHub Copilot, Cursor và các AI agent khác. Bạn dán tin nhắn của khách hoặc gửi bảng giá, AI hỏi vài câu còn thiếu rồi xuất một báo giá PDF có logo, màu thương hiệu, bảng giá tự tính tiền, tổng bằng chữ, tiến độ thanh toán, điều khoản và ô ký.

![Báo giá mẫu: bìa, bảng giá, điều khoản](preview.jpg)

## Dùng để làm gì

- Xưởng, đội thi công: biển hiệu, nội thất, cửa nhôm kính, điện nước, sửa chữa
- Cửa hàng, nhà phân phối: báo giá sỉ, báo giá theo đơn đặt hàng
- Agency, freelancer: thiết kế, website, quay chụp, chạy quảng cáo
- Dịch vụ: tiệc, sự kiện, đào tạo, vệ sinh, vận chuyển
- Bất kỳ ai đang gõ báo giá bằng Word/Excel rồi chỉnh tay mỗi lần

## Báo giá tạo ra có gì

- **Bìa theo thương hiệu:** logo, màu chủ đạo, tên gói, "Kính gửi" khách, số báo giá, ngày lập, hạn hiệu lực.
- **Tổng quan và phạm vi công việc:** đoạn mở nhắc lại nhu cầu khách, các ô số nổi bật, thông tin hai bên, thẻ mô tả từng hạng mục và những gì đã gồm trong giá.
- **Bảng giá tự tính:**
  - Thành tiền, giảm giá theo dòng hoặc cả đơn, VAT, tổng và số tiền bằng chữ tiếng Việt.
  - Hạng mục tặng kèm có gạch giá niêm yết.
  - Hạng mục chưa có giá hiện ô [Chờ báo giá], không bao giờ tự điền số.
- **Tiến độ thanh toán** theo từng đợt, quy trình và thời gian, điều khoản, thông tin chuyển khoản, ô ký hai bên.
- **PDF an toàn cho điện thoại:** mỗi trang là ảnh nét kèm lớp chữ ẩn (vẫn chọn, chép, tìm được chữ) và liên kết gọi điện, email bấm được. Mở trong Zalo, Messenger, Gmail không bị vỡ bố cục. Cần bản in sắc nét thì xuất thêm bản vector.

## Cài đặt

Cần có:
- Một AI agent đọc được skill dạng `SKILL.md` và chạy được lệnh terminal: Claude Code, OpenAI Codex, Gemini CLI, GitHub Copilot (agent mode), Cursor…
- Python 3.9 trở lên
- Google Chrome hoặc Microsoft Edge

Tải skill vào thư mục skill mà agent của bạn đọc:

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

# Thư viện làm PDF an toàn cho điện thoại (không cài vẫn ra PDF thường)
pip install pymupdf pillow
```

Không quen git: trên trang này chọn **Code › Download ZIP**, giải nén, đổi tên thư mục thành `bao-gia-pdf` rồi chép vào thư mục ở bảng trên.

**Agent chưa hỗ trợ skill?** Để thư mục ở đâu cũng được, rồi nhắn agent: `Đọc file <đường dẫn>/bao-gia-pdf/SKILL.md và làm theo để làm báo giá cho khách này`.

## Cách dùng

Mở agent trong thư mục bạn muốn lưu báo giá rồi nhắn, ví dụ:

```
Làm báo giá cho khách này: <dán tin nhắn của khách>
Bảng giá của mình ở file bang-gia.xlsx
```

Agent sẽ:
1. Đọc tin nhắn, bảng giá, ghi chú bạn đưa.
2. Hỏi một lượt những gì còn thiếu: giá hạng mục chưa có, VAT, cách thanh toán, ưu đãi. Lần đầu sẽ hỏi thêm thông tin công ty bạn và lưu vào `seller.json` để lần sau không hỏi lại.
3. Viết file dữ liệu `bao-gia/<số>-<khách>.json`, dựng PDF và HTML.
4. Đối chiếu tổng tiền, xem lại từng trang, rồi gửi bạn file kèm danh sách chỗ cần đọc lại.

Muốn thử ngay: `python scripts/build_quote.py --example ./out` dựng báo giá mẫu trong ảnh trên.

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `SKILL.md` | Hướng dẫn chính agent đọc |
| `references/intake.md` | Thông tin bắt buộc, thông tin có mặc định, mẫu câu hỏi |
| `references/schema.md` | Cấu trúc file JSON và cách tính tiền |
| `references/writing.md` | Cách viết tiêu đề, phạm vi, điều khoản cho từng ngành |
| `scripts/build_quote.py` | Dựng HTML, in PDF bằng Chrome, làm phẳng cho điện thoại |
| `assets/example.json` | Báo giá mẫu biển hiệu quán cà phê |

## Lưu ý

- Skill **không tự bịa giá**. Giá, VAT, điều khoản thanh toán do bạn quyết định; AI chỉ trình bày và tính.
- Đọc lại báo giá trước khi gửi khách, nhất là thông tin pháp lý và tài khoản ngân hàng.
- Phông chữ Be Vietnam Pro tải từ Google Fonts nên cần Internet khi dựng; mất mạng thì dùng phông có sẵn của máy.
- Báo giá trong ảnh là **dữ liệu mẫu** (công ty, mã số thuế, tài khoản đều là giả).

## Series "Mỗi ngày 1 Skill AI"

Mỗi ngày một skill giúp cá nhân và doanh nghiệp đưa AI vào công việc thật. Bài hướng dẫn và các tập tiếp theo đăng tại [magentic.vn](https://magentic.vn/kien-thuc). Bạn cần AI làm giúp việc gì thì mở [Issue](https://github.com/kalzen/bao-gia-pdf-skill/issues) để gợi ý chủ đề.

## Giấy phép

[MIT](LICENSE). Bạn được tự do dùng, sửa và dùng cho mục đích thương mại, chỉ cần giữ dòng bản quyền.
