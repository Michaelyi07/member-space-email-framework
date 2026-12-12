# -*- coding: utf-8 -*-
"""make_render_eml.py — 生成填充虚构值的渲染用 .eml（真实客户端截图管线输入）。

- HTML 用 SAMPLE_VARS 填充（未定义变量 fail closed）；
- 图片 src 换成本地 PIL 生成的 data URI（外链占位域不解析，客户端里可见真实图）；
- multipart/alternative：text/plain 在前（RFC 2046），与交付物 sample.eml 同构。
产出：evidence/render_copy/render.eml
"""
from __future__ import annotations

import base64
import io
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from framework import build as fb  # noqa: E402
from framework.content import LABEL, SAMPLE_VARS  # noqa: E402

OUT = ROOT / "evidence" / "render_copy"


def logo_png(color_bg: tuple, color_text: tuple) -> str:
    from PIL import Image, ImageDraw
    w, h = 360, 60
    img = Image.new("RGB", (w, h), color_bg)
    d = ImageDraw.Draw(img)
    d.rectangle([2, 2, w - 2, h - 2], outline=color_text, width=2)
    d.rectangle([14, 14, 46, 46], fill=color_text)
    d.text((60, 22), "MEMBER SPACE / 会员空间平台", fill=color_text)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def hero_png() -> str:
    from PIL import Image, ImageDraw
    w, h = 1040, 416
    img = Image.new("RGB", (w, h), (239, 234, 224))
    d = ImageDraw.Draw(img)
    for i in range(-h, w + h, 48):
        d.line([(i, 0), (i + h, h)], fill=(216, 210, 196), width=1)
    d.text((w // 2 - 60, h // 2 - 8), "活动会场示意占位图", fill=(138, 123, 92))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def main() -> None:
    html = fb.fill(fb.assemble(), SAMPLE_VARS)
    html = html.replace("https://mail.example-cn.cn/assets/header-logo.png", logo_png((31, 42, 68), (232, 220, 200)))
    html = html.replace("https://mail.example-cn.cn/assets/header-logo-dark.png", logo_png((20, 28, 48), (232, 220, 200)))
    html = html.replace("https://mail.example-cn.cn/assets/event-hero.png", hero_png())
    txt = fb.fill(fb.plain_text(), SAMPLE_VARS)

    root = MIMEMultipart("alternative")
    root["Subject"] = f"{LABEL} · 邮件通知（客户端实测样本，内容全部虚构）"
    root["From"] = f"{LABEL} <noreply@mail.example-cn.cn>"
    root["To"] = "张三（虚构） <member@mail.example-cn.cn>"
    root.attach(MIMEText(txt, "plain", "utf-8"))
    root.attach(MIMEText(html, "html", "utf-8"))

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / "render.eml"
    out.write_bytes(root.as_bytes())
    print(f"render.eml -> {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
