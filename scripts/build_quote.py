"""Dựng BÁO GIÁ PDF (kèm HTML) từ một file JSON, bằng Chrome/Edge chạy ngầm.

Dùng:
    python scripts/build_quote.py <bao-gia.json> [thu-muc-ra] [--vector] [--keep-vector]
    python scripts/build_quote.py --example [thu-muc-ra]       # dựng file mẫu assets/example.json

- Cấu trúc JSON: references/schema.md (mẫu: assets/example.json).
- Mặc định xuất PDF "an toàn cho điện thoại": mỗi trang là ảnh JPEG nét + lớp chữ vô hình (vẫn chọn, chép,
  tìm được chữ) + giữ liên kết bấm được. Lý do: trình xem PDF trong Zalo, Messenger, Gmail trên điện thoại
  hay vẽ sai lớp trong suốt, bóng mờ, chuyển màu của PDF vector. --keep-vector giữ thêm bản vector để in ấn,
  --vector chỉ xuất bản vector.
- Cần: Python 3.9+, Chrome hoặc Edge (hoặc biến môi trường CHROME_PATH). Bản phẳng cần thêm
  `pip install pymupdf pillow`; thiếu thì script tự xuất bản vector và báo lại.
- Không bịa giá: hạng mục có "price": null hiện ô [Chờ báo giá] và tổng hiện [Chờ đủ giá].
"""

from __future__ import annotations

