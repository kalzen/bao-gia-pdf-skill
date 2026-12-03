"""Dựng BÁO GIÁ PDF (kèm HTML) từ một file JSON, bằng Chrome/Edge chạy ngầm.

Dùng:
    python scripts/build_quote.py <bao-gia.json> [thu-muc-ra] [--vector] [--keep-vector]
    python scripts/build_quote.py <bao-gia.json> --check      # chỉ báo thông tin còn thiếu, không dựng
    python scripts/build_quote.py --example [thu-muc-ra]      # dựng báo giá mẫu assets/example/example.json

- Cấu trúc JSON: references/schema.md. Hỗ trợ nhiều dịch vụ (`services`), mỗi dịch vụ có ảnh, mô tả, hạng mục;
  giai đoạn triển khai (`phases`) có biểu đồ tiến độ; đợt thanh toán gắn với giai đoạn; ảnh bìa, ảnh hiện trạng, logo.
- Mặc định xuất PDF "an toàn cho điện thoại" (ảnh từng trang + lớp chữ vô hình + giữ liên kết), vì trình xem PDF
  trong Zalo, Messenger, Gmail trên điện thoại hay vẽ sai lớp trong suốt của PDF vector. --keep-vector giữ thêm
  bản vector để in, --vector chỉ xuất bản vector.
- Cần: Python 3.9+, Chrome hoặc Edge (hoặc biến môi trường CHROME_PATH). Nên có `pip install pymupdf pillow`
  (làm phẳng PDF, thu nhỏ ảnh nhúng, cắt viền logo); thiếu thì vẫn chạy, chỉ ra PDF vector.
- Không bịa giá: hạng mục "price": null hiện ô [Chờ báo giá], tổng hiện [Chờ đủ giá].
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
EXAMPLE = ROOT / "assets" / "example" / "example.json"

CHROME_CANDIDATES = [
    os.environ.get("CHROME_PATH", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium",
    "/usr/bin/chromium-browser", "/usr/bin/microsoft-edge",
]
FONT_CANDIDATES = [
    "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
]


# ================================================================ tiện ích

def esc(text: object) -> str:
    return html.escape(str(text if text is not None else ""))


def slug(text: str) -> str:
    text = unicodedata.normalize("NFD", str(text)).replace("đ", "d").replace("Đ", "D")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")

    return re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower() or "khach-hang"


def num(value: float) -> str:
    """Số kiểu Việt Nam: 4.8 -> '4,8', 1250 -> '1.250'."""
    text = f"{value:,.2f}".rstrip("0").rstrip(".")

    return text.replace(",", "X").replace(".", ",").replace("X", ".")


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
    """Số tiền bằng chữ (đồng), ví dụ 3.400.000 -> 'Ba triệu bốn trăm nghìn đồng'."""
    value = int(round(value))
    if value == 0:
        return "Không đồng"
    units = ["", " nghìn", " triệu", " tỷ", " nghìn tỷ", " triệu tỷ"]
    groups: list[int] = []
    while value:
        groups.append(value % 1000)
        value //= 1000
    out = [_three(groups[i], i < len(groups) - 1) + units[i] for i in range(len(groups) - 1, -1, -1) if groups[i]]
    text = " ".join(out).strip()

    return text[0].upper() + text[1:] + " đồng"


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


def tint(hex_color: str, amount: float) -> str:
    """Pha màu với trắng (amount 0..1 là phần trắng)."""
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))

    return "#" + "".join(f"{round(c + (255 - c) * amount):02x}" for c in (r, g, b))


class Images:
    """Nhúng ảnh vào HTML (data URI). Có Pillow thì thu nhỏ ảnh lớn và cắt viền trắng của logo."""

    def __init__(self, base: Path):
        self.base = base
        self.missing: list[str] = []

    def uri(self, path: str | None, max_px: int = 1600, trim: bool = False) -> str | None:
        if not path:
            return None
        p = Path(path)
        if not p.is_absolute():
            p = (self.base / p).resolve()
        if not p.exists():
            self.missing.append(str(p))
            return None
        if p.suffix.lower() == ".svg":
            return "data:image/svg+xml;base64," + base64.b64encode(p.read_bytes()).decode()
        try:
            from PIL import Image, ImageChops
        except ImportError:
            mime = mimetypes.guess_type(p.name)[0] or "image/png"

            return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
        im = Image.open(p)
        alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        if trim:
            rgb = im.convert("RGB")
            box = ImageChops.difference(rgb, Image.new("RGB", rgb.size, (255, 255, 255))).point(lambda v: 255 if v > 18 else 0).getbbox()
            if alpha:
                box = im.convert("RGBA").getchannel("A").getbbox() or box
            if box:
                pad = int(max(box[2] - box[0], box[3] - box[1]) * 0.04)
                im = im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.width), min(box[3] + pad, im.height)))
        if max(im.size) > max_px:
            im.thumbnail((max_px, max_px), Image.LANCZOS)
        buf = io.BytesIO()
        if alpha or trim:
            im.convert("RGBA").save(buf, "PNG", optimize=True)
            mime = "image/png"
        else:
            im.convert("RGB").save(buf, "JPEG", quality=86, optimize=True)
            mime = "image/jpeg"

        return f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode()


# ================================================================ dữ liệu và tính tiền

def services_of(d: dict) -> list[dict]:
    """Danh sách dịch vụ; file chỉ có `items` thì coi như một nhóm không tên."""
    if d.get("services"):
        return d["services"]

    return [{"name": "", "items": d.get("items", [])}]


def compute(d: dict) -> dict:
    groups, missing, subtotal = [], False, 0.0
    for s in services_of(d):
        rows, g_sum, g_missing = [], 0.0, False
        for it in s.get("items", []):
            qty = float(it.get("qty", 1) or 0)
            gift, optional = bool(it.get("gift")), bool(it.get("optional"))
            price = it.get("price")
            if gift:
                amount = 0.0
            elif price is None:
                amount = None
                if not optional:
                    g_missing = True
            else:
                amount = qty * float(price) * (1 - float(it.get("discount_percent", 0) or 0) / 100)
                if not optional:
                    g_sum += amount
            rows.append({**it, "qty": qty, "amount": amount, "gift": gift, "optional": optional})
        groups.append({"service": s, "rows": rows, "sum": g_sum, "missing": g_missing})
        subtotal += g_sum
        missing = missing or g_missing

    disc = d.get("discount") or {}
    if isinstance(disc, (int, float)):
        disc = {"amount": disc}
    discount = float(disc.get("amount", 0) or 0)
    if disc.get("percent"):
        discount = subtotal * float(disc["percent"]) / 100
    after = subtotal - discount
    vat_percent = d.get("vat_percent")
    vat = after * float(vat_percent) / 100 if vat_percent else 0.0

    return {
        "groups": groups, "missing": missing, "subtotal": subtotal,
        "discount": discount, "discount_is_percent": bool(disc.get("percent")),
        "discount_label": disc.get("label") or (f"Giảm giá {num(float(disc['percent']))}%" if disc.get("percent") else "Giảm giá"),
        "vat_percent": vat_percent, "vat": vat,
        "total": None if missing else after + vat,
    }


def pay_amount(p: dict, t: dict) -> float | None:
    if "amount" in p:
        return float(p["amount"])
    if t["total"] is not None and p.get("percent") is not None:
        return t["total"] * float(p["percent"]) / 100

    return None


# ================================================================ CSS

CSS = """
@page { size: A4; margin: 15mm 14mm 17mm;
  @bottom-left { content: var(--foot); font: 500 7.8pt var(--font), 'Segoe UI', Arial, sans-serif; color: #8a8f98 }
  @bottom-right { content: "Trang " counter(page) " / " counter(pages); font: 500 7.8pt var(--font), 'Segoe UI', Arial, sans-serif; color: #8a8f98 }
}
@page :first { margin: 0; @bottom-left { content: none } @bottom-right { content: none } }
* { box-sizing: border-box; margin: 0; padding: 0 }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact }
body { font-family: var(--font), 'Segoe UI', Arial, sans-serif; color: #1d2330; font-size: 9.4pt; line-height: 1.55; background: #fff }
a { color: inherit; text-decoration: none }
img { display: block }

/* ---------- Bìa ---------- */
.cover { width: 210mm; height: 297mm; position: relative; overflow: hidden; break-after: page; background: var(--c); color: #fff }
.cover .hero { position: absolute; inset: 0 0 auto 0; height: 178mm; background: var(--t2) }
.cover .hero img { width: 100%; height: 100%; object-fit: cover }
.cover .hero::after { content: ""; position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,.38) 0%, rgba(0,0,0,0) 28%, rgba(0,0,0,0) 55%, var(--c) 100%) }
.cover .top { position: absolute; left: 16mm; right: 16mm; top: 14mm; display: flex; justify-content: space-between; align-items: center; z-index: 2 }
.logo-card { display: flex; align-items: center; gap: 3.5mm; background: #fff; color: #1d2330; border-radius: 3.5mm; padding: 2.6mm 5mm 2.6mm 2.8mm; box-shadow: 0 2mm 6mm rgba(0,0,0,.18) }
.logo-card img { height: 12mm; width: 12mm; object-fit: contain }
.logo-card .badge { width: 12mm; height: 12mm; border-radius: 2.6mm; background: var(--c); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 12pt }
.logo-card b { display: block; font-size: 11.5pt; line-height: 1.15; letter-spacing: .02em }
.logo-card small { display: block; font-size: 6.8pt; color: #6b7280; letter-spacing: .14em; text-transform: uppercase; margin-top: .4mm }
.cover .qno { font-size: 8pt; letter-spacing: .16em; text-transform: uppercase; background: rgba(0,0,0,.4); padding: 1.6mm 3.4mm; border-radius: 10mm; font-weight: 700 }
.cover .body { position: absolute; left: 16mm; right: 16mm; bottom: 26mm; z-index: 2 }
.cover .kicker { font-size: 8.6pt; letter-spacing: .34em; text-transform: uppercase; font-weight: 800; color: var(--acc2) }
.cover h1 { font-size: 33pt; line-height: 1.08; font-weight: 800; margin: 2.6mm 0 3.2mm; letter-spacing: -.01em; max-width: 172mm }
.cover .sub { font-size: 11pt; opacity: .93; max-width: 165mm; line-height: 1.5 }
.cover .to { margin-top: 8mm; background: #fff; color: #1d2330; border-radius: 4mm; padding: 5.6mm 6.6mm; display: grid; grid-template-columns: 1.4fr 1fr; gap: 7mm }
.cover .to small { display: block; font-size: 7.2pt; letter-spacing: .16em; text-transform: uppercase; color: #8a8f98; font-weight: 800 }
.cover .to .who { font-size: 13.5pt; color: var(--c); font-weight: 800; line-height: 1.25; margin: .8mm 0 1mm }
.cover .to .meta div { display: flex; justify-content: space-between; gap: 4mm; border-bottom: 1px solid #eef0f3; padding: 1mm 0; font-size: 8.6pt }
.cover .to .meta div:last-child { border: 0 }
.cover .legal { position: absolute; left: 16mm; right: 16mm; bottom: 9mm; font-size: 7.6pt; opacity: .85; line-height: 1.6; z-index: 2 }

/* ---------- Khung chung ---------- */
section { margin-bottom: 7mm }
.pb { break-before: page }
.head { display: flex; align-items: flex-end; justify-content: space-between; border-bottom: .5mm solid var(--c); padding-bottom: 2.2mm; margin-bottom: 5mm; break-after: avoid }
.head .k { font-size: 7.4pt; letter-spacing: .22em; text-transform: uppercase; color: var(--acc); font-weight: 800 }
.head h2 { font-size: 16.5pt; font-weight: 800; line-height: 1.2; color: #1d2330 }
.head .n { font-size: 26pt; font-weight: 800; color: var(--t2); line-height: 1 }
h3 { font-size: 10.8pt; font-weight: 800; color: #1d2330; margin-bottom: 1.4mm; break-after: avoid }
.lead { font-size: 10pt; color: #3a404c; margin-bottom: 4mm }
.muted { color: #6b7280 }
.lbl { font-size: 7.2pt; letter-spacing: .14em; text-transform: uppercase; color: #8a8f98; font-weight: 800; margin: 1.6mm 0 .6mm }
ul.tick { list-style: none }
ul.tick li { position: relative; padding-left: 5mm; margin: .6mm 0; font-size: 8.8pt }
ul.tick li::before { content: ""; position: absolute; left: 0; top: 1.45mm; width: 2.7mm; height: 2.7mm; border-radius: 50%; background: var(--c); box-shadow: inset 0 0 0 .72mm #fff, 0 0 0 .25mm var(--c) }
.chips { display: flex; flex-wrap: wrap; gap: 1.4mm }
.chips span { background: var(--t); color: var(--c); border-radius: 1.6mm; padding: .4mm 2mm; font-size: 7.8pt; font-weight: 700 }
.chip { display: inline-block; background: #fff4d6; color: #8a5a00; border: 1px dashed #e0a400; border-radius: 1.5mm; padding: .1mm 1.6mm; font-size: 7.6pt; font-weight: 700; white-space: nowrap }
.gift { display: inline-block; background: var(--t); color: var(--c); border-radius: 1.5mm; padding: .1mm 1.6mm; font-size: 7.6pt; font-weight: 800 }
.opt { display: inline-block; background: #eef0f3; color: #4b5260; border-radius: 1.5mm; padding: .1mm 1.6mm; font-size: 7.4pt; font-weight: 700 }
s { color: #9aa0a8 }

/* ---------- Tổng quan ---------- */
.need { display: grid; grid-template-columns: 80mm 1fr; gap: 6mm; break-inside: avoid; margin-bottom: 4mm }
.need .ph { border-radius: 3.5mm; overflow: hidden; height: 64mm; background: var(--t) }
.need .ph img { width: 100%; height: 100%; object-fit: cover }
.need .cap { font-size: 7.4pt; color: #8a8f98; margin-top: 1.2mm }
.facts { display: grid; grid-template-columns: 1fr 1fr; gap: 1.6mm 4mm; margin: 2mm 0 1mm }
.facts div { font-size: 8.8pt; font-weight: 600; border-bottom: 1px dashed #e3e6ea; padding-bottom: .8mm }
.facts span { color: #8a8f98; display: block; font-size: 7pt; text-transform: uppercase; letter-spacing: .1em; font-weight: 700 }
.stats { display: grid; grid-template-columns: repeat(var(--cols), 1fr); gap: 3.5mm; margin: 2mm 0 5mm; break-inside: avoid }
.stat { background: var(--t); border-radius: 3mm; padding: 3.4mm 4.2mm; border-left: 1.2mm solid var(--c) }
.stat b { display: block; font-size: 15.5pt; font-weight: 800; color: var(--c); line-height: 1.15 }
.stat span { font-size: 8pt; color: #4b5260 }
.parties { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; break-inside: avoid }
.box { border: 1px solid #e3e6ea; border-radius: 3mm; padding: 3.8mm 4.4mm }
.box small { font-size: 7.2pt; letter-spacing: .16em; text-transform: uppercase; color: var(--acc); font-weight: 800 }
.box b { display: block; font-size: 10.4pt; margin: .8mm 0 1.2mm }
.box p { font-size: 8.5pt; color: #4b5260 }

/* ---------- Dịch vụ ---------- */
.svc-index { display: grid; grid-template-columns: repeat(var(--cols), 1fr); gap: 2.4mm; margin-bottom: 4mm; break-inside: avoid }
.svc-index div { border-radius: 2.4mm; padding: 2.6mm 3mm; background: #f6f7f9; border-top: 1mm solid var(--c) }
.svc-index em { font-style: normal; font-size: 7.2pt; font-weight: 800; color: var(--acc); letter-spacing: .1em }
.svc-index b { display: block; font-size: 8.4pt; line-height: 1.3; margin-top: .5mm }
.svc { display: grid; grid-template-columns: 64mm 1fr; gap: 5.5mm; padding: 4.2mm 0; border-bottom: 1px solid #e9ecef; break-inside: avoid }
.svc:last-child { border-bottom: 0 }
.svc .ph { border-radius: 3mm; overflow: hidden; height: 47mm; background: var(--t); position: relative }
.svc .ph img { width: 100%; height: 100%; object-fit: cover }
.svc .ph .code { position: absolute; left: 2.4mm; top: 2.4mm; background: var(--c); color: #fff; font-weight: 800; font-size: 7.8pt; border-radius: 1.6mm; padding: .5mm 2mm }
.svc .ph.noimg { display: flex; align-items: center; justify-content: center; color: var(--c); font-size: 22pt; font-weight: 800 }
.svc h3 { font-size: 11.6pt; margin-bottom: .8mm }
.svc p.sum { color: #4b5260; font-size: 8.7pt; margin-bottom: 1mm }
.svc .cols { display: grid; grid-template-columns: 1.3fr 1fr; gap: 4mm }
.svc .price { margin-top: 2.2mm; display: flex; justify-content: space-between; align-items: baseline; background: var(--t); border-radius: 2mm; padding: 1.6mm 3mm; font-size: 8.2pt }
.svc .price b { font-size: 10.6pt; color: var(--c) }

/* ---------- Giai đoạn ---------- */
.gantt { border: 1px solid #e3e6ea; border-radius: 3mm; padding: 3.2mm 4mm 2.4mm; margin-bottom: 5mm; break-inside: avoid }
.grow { display: grid; grid-template-columns: 52mm 1fr; align-items: center; min-height: 7.6mm }
.grow .nm { font-size: 8.2pt; font-weight: 700; padding-right: 3mm; line-height: 1.25 }
.grow .nm em { font-style: normal; color: var(--acc); font-weight: 800; margin-right: 1.4mm }
.track { position: relative; height: 7.6mm; display: grid; grid-template-columns: repeat(var(--units), 1fr) }
.track i { border-left: 1px dashed #e6e9ec }
.track i:last-child { border-right: 1px dashed #e6e9ec }
.bar { position: absolute; top: 1.6mm; height: 4.4mm; border-radius: 2.2mm; background: var(--c); color: #fff; font-size: 6.9pt; font-weight: 700; display: flex; align-items: center; gap: 1.2mm; padding: 0 1.8mm; white-space: nowrap; overflow: hidden }
.bar.alt { background: var(--acc) }
.bar { justify-content: center }
.paymk { position: absolute; top: 1.7mm; height: 4.2mm; line-height: 4.2mm; background: #fff7ec; color: #8a4d00; border: 1px solid #f1d3a8; border-radius: 1.2mm; padding: 0 1.4mm; font-size: 6.4pt; font-weight: 800; white-space: nowrap }
.gscale .track { height: 5mm }
.gscale .track i { border: 0; font-size: 6.8pt; color: #8a8f98; font-style: normal; text-align: center; line-height: 5mm; font-weight: 700 }
.phases { display: grid; grid-template-columns: 1fr 1fr; gap: 3.2mm }
.phase { border: 1px solid #e3e6ea; border-radius: 3mm; padding: 3.4mm 4mm; break-inside: avoid }
.phase .tag { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.2mm }
.phase .tag em { font-style: normal; background: var(--c); color: #fff; font-weight: 800; font-size: 7.4pt; border-radius: 1.4mm; padding: .3mm 1.8mm }
.phase .tag span { font-size: 7.8pt; font-weight: 800; color: var(--acc) }
.phase h3 { font-size: 10pt; margin-bottom: 1mm }
.phase .out { margin-top: 1.4mm; font-size: 8pt; color: #4b5260 }
.phase .out b { color: #1d2330 }
.phase .money { margin-top: 1.8mm; font-size: 7.9pt; background: #fff7ec; color: #8a4d00; border-radius: 1.6mm; padding: 1mm 2mm; font-weight: 700 }

/* ---------- Bảng giá ---------- */
table { width: 100%; border-collapse: collapse; font-size: 8.6pt }
thead { display: table-header-group }
th { background: var(--c); color: #fff; font-weight: 700; text-align: left; padding: 2.1mm 2.1mm; font-size: 7.8pt }
td { padding: 1.9mm 2.1mm; border-bottom: 1px solid #edf0f2; vertical-align: top }
tr { break-inside: avoid }
td.r, th.r { text-align: right; white-space: nowrap }
td.c, th.c { text-align: center }
td .d { display: block; color: #6b7280; font-size: 7.7pt; margin-top: .3mm }
tr.grp td { background: var(--t); font-weight: 800; color: var(--c); font-size: 8.8pt; padding: 2mm 2.1mm; border-bottom: 0 }
tr.grp td em { font-style: normal; background: var(--c); color: #fff; border-radius: 1.2mm; padding: 0 1.6mm; margin-right: 2mm; font-size: 7.4pt }
tr.sub td { font-weight: 800; border-bottom: 1.2px solid #d5dadf; background: #fbfbfc }
tr.optrow td { color: #6b7280 }
.sumgrid { display: grid; grid-template-columns: 1fr 86mm; gap: 7mm; margin-top: 5mm; break-inside: avoid; align-items: start }
.share .it { margin-bottom: 2mm }
.share .row { display: flex; justify-content: space-between; font-size: 8.2pt }
.share .row b { font-weight: 800 }
.share .bg { height: 2.2mm; background: #eef0f3; border-radius: 1.1mm; overflow: hidden; margin-top: .6mm }
.share .bg i { display: block; height: 100%; background: var(--c); border-radius: 1.1mm }
.share .it:nth-child(even) .bg i { background: var(--acc) }
.totals div { display: flex; justify-content: space-between; gap: 3mm; padding: 1.1mm 2.4mm; font-size: 9pt }
.totals div b, .totals div > span:last-child { white-space: nowrap }
.totals .grand { background: var(--c); color: #fff; border-radius: 2.4mm; font-weight: 800; font-size: 12.2pt; padding: 3.2mm 3.6mm; margin-top: 1.4mm }
.words { font-style: italic; color: #4b5260; margin-top: 2mm; font-size: 8.4pt; text-align: right }
.note { margin-top: 2.6mm; font-size: 8pt; color: #6b7280 }
.paytbl { margin-top: 6mm; break-inside: avoid }

/* ---------- Vì sao chọn, điều khoản, ký ---------- */
.why { display: grid; grid-template-columns: repeat(var(--cols), 1fr); gap: 3.2mm; margin-bottom: 5mm; break-inside: avoid }
.why div { background: #f6f7f9; border-radius: 3mm; padding: 3.6mm }
.why em { font-style: normal; display: inline-flex; width: 6.6mm; height: 6.6mm; border-radius: 50%; background: var(--c); color: #fff; font-weight: 800; font-size: 8.6pt; align-items: center; justify-content: center; margin-bottom: 1.4mm }
.why b { display: block; font-size: 9.2pt; margin-bottom: .5mm }
.why p { font-size: 8.1pt; color: #4b5260 }
ol.terms { padding-left: 5mm }
ol.terms li { margin: .9mm 0; padding-left: 1mm; font-size: 8.6pt }
.bank { margin-top: 4mm; background: var(--t); border-radius: 3mm; padding: 3.4mm 4.6mm; break-inside: avoid; display: grid; grid-template-columns: 1fr auto; gap: 4mm; align-items: center }
.bank .rows div { display: grid; grid-template-columns: 30mm 1fr; font-size: 8.6pt; padding: .2mm 0 }
.bank img { width: 27mm; height: 27mm; background: #fff; border-radius: 2mm; padding: 1.4mm }
.sign { display: grid; grid-template-columns: 1fr 1fr; gap: 8mm; margin-top: 7mm; text-align: center; break-inside: avoid }
.sign small { display: block; color: #6b7280; font-size: 7.8pt }
.sign b { display: block; font-size: 9.4pt; text-transform: uppercase; margin-bottom: .6mm }
.sign .space { height: 24mm; display: flex; align-items: center; justify-content: center }
.sign .space img { max-height: 24mm; max-width: 58mm; object-fit: contain }
.sign .name { font-weight: 800 }
.wm { position: fixed; top: 44%; left: 0; right: 0; text-align: center; font-size: 70pt; font-weight: 800; color: rgba(200,30,40,.07); transform: rotate(-24deg); z-index: 9; pointer-events: none }
"""


# ================================================================ khối HTML

def head(kicker: str, title: str, n: int) -> str:
    return f'<div class="head"><div><div class="k">{esc(kicker)}</div><h2>{esc(title)}</h2></div><div class="n">{n:02d}</div></div>'


def contact_line(s: dict) -> str:
    bits = []
    if s.get("phone"):
        bits.append(f'<a href="tel:{re.sub(r"[^0-9+]", "", s["phone"])}">{esc(s["phone"])}</a>')
    if s.get("email"):
        bits.append(f'<a href="mailto:{esc(s["email"])}">{esc(s["email"])}</a>')
    if s.get("website"):
        url = s["website"] if s["website"].startswith("http") else "https://" + s["website"]
        bits.append(f'<a href="{esc(url)}">{esc(s["website"])}</a>')

    return " · ".join(bits)


def logo_card(s: dict, img: Images) -> str:
    logo = img.uri(s.get("logo"), 600, trim=True)
    mark = f'<img src="{logo}" alt="">' if logo else f'<div class="badge">{esc(initials(s.get("brand") or s["name"]))}</div>'
    tag = f'<small>{esc(s["tagline"])}</small>' if s.get("tagline") else ""

    return f'<div class="logo-card">{mark}<div><b>{esc(s.get("brand") or s["name"])}</b>{tag}</div></div>'


def cover(d: dict, img: Images) -> str:
    s, c, q = d["seller"], d["customer"], d["quote"]
    hero = img.uri(q.get("cover_image"), 2000)
    issued = parse_date(q.get("date"))
    valid = q.get("valid_days", 15)
    meta = [("Số báo giá", q.get("no") or "—"), ("Ngày lập", vn_date(issued))]
    if valid:
        meta.append(("Hiệu lực đến", vn_date(issued + timedelta(days=int(valid)))))
    if q.get("prepared_by"):
        meta.append(("Người lập", q["prepared_by"]))
    meta_html = "".join(f"<div><span>{esc(k)}</span><b>{esc(v)}</b></div>" for k, v in meta)
    legal = " · ".join(x for x in [s["name"], f"MST {s['tax_code']}" if s.get("tax_code") else "", s.get("address", "")] if x)
    who2 = " · ".join(x for x in [c.get("contact"), (d.get("project") or {}).get("name")] if x)

    return f"""<div class="cover">
  <div class="hero">{f'<img src="{hero}" alt="">' if hero else ""}</div>
  <div class="top">{logo_card(s, img)}<div class="qno">{esc(q.get("no") or "Báo giá")}</div></div>
  <div class="body">
    <div class="kicker">{esc(q.get("kicker") or "Báo giá")}</div>
    <h1>{esc(q.get("title") or "Báo giá dịch vụ")}</h1>
    <div class="sub">{esc(q.get("subtitle") or "")}</div>
    <div class="to"><div><small>Kính gửi</small><div class="who">{esc(c["name"])}</div><div class="muted" style="font-size:8.6pt">{esc(who2)}</div></div>
    <div class="meta">{meta_html}</div></div>
  </div>
  <div class="legal">{esc(legal)}<br>{contact_line(s)}</div>
</div>"""


def parties(d: dict) -> str:
    s, c = d["seller"], d["customer"]

    def lines(x: dict, keys: list) -> str:
        return "".join(f"<p>{label}{esc(x[k])}</p>" for k, label in keys if x.get(k))

    seller = lines(s, [("tax_code", "MST: "), ("address", ""), ("representative", "Đại diện: ")])
    if contact_line(s):
        seller += f"<p>{contact_line(s)}</p>"
    cust = lines(c, [("contact", "Người liên hệ: "), ("tax_code", "MST: "), ("address", ""), ("phone", "Điện thoại: "), ("email", "Email: ")])

    return (f'<div class="parties"><div class="box"><small>Bên báo giá</small><b>{esc(s["name"])}</b>{seller}</div>'
            f'<div class="box"><small>Khách hàng</small><b>{esc(c["name"])}</b>{cust or "<p>—</p>"}</div></div>')


def overview(d: dict, img: Images, n: int) -> str:
    p = d.get("project") or {}
    intro = d.get("intro")
    intro_html = "".join(f'<p class="lead">{esc(x)}</p>' for x in (intro if isinstance(intro, list) else [intro] if intro else []))
    facts = "".join(f"<div><span>{esc(k)}</span>{esc(v)}</div>" for k, v in (p.get("facts") or {}).items())
    needs = "".join(f"<li>{esc(x)}</li>" for x in p.get("needs", []))
    goals = "".join(f"<li>{esc(x)}</li>" for x in p.get("goals", []))
    photo = img.uri(p.get("image"))
    need_html = ""
    if needs or facts or photo:
        left = f'<div><div class="ph"><img src="{photo}" alt=""></div><div class="cap">{esc(p.get("image_caption", ""))}</div></div>' if photo else ""
        right = (f'<h3>{esc(p.get("name") or "Dự án")}</h3>' + (f'<div class="facts">{facts}</div>' if facts else "")
                 + (f'<div class="lbl">Anh chị cần</div><ul class="tick">{needs}</ul>' if needs else "")
                 + (f'<div class="lbl">Mục tiêu</div><ul class="tick">{goals}</ul>' if goals else ""))
        need_html = f'<div class="need"{"" if photo else " style=grid-template-columns:1fr"}>{left}<div>{right}</div></div>'
    stats = d.get("highlights") or []
    stat_html = ""
    if stats:
        stat_html = f'<div class="stats" style="--cols:{min(len(stats), 4)}">' + "".join(
            f'<div class="stat"><b>{esc(x.get("value"))}</b><span>{esc(x.get("label"))}</span></div>' for x in stats) + "</div>"

    return f'<section>{head("Tổng quan", d.get("overview_title") or "Hiểu nhu cầu của anh chị", n)}{intro_html}{need_html}{stat_html}{parties(d)}</section>'


def services_html(d: dict, t: dict, img: Images, n: int) -> str:
    cur = d["quote"].get("currency", "đ")
    svcs = d["services"]
    index = f'<div class="svc-index" style="--cols:{min(len(svcs), 5)}">' + "".join(
        f'<div><em>{esc(s.get("code") or f"DV{i}")}</em><b>{esc(s["name"])}</b></div>' for i, s in enumerate(svcs, 1)) + "</div>"
    blocks = []
    for i, (s, g) in enumerate(zip(svcs, t["groups"]), 1):
        code = esc(s.get("code") or f"DV{i}")
        photo = img.uri(s.get("image"))
        ph = f'<div class="ph"><img src="{photo}" alt=""><span class="code">{code}</span></div>' if photo else f'<div class="ph noimg">{code}</div>'
        inc = "".join(f"<li>{esc(x)}</li>" for x in s.get("includes", []))
        deliv = "".join(f"<span>{esc(x)}</span>" for x in s.get("deliverables", []))
        cols = ""
        if inc or deliv:
            cols = (f'<div class="cols"><div><div class="lbl">Bao gồm</div><ul class="tick">{inc}</ul></div>'
                    + (f'<div><div class="lbl">Bàn giao</div><div class="chips">{deliv}</div></div>' if deliv else "<div></div>") + "</div>")
        val = '<span class="chip">Chờ đủ giá</span>' if g["missing"] else f"<b>{money(g['sum'], cur)}</b>"
        price = f'<div class="price"><span>Chi phí hạng mục · {len(g["rows"])} dòng trong bảng giá</span>{val}</div>' if g["rows"] else ""
        blocks.append(f'<div class="svc">{ph}<div><h3>{esc(s["name"])}</h3><p class="sum">{esc(s.get("summary", ""))}</p>{cols}{price}</div></div>')

    return f'<section class="pb">{head("Dịch vụ đề xuất", d.get("services_title") or f"{len(svcs)} hạng mục dịch vụ", n)}{index}{"".join(blocks)}</section>'


def phases_html(d: dict, t: dict, n: int) -> str:
    phases = d["phases"]
    cur = d["quote"].get("currency", "đ")
    unit = d.get("phase_unit") or "Tuần"
    total = max(int(p.get("end", p.get("start", 1))) for p in phases)
    pays_of: dict = {}
    for i, p in enumerate(d.get("payments") or [], 1):
        if p.get("phase"):
            pays_of.setdefault(p["phase"], []).append((i, p))
    scale = "".join(f"<i>{k}</i>" for k in range(1, total + 1))
    grid = "<i></i>" * total
    rows = [f'<div class="grow gscale"><div class="nm muted">{esc(unit)}</div><div class="track" style="--units:{total}">{scale}</div></div>']
    cards = []
    for i, p in enumerate(phases, 1):
        a, b = int(p.get("start", 1)), int(p.get("end", p.get("start", 1)))
        left, width = (a - 1) / total * 100, (b - a + 1) / total * 100
        pays = pays_of.get(p.get("id") or p["name"], [])
        span = f"{unit} {a}" if a == b else f"{unit} {a}–{b}"
        label = span if b - a >= 1 else str(a)
        marks = ""
        if pays:
            txt = " · ".join(f"Đợt {k}" for k, _ in pays)
            # Mốc ở đầu giai đoạn (mặc định) nằm bên trái thanh, mốc cuối giai đoạn nằm bên phải; hết chỗ thì sang phía kia
            at_end = all((pp.get("when") or "start") == "end" for _, pp in pays)
            before = (not at_end and a > 1) or (at_end and b >= total)
            pos = f"right:calc({100 - left:.3f}% + .6mm)" if before else f"left:calc({left + width:.3f}% + .6mm)"
            marks = f'<span class="paymk" style="{pos}">◆ {txt}</span>'
        rows.append(f'<div class="grow"><div class="nm"><em>{i:02d}</em>{esc(p["name"])}</div><div class="track" style="--units:{total}">{grid}'
                    f'<div class="bar{" alt" if i % 2 == 0 else ""}" style="left:{left:.3f}%;width:calc({width:.3f}% - .8mm)">{esc(label)}</div>{marks}</div></div>')
        tasks = "".join(f"<li>{esc(x)}</li>" for x in p.get("tasks", []))
        out = f'<div class="out"><b>Kết quả:</b> {esc("; ".join(p.get("deliverables", [])))}</div>' if p.get("deliverables") else ""
        money_html = ""
        for k, pay in pays:
            amt = pay_amount(pay, t)
            pct = f' ({num(float(pay["percent"]))}%)' if pay.get("percent") is not None else ""
            money_html += f'<div class="money">Thanh toán đợt {k}{pct}{": " + money(amt, cur) if amt is not None else ""} · {esc(pay.get("label", ""))}</div>'
        cards.append(f'<div class="phase"><div class="tag"><em>Giai đoạn {i}</em><span>{esc(span)}</span></div><h3>{esc(p["name"])}</h3><ul class="tick">{tasks}</ul>{out}{money_html}</div>')
    note = f'<p class="note">{esc(d["phase_note"])}</p>' if d.get("phase_note") else ""

    return (f'<section class="pb">{head("Triển khai", d.get("phases_title") or f"Lộ trình {len(phases)} giai đoạn trong {total} {unit.lower()}", n)}'
            f'<div class="gantt">{"".join(rows)}</div><div class="phases">{"".join(cards)}</div>{note}</section>')


def pricing_html(d: dict, t: dict, n: int) -> str:
    cur = d["quote"].get("currency", "đ")
    grouped = bool(d.get("services"))
    body, idx = [], 0
    for gi, g in enumerate(t["groups"], 1):
        s = g["service"]
        if grouped:
            body.append(f'<tr class="grp"><td colspan="6"><em>{esc(s.get("code") or f"DV{gi}")}</em>{esc(s["name"])}</td></tr>')
        for r in g["rows"]:
            idx += 1
            desc = f'<span class="d">{esc(r["desc"])}</span>' if r.get("desc") else ""
            tag = ' <span class="opt">Tùy chọn, chưa cộng</span>' if r["optional"] else ""
            if r["gift"]:
                price = (f'<s>{money(r["list_price"], cur)}</s> ' if r.get("list_price") else "") + '<span class="gift">Tặng</span>'
                amount = '<span class="gift">0</span>'
            elif r.get("price") is None:
                price = amount = '<span class="chip">Chờ báo giá</span>'
            else:
                pct = r.get("discount_percent")
                price = money(r["price"], cur) + (f'<span class="d">giảm {num(float(pct))}%</span>' if pct else "")
                amount = money(r["amount"], cur)
            cls = ' class="optrow"' if r["optional"] else ""
            body.append(f'<tr{cls}><td class="c">{idx}</td><td><b>{esc(r["name"])}</b>{tag}{desc}</td><td class="c">{esc(r.get("unit", ""))}</td>'
                        f'<td class="c">{num(r["qty"])}</td><td class="r">{price}</td><td class="r">{amount}</td></tr>')
        if grouped:
            val = '<span class="chip">Chờ đủ giá</span>' if g["missing"] else money(g["sum"], cur)
            body.append(f'<tr class="sub"><td></td><td colspan="4">Cộng: {esc(s["name"])}</td><td class="r">{val}</td></tr>')

    pending = '<span class="chip">Chờ đủ giá</span>'
    tot = [f'<div><span>Tạm tính</span><b>{pending if t["missing"] else money(t["subtotal"], cur)}</b></div>']
    if t["discount"]:
        dv = pending if t["missing"] and t["discount_is_percent"] else "− " + money(t["discount"], cur)
        tot.append(f'<div><span>{esc(t["discount_label"])}</span><b>{dv}</b></div>')
    if t["vat_percent"]:
        tot.append(f'<div><span>VAT {num(float(t["vat_percent"]))}%</span><b>{pending if t["missing"] else money(t["vat"], cur)}</b></div>')
    elif d.get("vat_note"):
        tot.append(f'<div><span>{esc(d["vat_note"])}</span><b></b></div>')
    tot.append(f'<div class="grand"><span>{esc(d.get("total_label") or "Tổng thanh toán")}</span><span>{pending if t["missing"] else money(t["total"], cur)}</span></div>')
    words = "" if t["missing"] or cur not in ("đ", "VNĐ", "VND", "đồng") else f'<div class="words">Bằng chữ: {vn_words(t["total"])}.</div>'

    share = ""
    if grouped and not t["missing"] and t["subtotal"] > 0:
        share = '<div class="share"><h3>Cơ cấu chi phí</h3>' + "".join(
            f'<div class="it"><div class="row"><span>{esc(g["service"]["name"])}</span><b>{num(round(g["sum"] / t["subtotal"] * 100, 1))}%</b></div>'
            f'<div class="bg"><i style="width:{g["sum"] / t["subtotal"] * 100:.1f}%"></i></div></div>' for g in t["groups"]) + "</div>"
    note = f'<p class="note">{esc(d["price_note"])}</p>' if d.get("price_note") else ""

    pay_html = ""
    payments = d.get("payments") or []
    if payments:
        names = {p.get("id") or p["name"]: p["name"] for p in d.get("phases") or []}
        rows = []
        for i, p in enumerate(payments, 1):
            amt = pay_amount(p, t)
            val = money(amt, cur) if amt is not None else '<span class="chip">Theo tổng</span>'
            when = esc(p.get("label", "")) + (f'<span class="d">Giai đoạn: {esc(names.get(p["phase"], p["phase"]))}</span>' if p.get("phase") else "")
            pct = f'{num(float(p["percent"]))}%' if p.get("percent") is not None else ""
            rows.append(f'<tr><td class="c">{i}</td><td>{when}</td><td class="c">{pct}</td><td class="r">{val}</td></tr>')
        pay_html = (f'<div class="paytbl"><h3>Tiến độ thanh toán</h3><table><thead><tr><th class="c" style="width:10mm">Đợt</th><th>Thời điểm</th>'
                    f'<th class="c" style="width:18mm">Tỉ lệ</th><th class="r" style="width:34mm">Số tiền</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')

    return f"""<section class="pb">{head("Chi phí", d.get("pricing_title") or "Bảng giá chi tiết", n)}
<table><thead><tr><th class="c" style="width:8mm">#</th><th>Hạng mục</th><th class="c" style="width:13mm">ĐVT</th><th class="c" style="width:12mm">SL</th><th class="r" style="width:27mm">Đơn giá</th><th class="r" style="width:29mm">Thành tiền</th></tr></thead>
<tbody>{"".join(body)}</tbody></table>{note}
<div class="sumgrid">{share or "<div></div>"}<div><div class="totals">{"".join(tot)}</div>{words}</div></div>{pay_html}</section>"""


def closing_html(d: dict, img: Images, n: int) -> str:
    s, c = d["seller"], d["customer"]
    why = d.get("why_us") or []
    why_html = ""
    if why:
        why_html = f'<h3>Vì sao chọn {esc(s.get("brand") or s["name"])}</h3><div class="why" style="--cols:{min(len(why), 4)}">' + "".join(
            f'<div><em>{i}</em><b>{esc(w.get("title"))}</b><p>{esc(w.get("desc", ""))}</p></div>' for i, w in enumerate(why, 1)) + "</div>"
    terms = "".join(f"<li>{esc(x)}</li>" for x in d.get("terms") or [])
    terms_html = f"<h3>Điều khoản</h3><ol class='terms'>{terms}</ol>" if terms else ""
    bank = s.get("bank") or {}
    bank_html = ""
    if bank.get("account"):
        rows = [("Ngân hàng", bank.get("name")), ("Số tài khoản", bank.get("account")), ("Chủ tài khoản", bank.get("holder") or s["name"]), ("Nội dung", bank.get("memo"))]
        qr = img.uri(bank.get("qr"), 600)
        bank_html = ('<div class="bank"><div class="rows"><h3>Thông tin chuyển khoản</h3>' + "".join(f"<div><span>{k}</span><b>{esc(v)}</b></div>" for k, v in rows if v)
                     + "</div>" + (f'<img src="{qr}" alt="">' if qr else "") + "</div>")
    sig = img.uri(s.get("signature"), 600)

    return f"""<section class="pb">{head("Xác nhận", d.get("terms_title") or "Điều khoản và xác nhận", n)}{why_html}{terms_html}{bank_html}
<div class="sign">
  <div><b>Đại diện khách hàng</b><small>(Ký, ghi rõ họ tên)</small><div class="space"></div><div class="name">{esc(c.get("contact") or "")}</div></div>
  <div><b>Đại diện {esc(s.get("brand") or s["name"])}</b><small>{esc(s.get("representative_title") or "(Ký, ghi rõ họ tên)")}</small><div class="space">{f'<img src="{sig}" alt="">' if sig else ""}</div><div class="name">{esc(s.get("representative") or "")}</div></div>
</div></section>"""


def build_html(d: dict, base: Path) -> tuple[str, Images]:
    th = d.get("theme") or {}
    color = th.get("color") or "#1f4e5f"
    accent = th.get("accent") or color
    font = th.get("font") or "Be Vietnam Pro"
    img = Images(base)
    t = compute(d)
    k = iter(range(1, 20))
    parts = [cover(d, img), overview(d, img, next(k))]
    if d.get("services"):
        parts.append(services_html(d, t, img, next(k)))
    if d.get("phases"):
        parts.append(phases_html(d, t, next(k)))
    parts.append(pricing_html(d, t, next(k)))
    parts.append(closing_html(d, img, next(k)))
    foot = f'{d["seller"].get("brand") or d["seller"]["name"]} · Báo giá {d["quote"].get("no") or ""}'.strip(" ·")
    wm = f'<div class="wm">{esc(d["watermark"])}</div>' if d.get("watermark") else ""
    root = (f":root{{--c:{color};--acc:{accent};--acc2:{tint(accent, .3)};--t:{tint(color, .9)};--t2:{tint(color, .75)};"
            f"--font:'{font}';--foot:{json.dumps(foot, ensure_ascii=False)}}}")
    font_link = f'<link href="https://fonts.googleapis.com/css2?family={font.replace(" ", "+")}:wght@400;500;600;700;800&display=swap&subset=vietnamese" rel="stylesheet">'
    page = (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Báo giá {esc(d["quote"].get("no") or "")} - {esc(d["customer"]["name"])}</title>'
            f'{font_link}<style>{root}{CSS}</style></head><body>{wm}{"".join(parts)}</body></html>')

    return page, img


# ================================================================ kiểm tra dữ liệu

def validate(d: dict) -> None:
    errs = []
    if not (d.get("seller") or {}).get("name"):
        errs.append("thiếu seller.name (tên bên báo giá)")
    if not (d.get("customer") or {}).get("name"):
        errs.append("thiếu customer.name (tên khách hàng)")
    if not any(s.get("items") for s in services_of(d)):
        errs.append("chưa có hạng mục nào (services[].items hoặc items)")
    for s in services_of(d):
        if d.get("services") and not s.get("name"):
            errs.append("có dịch vụ thiếu name")
        for i, it in enumerate(s.get("items", []), 1):
            if not it.get("name"):
                errs.append(f"{s.get('name') or 'items'}[{i}] thiếu name")
    for p in d.get("phases") or []:
        if not p.get("name") or not p.get("start"):
            errs.append("có giai đoạn thiếu name hoặc start")
        elif int(p.get("end", p["start"])) < int(p["start"]):
            errs.append(f"giai đoạn '{p['name']}' có end nhỏ hơn start")
    pays = d.get("payments") or []
    pct = [float(p["percent"]) for p in pays if p.get("percent") is not None]
    if pct and not any("amount" in p for p in pays) and abs(sum(pct) - 100) > 0.01:
        errs.append(f"các đợt thanh toán cộng lại {num(sum(pct))}%, chưa bằng 100%")
    ids = {p.get("id") or p.get("name") for p in d.get("phases") or []}
    for p in pays:
        if p.get("phase") and p["phase"] not in ids:
            errs.append(f"đợt thanh toán '{p.get('label')}' gắn với giai đoạn '{p['phase']}' không có trong phases")
    if errs:
        raise SystemExit("Dữ liệu báo giá chưa hợp lệ:\n  - " + "\n  - ".join(errs))


def check_report(d: dict, base: Path) -> list[str]:
    """Những thông tin nên có cho một báo giá chuẩn; agent dùng danh sách này để hỏi tiếp người dùng."""
    s, c, q = d.get("seller") or {}, d.get("customer") or {}, d.get("quote") or {}
    miss = []
    paths = [s.get("logo"), s.get("signature"), (s.get("bank") or {}).get("qr"), q.get("cover_image"), (d.get("project") or {}).get("image")]
    paths += [sv.get("image") for sv in d.get("services") or []]
    for rel in filter(None, paths):
        if not (Path(rel) if Path(rel).is_absolute() else base / rel).exists():
            miss.append(f"file ảnh không tồn tại: {rel}")
    for key, label in [("tax_code", "mã số thuế bên bán"), ("address", "địa chỉ bên bán"), ("phone", "điện thoại bên bán"),
                       ("email", "email bên bán"), ("representative", "người ký bên bán"), ("logo", "logo (có sẵn hoặc tạo logo tạm)")]:
        if not s.get(key):
            miss.append(label)
    if not (s.get("bank") or {}).get("account"):
        miss.append("tài khoản ngân hàng nhận tiền")
    if not (c.get("contact") or c.get("phone") or c.get("email")):
        miss.append("người liên hệ / điện thoại / email của khách")
    for key, label in [("no", "số báo giá"), ("title", "tiêu đề trên bìa"), ("cover_image", "ảnh bìa")]:
        if not q.get(key):
            miss.append(label)
    if not d.get("intro"):
        miss.append("đoạn mở đầu nhắc lại nhu cầu khách")
    for i, sv in enumerate(d.get("services") or [], 1):
        if not sv.get("image"):
            miss.append(f"ảnh minh họa dịch vụ {i} ({sv.get('name')})")
        if not sv.get("includes"):
            miss.append(f"danh sách 'bao gồm' của dịch vụ {i} ({sv.get('name')})")
    for s2 in services_of(d):
        for it in s2.get("items", []):
            if it.get("price") is None and not it.get("gift"):
                miss.append(f"đơn giá: {it.get('name')}")
    if d.get("vat_percent") is None and not d.get("vat_note"):
        miss.append("VAT: cộng 8%/10%, giá đã gồm VAT hay không xuất hóa đơn")
    if not d.get("payments"):
        miss.append("các đợt thanh toán")
    if not d.get("phases"):
        miss.append("giai đoạn triển khai (nếu công việc có tiến độ)")
    if not d.get("terms"):
        miss.append("điều khoản (hiệu lực, bảo hành, phát sinh)")

    return miss


# ================================================================ PDF

def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and Path(c).exists():
            return c

    raise SystemExit("Không tìm thấy Chrome/Edge. Cài Chrome hoặc đặt biến môi trường CHROME_PATH tới file chạy của trình duyệt.")


def flatten_pdf(src: Path, dst: Path, dpi: int = 190, quality: int = 86) -> dict:
    import fitz  # PyMuPDF
    from PIL import Image

    source, target = fitz.open(src), fitz.open()
    font_file = next((f for f in FONT_CANDIDATES if Path(f).exists()), None)
    for page in source:
        pix = page.get_pixmap(dpi=dpi, alpha=False)
        buf = io.BytesIO()
        Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(buf, "JPEG", quality=quality, subsampling=0, optimize=True)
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


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--example" in sys.argv:
        src = EXAMPLE
        out_dir = Path(args[0]) if args else Path.cwd()
    else:
        if not args:
            raise SystemExit(__doc__)
        src = Path(args[0])
        out_dir = Path(args[1]) if len(args) > 1 else src.parent / "out"
    d = json.loads(src.read_text(encoding="utf-8"))
    d.setdefault("quote", {})
    validate(d)

    if "--check" in sys.argv:
        miss = check_report(d, src.parent.resolve())
        print("Đủ thông tin cho một báo giá chuẩn." if not miss else "Còn thiếu / nên bổ sung:\n  - " + "\n  - ".join(miss))
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    name = f"bao-gia-{slug(d['quote'].get('no') or 'moi')}-{slug(d['customer']['name'])}"
    html_path, pdf_path = (out_dir / f"{name}.html").resolve(), (out_dir / f"{name}.pdf").resolve()
    page, img = build_html(d, src.parent.resolve())
    html_path.write_text(page, encoding="utf-8")
    for m in img.missing:
        print(f"Cảnh báo: không thấy ảnh {m}, đã bỏ qua.")
    subprocess.run([find_chrome(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=25000",
                    f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=240)
    t = compute(d)
    cur = d["quote"].get("currency", "đ")
    for g in t["groups"]:
        if g["service"].get("name"):
            print(f"  {g['service']['name']}: {'chờ đủ giá' if g['missing'] else money(g['sum'], cur)}")
    print(f"Tạm tính: {'chờ đủ giá' if t['missing'] else money(t['subtotal'], cur)} | Giảm: {money(t['discount'], cur)} | VAT: {money(t['vat'], cur)}")
    print(f"Tổng thanh toán: {'chưa đủ giá' if t['total'] is None else money(t['total'], cur)}")
    print(f"HTML: {html_path}")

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
