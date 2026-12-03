"""Tạo một ảnh (logo tạm, ảnh bìa, ảnh minh họa dịch vụ) bằng Codex CLI, dùng khi agent không có công cụ tạo ảnh riêng.

Dùng:
    python scripts/gen_image.py <anh-ra.png> <prompt.txt>
    python scripts/gen_image.py <anh-ra.png> --prompt "mô tả ảnh"

- Cần Codex CLI đã cài và đăng nhập (`codex` trong PATH, hoặc bản desktop trên Windows). Kiểm tra: `codex --version`.
- Chỉ dùng thư viện chuẩn Python. Chạy TUẦN TỰ từng ảnh, không chạy song song.
- Đặt CODEX_IMAGE_MODEL nếu muốn ép model (mặc định dùng model trong cấu hình Codex của bạn).
- In "OK: <đường dẫn>" khi thành công, "ERR: ..." và mã thoát khác 0 khi lỗi.

Agent có sẵn công cụ tạo ảnh (ví dụ tool tạo ảnh của chính agent) thì dùng công cụ đó, không cần script này.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TIMEOUT_SECONDS = 900
WRAP = (
    "Use your image generation tool to create exactly ONE image from the description below. "
    "Do not write code, do not edit files. When done, print one line: ANH_DA_TAO: <absolute path of the image>.\n\n"
)


def find_codex() -> str | None:
    found = shutil.which("codex")
    if found:
        return found
    local = os.environ.get("LOCALAPPDATA")
    if local:
        cand = Path(local) / "Programs" / "OpenAI" / "Codex" / "bin" / "codex.exe"
        if cand.is_file():
            return str(cand)

    return None


def image_in_text(text: str) -> Path | None:
    for line in text.splitlines():
        m = re.match(r"^\s*ANH_DA_TAO:\s*(.+?)\s*$", line, re.IGNORECASE)
        if m:
            p = Path(m.group(1).strip().strip('"'))
            if p.is_file() and p.stat().st_size:
                return p
    for m in re.finditer(r"(?:[A-Za-z]:[\\/]|/)[^\s\"'`|<>]+\.(?:png|jpe?g|webp)", text):
        p = Path(m.group(0))
        if p.is_file() and p.stat().st_size:
            return p

    return None


def newest_generated(since: float) -> Path | None:
    root = Path.home() / ".codex" / "generated_images"
    best, best_t = None, since
    if root.is_dir():
        for p in root.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                t = p.stat().st_mtime
                if t >= best_t and p.stat().st_size:
                    best, best_t = p, t

    return best


def main() -> None:
    args = sys.argv[1:]
    if len(args) < 2:
        raise SystemExit(__doc__)
    out = Path(args[0])
    prompt = args[2] if args[1] == "--prompt" and len(args) > 2 else Path(args[1]).read_text(encoding="utf-8")
    codex = find_codex()
    if not codex:
        raise SystemExit("ERR: không thấy Codex CLI. Cài Codex, hoặc dùng công cụ tạo ảnh của agent, hoặc dùng ảnh có sẵn.")
    cmd = [codex, "exec", "-s", "read-only", "--skip-git-repo-check", "--ephemeral", "-C", tempfile.gettempdir()]
    if os.environ.get("CODEX_IMAGE_MODEL"):
        cmd += ["-m", os.environ["CODEX_IMAGE_MODEL"]]
    started = time.time()
    res = subprocess.run(cmd + [WRAP + prompt], capture_output=True, stdin=subprocess.DEVNULL, text=True,
                         encoding="utf-8", errors="replace", timeout=TIMEOUT_SECONDS)
    if res.returncode != 0:
        text = (res.stderr or "") + (res.stdout or "")
        errors = [ln for ln in text.splitlines() if ln.startswith("ERROR:")] or text.strip().splitlines()[-3:]
        hint = ""
        if "model" in text and ("not supported" in text or "model_not_found" in text):
            hint = "\nGợi ý: cấu hình Codex đang chọn model không tạo ảnh được với tài khoản này. Đặt biến CODEX_IMAGE_MODEL tới model tài khoản bạn dùng được rồi chạy lại."
        raise SystemExit(f"ERR: codex thoát mã {res.returncode}: {' | '.join(errors)[:500]}{hint}")
    img = image_in_text(res.stdout) or newest_generated(started)
    if not img:
        raise SystemExit(f"ERR: codex chạy xong nhưng không thấy ảnh. Phản hồi: {res.stdout.strip()[:400]}")
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(img, out)
    print(f"OK: {out}")


if __name__ == "__main__":
    main()