import base64
import html
import io
import json
import mimetypes
import os
import re
import subprocess
import sys
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHROME_CANDIDATES = [
    os.environ.get("CHROME_PATH", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/microsoft-edge",
]

FONT_CANDIDATES = [
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
]


# ---------------------------------------------------------------- tiện ích

def esc(text: object) -> str:
    return html.escape(str(text if text is not None else ""))


def slug(text: str) -> str:
    text = unicodedata.normalize("NFD", str(text)).replace("đ", "d").replace("Đ", "D")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")

    return re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower() or "khach-hang"


def money(value: float, currency: str = "đ") -> str:
    return f"{int(round(value)):,}".replace(",", ".") + (" " + currency if currency else "")


DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _three(n: int, full: bool) -> str:
    h, t, u = n // 100, (n % 100) // 10, n % 10
    parts: list[str] = []
    if h or full:
        parts.append(DIGITS[h] + " trăm")
    if t > 1:
        parts.append(DIGITS[t] + " mươi")
        if u == 1:
            parts.append("mốt")
        elif u == 5:
            parts.append("lăm")
        elif u:
            parts.append(DIGITS[u])
    elif t == 1:
        parts.append("mười")
        if u == 5:
            parts.append("lăm")
        elif u:
            parts.append(DIGITS[u])
    elif u:
        if h or full:
            parts.append("lẻ")
        parts.append(DIGITS[u])

    return " ".join(parts)


def vn_words(value: float) -> str:
    """Số tiền bằng chữ (đồng Việt Nam), ví dụ 3.400.000 -> 'Ba triệu bốn trăm nghìn đồng'."""
    value = int(round(value))
    if value == 0:
        return "Không đồng"
    units = ["", " nghìn", " triệu", " tỷ", " nghìn tỷ", " triệu tỷ"]
    groups: list[int] = []
    while value:
        groups.append(value % 1000)
        value //= 1000
    out: list[str] = []
    for i in range(len(groups) - 1, -1, -1):
        if groups[i]:
            out.append(_three(groups[i], i < len(groups) - 1) + units[i])
    text = " ".join(out).strip()

    return text[0].upper() + text[1:] + " đồng"


def file_uri(path: str | None, base: Path) -> str | None:
    """Nhúng ảnh (logo, chữ ký, con dấu) vào HTML dạng data URI để PDF không phụ thuộc đường dẫn."""
    if not path:
        return None
    p = Path(path)
    if not p.is_absolute():
        p = (base / p).resolve()
    if not p.exists():
        print(f"Cảnh báo: không thấy ảnh {p}, bỏ qua.")
        return None
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    if p.suffix.lower() == ".svg":
        mime = "image/svg+xml"

    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def parse_date(text: str | None) -> date:
    if not text:
        return date.today()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass

    raise SystemExit(f"Ngày '{text}' không đúng dạng YYYY-MM-DD hoặc DD/MM/YYYY.")


def vn_date(d: date) -> str:
    return f"{d.day:02d}/{d.month:02d}/{d.year}"


def initials(name: str) -> str:
    words = [w for w in re.split(r"\s+", name.strip()) if w]

    return "".join(w[0] for w in words[:2]).upper() or "?"


# ---------------------------------------------------------------- tính tiền

def compute(data: dict) -> dict:
    """Tính thành tiền từng dòng, tạm tính, giảm giá, VAT, tổng. Dòng chưa có giá làm tổng thành None."""
    rows = []
    missing = False
    subtotal = 0.0
    for item in data.get("items", []):
        qty = float(item.get("qty", 1) or 0)
        price = item.get("price")
        gift = bool(item.get("gift"))
        if gift:
            amount = 0.0
        elif price is None:
            amount = None
            missing = True
        else:
            amount = qty * float(price) * (1 - float(item.get("discount_percent", 0) or 0) / 100)
            subtotal += amount
        rows.append({**item, "qty": qty, "amount": amount, "gift": gift})

    disc = data.get("discount") or {}
    if isinstance(disc, (int, float)):
        disc = {"amount": disc}
    discount = float(disc.get("amount", 0) or 0)
    if disc.get("percent"):
        discount = subtotal * float(disc["percent"]) / 100
    after = subtotal - discount
    vat_percent = data.get("vat_percent")
    vat = after * float(vat_percent) / 100 if vat_percent else 0.0
    total = after + vat

    return {
        "rows": rows,
        "missing": missing,
        "subtotal": subtotal,
        "discount": discount,
        "discount_label": disc.get("label") or (f"Giảm giá {disc['percent']}%" if disc.get("percent") else "Giảm giá"),
        "vat_percent": vat_percent,
        "vat": vat,
        "total": None if missing else total,
    }


# ---------------------------------------------------------------- HTML

CSS = """
@page { size: A4; margin: 16mm 15mm 18mm;
  @bottom-left { content: var(--foot); font: 500 8pt 'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif; color: #8a8f98 }
  @bottom-right { content: "Trang " counter(page) " / " counter(pages); font: 500 8pt 'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif; color: #8a8f98 }
}
@page :first { margin: 0; @bottom-left { content: none } @bottom-right { content: none } }
* { box-sizing: border-box; margin: 0; padding: 0 }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact }
body { font-family: 'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif; color: #1f2430; font-size: 9.6pt; line-height: 1.55; background: #fff }
a { color: inherit; text-decoration: none }
.p { color: var(--c) }

/* Bìa */
.cover { height: 297mm; width: 210mm; position: relative; overflow: hidden; break-after: page; background: var(--c); color: #fff; padding: 22mm 20mm 18mm; display: flex; flex-direction: column }
.cover::before { content: ""; position: absolute; right: -60mm; top: -50mm; width: 170mm; height: 170mm; border-radius: 50%; background: rgba(255,255,255,.07) }
.cover::after { content: ""; position: absolute; right: 25mm; top: 70mm; width: 80mm; height: 80mm; border-radius: 50%; border: 1.2mm solid rgba(255,255,255,.12) }
.cover .logo { height: 16mm; position: relative; z-index: 1; display: flex; align-items: center; gap: 4mm }
.cover .logo img { max-height: 16mm; max-width: 70mm; object-fit: contain; background: #fff; border-radius: 3mm; padding: 2mm 3mm }
.badge { width: 16mm; height: 16mm; border-radius: 4mm; background: #fff; color: var(--c); display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 16pt }
.cover .brand { font-weight: 700; font-size: 13pt; letter-spacing: .02em }
.cover .mid { margin-top: auto; position: relative; z-index: 1 }
.cover .kicker { font-size: 10pt; letter-spacing: .32em; text-transform: uppercase; opacity: .8; font-weight: 600 }
.cover h1 { font-size: 40pt; line-height: 1.08; font-weight: 800; margin: 5mm 0 4mm; letter-spacing: -.01em }
.cover .sub { font-size: 13pt; opacity: .9; max-width: 150mm; line-height: 1.45 }
.cover .to { margin-top: 14mm; background: #fff; color: #1f2430; border-radius: 4mm; padding: 7mm 8mm; display: grid; grid-template-columns: 1.5fr 1fr; gap: 6mm; position: relative; z-index: 1 }
.cover .to small { display: block; font-size: 7.6pt; letter-spacing: .14em; text-transform: uppercase; color: #8a8f98; font-weight: 600 }
.cover .to b { font-size: 14pt; color: var(--c); display: block; line-height: 1.3 }
.cover .to .meta div { display: flex; justify-content: space-between; gap: 4mm; border-bottom: 1px solid #eef0f3; padding: 1.2mm 0; font-size: 9pt }
.cover .to .meta div:last-child { border: 0 }
.cover .foot { margin-top: 12mm; font-size: 8.4pt; opacity: .85; line-height: 1.6; position: relative; z-index: 1 }

/* Khối nội dung */
h2 { font-size: 15pt; font-weight: 800; color: #1f2430; margin: 0 0 3.5mm; display: flex; align-items: center; gap: 3mm; break-after: avoid }
h2 .n { width: 8mm; height: 8mm; border-radius: 2mm; background: var(--c); color: #fff; font-size: 10pt; display: inline-flex; align-items: center; justify-content: center }
section { margin-bottom: 9mm }
.lead { font-size: 10.4pt; color: #3a404c; margin-bottom: 5mm }
.parties { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; break-inside: avoid }
.box { border: 1px solid #e3e6ea; border-radius: 3mm; padding: 4.5mm 5mm; break-inside: avoid }
.box small { font-size: 7.6pt; letter-spacing: .14em; text-transform: uppercase; color: var(--c); font-weight: 700 }
.box b { display: block; font-size: 11pt; margin: 1mm 0 1.5mm }
.box p { font-size: 9pt; color: #4b5260 }
.stats { display: grid; grid-template-columns: repeat(var(--cols), 1fr); gap: 4mm; margin: 5mm 0; break-inside: avoid }
.stat { background: var(--t); border-radius: 3mm; padding: 4mm 5mm }
.stat b { display: block; font-size: 17pt; font-weight: 800; color: var(--c); line-height: 1.15 }
.stat span { font-size: 8.6pt; color: #4b5260 }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm }
.card { border: 1px solid #e3e6ea; border-top: 1.2mm solid var(--c); border-radius: 3mm; padding: 4.5mm 5mm; break-inside: avoid }
.card.wide { grid-column: 1 / -1 }
.card h3 { font-size: 11pt; font-weight: 700; margin-bottom: 1.5mm }
.card p { color: #4b5260; font-size: 9pt; margin-bottom: 1.5mm }
ul.tick { list-style: none }
ul.tick li { position: relative; padding-left: 5.5mm; margin: .9mm 0; font-size: 9.2pt }
ul.tick li::before { content: ""; position: absolute; left: 0; top: 1.6mm; width: 3mm; height: 3mm; border-radius: 50%; background: var(--c); box-shadow: inset 0 0 0 .8mm #fff, 0 0 0 .25mm var(--c) }

/* Bảng giá */
table { width: 100%; border-collapse: collapse; font-size: 9.2pt }
thead { display: table-header-group }
th { background: var(--c); color: #fff; font-weight: 600; text-align: left; padding: 2.6mm 2.4mm; font-size: 8.6pt }
th:first-child { border-radius: 2mm 0 0 0 } th:last-child { border-radius: 0 2mm 0 0 }
td { padding: 2.6mm 2.4mm; border-bottom: 1px solid #e9ecef; vertical-align: top }
tr { break-inside: avoid }
tbody tr:nth-child(even) td { background: #fafbfc }
td.r, th.r { text-align: right; white-space: nowrap }
td.c, th.c { text-align: center }
td .d { display: block; color: #6b7280; font-size: 8.4pt; margin-top: .6mm }
.chip { display: inline-block; background: #fff4d6; color: #8a5a00; border: 1px dashed #e0a400; border-radius: 1.5mm; padding: .2mm 1.6mm; font-size: 8pt; font-weight: 600 }
.gift { display: inline-block; background: var(--t); color: var(--c); border-radius: 1.5mm; padding: .2mm 1.6mm; font-size: 8pt; font-weight: 700 }
s { color: #9aa0a8 }
.totals { margin-left: auto; width: 92mm; margin-top: 3mm; break-inside: avoid }
.totals div { display: flex; justify-content: space-between; padding: 1.4mm 2.4mm; font-size: 9.4pt }
.totals .grand { background: var(--c); color: #fff; border-radius: 2mm; font-weight: 800; font-size: 12pt; padding: 3mm 3.5mm; margin-top: 1.5mm }
.words { text-align: right; font-style: italic; color: #4b5260; margin-top: 2mm; font-size: 9pt; break-inside: avoid }
.pay { margin-top: 6mm; break-inside: avoid }
.pay h3, .bank h3 { font-size: 10.5pt; margin-bottom: 2mm }
.steps { counter-reset: s; break-inside: avoid }
.step { display: grid; grid-template-columns: 10mm 1fr 34mm; gap: 3mm; padding: 3mm 0; border-bottom: 1px solid #eef0f3; break-inside: avoid; align-items: start }
.step::before { counter-increment: s; content: counter(s); width: 8mm; height: 8mm; border-radius: 50%; background: var(--t); color: var(--c); font-weight: 800; display: flex; align-items: center; justify-content: center }
.step b { display: block; font-size: 10pt }
.step span { color: #4b5260; font-size: 9pt }
.step em { font-style: normal; text-align: right; font-weight: 700; color: var(--c); font-size: 9pt }
ol.terms { padding-left: 5mm }
ol.terms li { margin: 1.2mm 0; padding-left: 1mm }
.bank { margin-top: 5mm; background: var(--t); border-radius: 3mm; padding: 4mm 5mm; break-inside: avoid }
.bank div { display: grid; grid-template-columns: 34mm 1fr; font-size: 9.2pt; padding: .5mm 0 }
.sign { display: grid; grid-template-columns: 1fr 1fr; gap: 8mm; margin-top: 9mm; text-align: center; break-inside: avoid }
.sign small { display: block; color: #6b7280; font-size: 8.4pt }
.sign b { display: block; font-size: 10pt; text-transform: uppercase; margin-bottom: 1mm }
.sign .space { height: 26mm; display: flex; align-items: center; justify-content: center }
.sign .space img { max-height: 26mm; max-width: 60mm; object-fit: contain }
.sign .name { font-weight: 700 }
.note { margin-top: 4mm; font-size: 8.6pt; color: #6b7280 }
.wm { position: fixed; top: 45%; left: 0; right: 0; text-align: center; font-size: 72pt; font-weight: 800; color: rgba(200,30,40,.08); transform: rotate(-24deg); z-index: 9; pointer-events: none }
"""


def tint(hex_color: str, amount: float) -> str:
    """Pha màu thương hiệu với trắng (amount = phần trắng 0..1) để làm nền nhạt."""
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    mix = lambda c: round(c + (255 - c) * amount)  # noqa: E731

    return f"#{mix(r):02x}{mix(g):02x}{mix(b):02x}"


def contact_line(s: dict) -> str:
    bits = []
    if s.get("phone"):
        tel = re.sub(r"[^\d+]", "", s["phone"])
        bits.append(f'<a href="tel:{tel}">{esc(s["phone"])}</a>')
    if s.get("email"):
        bits.append(f'<a href="mailto:{esc(s["email"])}">{esc(s["email"])}</a>')
    if s.get("website"):
        url = s["website"] if s["website"].startswith("http") else "https://" + s["website"]
        bits.append(f'<a href="{esc(url)}">{esc(s["website"])}</a>')

    return " · ".join(bits)


def cover(d: dict, base: Path) -> str:
    s, c, q = d["seller"], d["customer"], d["quote"]
    logo = file_uri(s.get("logo"), base)
    mark = f'<img src="{logo}" alt="">' if logo else f'<div class="badge">{esc(initials(s.get("brand") or s["name"]))}</div>'
    brand = "" if logo else f'<div class="brand">{esc(s.get("brand") or s["name"])}</div>'
    issued = parse_date(q.get("date"))
    valid = q.get("valid_days", 15)
    until = issued + timedelta(days=int(valid)) if valid else None
    meta = [("Số báo giá", q.get("no") or "—"), ("Ngày lập", vn_date(issued))]
    if until:
        meta.append(("Hiệu lực đến", vn_date(until)))
    if q.get("prepared_by"):
        meta.append(("Người lập", q["prepared_by"]))
    meta_html = "".join(f"<div><span>{esc(k)}</span><b style='font-size:9pt;color:#1f2430;display:inline'>{esc(v)}</b></div>" for k, v in meta)
    who = c.get("contact")
    legal = " · ".join(x for x in [s["name"], f"MST {s['tax_code']}" if s.get("tax_code") else "", s.get("address", "")] if x)

    return f"""
<div class="cover">
  <div class="logo">{mark}{brand}</div>
  <div class="mid">
    <div class="kicker">{esc(q.get("kicker") or "Báo giá")}</div>
    <h1>{esc(q.get("title") or "Báo giá dịch vụ")}</h1>
    <div class="sub">{esc(q.get("subtitle") or "")}</div>
    <div class="to">
      <div><small>Kính gửi</small><b>{esc(c["name"])}</b><div style="font-size:9pt;color:#4b5260">{esc(who or "")}</div></div>
      <div class="meta">{meta_html}</div>
    </div>
  </div>
  <div class="foot">{esc(legal)}<br>{contact_line(s)}</div>
</div>"""


def parties(d: dict) -> str:
    s, c = d["seller"], d["customer"]

    def lines(x: dict, keys: list[tuple[str, str]]) -> str:
        return "".join(f"<p>{label}{esc(x[k])}</p>" for k, label in keys if x.get(k))

    seller = lines(s, [("tax_code", "MST: "), ("address", ""), ("representative", "Đại diện: ")]) + (f"<p>{contact_line(s)}</p>" if contact_line(s) else "")
    cust = lines(c, [("contact", "Người liên hệ: "), ("tax_code", "MST: "), ("address", ""), ("phone", "Điện thoại: "), ("email", "Email: ")])

    return f"""<div class="parties">
  <div class="box"><small>Bên báo giá</small><b>{esc(s["name"])}</b>{seller}</div>
  <div class="box"><small>Khách hàng</small><b>{esc(c["name"])}</b>{cust or "<p>—</p>"}</div>
</div>"""


def overview(d: dict, num: list) -> str:
    intro = d.get("intro")
    stats = d.get("highlights") or []
    if not intro and not stats:
        return f"<section>{parties(d)}</section>"
    num[0] += 1
    stat_html = ""
    if stats:
        stat_html = f'<div class="stats" style="--cols:{min(len(stats), 4)}">' + "".join(
            f'<div class="stat"><b>{esc(x.get("value"))}</b><span>{esc(x.get("label"))}</span></div>' for x in stats) + "</div>"
    intro_html = "".join(f'<p class="lead">{esc(p)}</p>' for p in (intro if isinstance(intro, list) else [intro] if intro else []))

    return f'<section><h2><span class="n">{num[0]}</span>{esc(d.get("overview_title") or "Tổng quan")}</h2>{intro_html}{stat_html}{parties(d)}</section>'


def scope(d: dict, num: list) -> str:
    blocks = d.get("sections") or []
    if not blocks:
        return ""
    num[0] += 1
    cards = []
    for b in blocks:
        desc = f'<p>{esc(b["desc"])}</p>' if b.get("desc") else ""
        items = "".join(f"<li>{esc(x)}</li>" for x in b.get("items", []))
        wide = " wide" if b.get("wide") or len(blocks) == 1 else ""
        cards.append(f'<div class="card{wide}"><h3>{esc(b["title"])}</h3>{desc}<ul class="tick">{items}</ul></div>')

    return f'<section><h2><span class="n">{num[0]}</span>{esc(d.get("scope_title") or "Phạm vi công việc")}</h2><div class="cards">{"".join(cards)}</div></section>'


def pricing(d: dict, num: list) -> str:
    cur = d["quote"].get("currency", "đ")
    t = compute(d)
    num[0] += 1
    body = []
    for i, r in enumerate(t["rows"], 1):
        desc = f'<span class="d">{esc(r["desc"])}</span>' if r.get("desc") else ""
        if r["gift"]:
            listed = f'<s>{money(r["list_price"], cur)}</s> ' if r.get("list_price") else ""
            price = f'{listed}<span class="gift">Tặng</span>'
            amount = '<span class="gift">0</span>'
        elif r.get("price") is None:
            price = amount = '<span class="chip">Chờ báo giá</span>'
        else:
            pct = r.get("discount_percent")
            price = money(r["price"], cur) + (f'<span class="d">giảm {esc(pct)}%</span>' if pct else "")
            amount = money(r["amount"], cur)
        qty = f'{r["qty"]:g}'.replace(".", ",")
        body.append(f'<tr><td class="c">{i}</td><td><b>{esc(r["name"])}</b>{desc}</td><td class="c">{esc(r.get("unit", ""))}</td><td class="c">{qty}</td><td class="r">{price}</td><td class="r">{amount}</td></tr>')

    pending = '<span class="chip" style="background:#fff;">Chờ đủ giá</span>'
    tot = [f'<div><span>Tạm tính</span><b>{pending if t["missing"] else money(t["subtotal"], cur)}</b></div>']
    if t["discount"]:
        disc_val = pending if t["missing"] and (d.get("discount") or {}).get("percent") else "− " + money(t["discount"], cur)
        tot.append(f'<div><span>{esc(t["discount_label"])}</span><b>{disc_val}</b></div>')
    if t["vat_percent"]:
        tot.append(f'<div><span>VAT {t["vat_percent"]:g}%</span><b>{pending if t["missing"] else money(t["vat"], cur)}</b></div>')
    elif d.get("vat_note"):
        tot.append(f'<div><span>{esc(d["vat_note"])}</span><b></b></div>')
    tot.append(f'<div class="grand"><span>{esc(d.get("total_label") or "Tổng thanh toán")}</span><span>{pending if t["missing"] else money(t["total"], cur)}</span></div>')
    words = "" if t["missing"] or cur not in ("đ", "VNĐ", "VND", "đồng") else f'<div class="words">Bằng chữ: {vn_words(t["total"])}.</div>'

    pay_html = ""
    payments = d.get("payments") or []
    if payments:
        rows = []
        for i, p in enumerate(payments, 1):
            if "amount" in p:
                val = money(p["amount"], cur)
            elif t["total"] is not None and p.get("percent") is not None:
                val = money(t["total"] * float(p["percent"]) / 100, cur)
            else:
                val = '<span class="chip">Theo tổng</span>'
            pct = f'{p["percent"]:g}%' if p.get("percent") is not None else ""
            rows.append(f'<tr><td class="c">{i}</td><td>{esc(p.get("label", ""))}</td><td class="c">{pct}</td><td class="r">{val}</td></tr>')
        pay_html = f'<div class="pay"><h3>Tiến độ thanh toán</h3><table><thead><tr><th class="c" style="width:10mm">Đợt</th><th>Thời điểm</th><th class="c" style="width:22mm">Tỉ lệ</th><th class="r" style="width:38mm">Số tiền</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'

    note = f'<p class="note">{esc(d["price_note"])}</p>' if d.get("price_note") else ""

    brk = "" if d.get("pricing_same_page") else ' style="break-before:page"'

    return f"""<section{brk}><h2><span class="n">{num[0]}</span>{esc(d.get("pricing_title") or "Bảng giá")}</h2>
<table><thead><tr><th class="c" style="width:9mm">#</th><th>Hạng mục</th><th class="c" style="width:16mm">ĐVT</th><th class="c" style="width:11mm">SL</th><th class="r" style="width:30mm">Đơn giá</th><th class="r" style="width:32mm">Thành tiền</th></tr></thead>
<tbody>{"".join(body)}</tbody></table>
<div class="totals">{"".join(tot)}</div>{words}{note}{pay_html}</section>"""


def timeline(d: dict, num: list) -> str:
    steps = d.get("timeline") or []
    if not steps:
        return ""
    num[0] += 1
    rows = "".join(
        f'<div class="step"><div><b>{esc(s.get("step"))}</b><span>{esc(s.get("detail", ""))}</span></div><em>{esc(s.get("duration", ""))}</em></div>'
        for s in steps)

    return f'<section><h2><span class="n">{num[0]}</span>{esc(d.get("timeline_title") or "Quy trình và thời gian")}</h2><div class="steps">{rows}</div></section>'


def terms_sign(d: dict, num: list, base: Path) -> str:
    s, c = d["seller"], d["customer"]
    terms = d.get("terms") or []
    num[0] += 1
    terms_html = "".join(f"<li>{esc(x)}</li>" for x in terms)
    bank = s.get("bank") or {}
    bank_html = ""
    if bank.get("account"):
        rows = [("Ngân hàng", bank.get("name")), ("Số tài khoản", bank.get("account")), ("Chủ tài khoản", bank.get("holder") or s["name"]), ("Nội dung", bank.get("memo"))]
        bank_html = '<div class="bank"><h3>Thông tin chuyển khoản</h3>' + "".join(f"<div><span>{k}</span><b>{esc(v)}</b></div>" for k, v in rows if v) + "</div>"
    sig = file_uri(s.get("signature"), base)
    sig_html = f'<img src="{sig}" alt="">' if sig else ""

    return f"""<section style="break-inside:avoid-page"><h2><span class="n">{num[0]}</span>{esc(d.get("terms_title") or "Điều khoản và xác nhận")}</h2>
<ol class="terms">{terms_html}</ol>{bank_html}
<div class="sign">
  <div><b>Đại diện khách hàng</b><small>(Ký, ghi rõ họ tên)</small><div class="space"></div><div class="name">{esc(c.get("contact") or "")}</div></div>
  <div><b>Đại diện {esc(s.get("brand") or s["name"])}</b><small>{esc(s.get("representative_title") or "(Ký, ghi rõ họ tên)")}</small><div class="space">{sig_html}</div><div class="name">{esc(s.get("representative") or "")}</div></div>
</div></section>"""


def build_html(d: dict, base: Path) -> str:
    color = (d.get("theme") or {}).get("color") or "#1f5eff"
    foot = d["seller"].get("brand") or d["seller"]["name"]
    foot = f'{foot} · Báo giá {d["quote"].get("no") or ""}'.strip(" ·")
    num = [0]
    parts = [
        cover(d, base),
        '<main>',
        overview(d, num),
        scope(d, num),
        pricing(d, num),
        timeline(d, num),
        terms_sign(d, num, base),
        '</main>',
    ]
    wm = f'<div class="wm">{esc(d["watermark"])}</div>' if d.get("watermark") else ""
    font = (d.get("theme") or {}).get("font") or "Be Vietnam Pro"
    font_link = f'<link href="https://fonts.googleapis.com/css2?family={font.replace(" ", "+")}:wght@400;500;600;700;800&display=swap&subset=vietnamese" rel="stylesheet">'
    css = CSS.replace("'Be Vietnam Pro'", f"'{font}'")
    root = f":root{{--c:{color};--t:{tint(color, 0.9)};--foot:{json.dumps(foot, ensure_ascii=False)}}}"

    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Báo giá {esc(d["quote"].get("no") or "")} - {esc(d["customer"]["name"])}</title>'
            f'{font_link}<style>{root}{css}</style></head><body>{wm}{"".join(parts)}</body></html>')


# ---------------------------------------------------------------- PDF

def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and Path(c).exists():
            return c

    raise SystemExit("Không tìm thấy Chrome/Edge. Cài Chrome hoặc đặt biến môi trường CHROME_PATH tới file chạy của trình duyệt.")


def flatten_pdf(src: Path, dst: Path, dpi: int = 190, quality: int = 88) -> dict:
    """PDF 'an toàn cho điện thoại': ảnh JPEG từng trang + lớp chữ vô hình + giữ liên kết."""
    import fitz  # PyMuPDF
    from PIL import Image

    source = fitz.open(src)
    target = fitz.open()
    font_file = next((f for f in FONT_CANDIDATES if Path(f).exists()), None)
    for page in source:
        pix = page.get_pixmap(dpi=dpi, alpha=False)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=quality, subsampling=0, optimize=True)
        out = target.new_page(width=page.rect.width, height=page.rect.height)
        out.insert_image(out.rect, stream=buf.getvalue())
        if font_file:
            out.insert_font(fontname="qf", fontfile=font_file)
            for x0, y0, x1, y1, word, *_ in page.get_text("words"):
                hgt = max(y1 - y0, 1)
                out.insert_text((x0, y1 - hgt * 0.22), word + " ", fontname="qf", fontsize=hgt * 0.82, render_mode=3)
        for link in page.get_links():
            if link.get("kind") == fitz.LINK_URI and link.get("uri"):
                out.insert_link({"kind": fitz.LINK_URI, "from": link["from"], "uri": link["uri"]})
    target.set_metadata(dict(source.metadata or {}))
    pages = target.page_count
    target.save(dst, garbage=4, deflate=True)
    target.close()
    source.close()

    return {"pages": pages, "kb": dst.stat().st_size // 1024}


def validate(d: dict) -> None:
    errs = []
    if not (d.get("seller") or {}).get("name"):
        errs.append("thiếu seller.name (tên bên báo giá)")
    if not (d.get("customer") or {}).get("name"):
        errs.append("thiếu customer.name (tên khách hàng)")
    if not d.get("items"):
        errs.append("thiếu items (danh sách hạng mục)")
    for i, it in enumerate(d.get("items") or [], 1):
        if not it.get("name"):
            errs.append(f"items[{i}] thiếu name")
    pays = [p for p in d.get("payments") or [] if p.get("percent") is not None]
    if pays and abs(sum(float(p["percent"]) for p in pays) - 100) > 0.01 and not any("amount" in p for p in d.get("payments")):
        errs.append(f"các đợt thanh toán cộng lại {sum(float(p['percent']) for p in pays):g}%, chưa bằng 100%")
    if errs:
        raise SystemExit("Dữ liệu báo giá chưa hợp lệ:\n  - " + "\n  - ".join(errs))


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--example" in sys.argv:
        src = ROOT / "assets" / "example.json"
        out_dir = Path(args[0]) if args else Path.cwd()
    else:
        if not args:
            raise SystemExit(__doc__)
        src = Path(args[0])
        out_dir = Path(args[1]) if len(args) > 1 else src.parent
    d = json.loads(src.read_text(encoding="utf-8"))
    d.setdefault("quote", {})
    validate(d)
    out_dir.mkdir(parents=True, exist_ok=True)

    name = f"bao-gia-{slug(d['quote'].get('no') or 'moi')}-{slug(d['customer']['name'])}"
    html_path = (out_dir / f"{name}.html").resolve()
    pdf_path = (out_dir / f"{name}.pdf").resolve()
    html_path.write_text(build_html(d, src.parent.resolve()), encoding="utf-8")
    subprocess.run(
        [find_chrome(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=20000",
         f"--print-to-pdf={pdf_path}", html_path.as_uri()],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180,
    )
    t = compute(d)
    total = "chưa đủ giá" if t["total"] is None else money(t["total"], d["quote"].get("currency", "đ"))
    print(f"HTML: {html_path}")
    print(f"Tổng thanh toán: {total}")

    if "--vector" in sys.argv:
        print(f"PDF : {pdf_path} (vector)")
        return
    try:
        import fitz  # noqa: F401
        import PIL  # noqa: F401
    except ImportError:
        print(f"PDF : {pdf_path} (vector; cài `pip install pymupdf pillow` để có bản an toàn cho điện thoại)")
        return
    vector = pdf_path.with_name(pdf_path.stem + "-vector.pdf")
    pdf_path.replace(vector)
    stats = flatten_pdf(vector, pdf_path)
    if "--keep-vector" in sys.argv:
        print(f"PDF vector (in ấn): {vector}")
    else:
        vector.unlink()
    print(f"PDF : {pdf_path} ({stats['pages']} trang, {stats['kb']} KB)")


if __name__ == "__main__":
    main()
