# -*- coding: utf-8 -*-
"""build.py — 构建脚本：组件组装 → 内联单文件 HTML（<100KB）+ 纯文本孪生 + 变量清单。

用法：
  python framework/build.py                    # 产出 samples/sample.html / sample.txt / variables.md
  python framework/build.py --filled <path>    # 额外产出填充虚构值的渲染副本（截图矩阵用，临时件）

交付的 sample.html / sample.txt 保留 {{...}} 原文（与 variables.md 集合互证）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from .components import (
    DARK_LOGO_SWAP, divider, footer, header_text, image_slot, info_card,
    paragraph, primary_button, secondary_button, style_block, title,
)
from .content import (
    CTA_MIN_HEIGHT, LABEL, MAX_BYTES, SAMPLE_VARS, SEND_REASON,
    STACK_BREAKPOINT, VARIABLES, WIDTH_DESKTOP,
)

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"


def document(body_rows: str) -> str:
    """组装整封邮件：<meta> 视口/编码/color-scheme + <style> + 表格布局。"""
    return f"""<!DOCTYPE html>
<html lang="zh-CN" xmlns="http://www.w3.org/1999/xhtml" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<meta http-equiv="X-UA-Compatible" content="IE=edge"/>
<meta name="color-scheme" content="light dark"/>
<meta name="supported-color-schemes" content="light dark"/>
<title>{LABEL}</title>
<!--[if mso]>
<xml><o:OfficeDocumentSettings><o:PixelsPerInch>96</o:PixelsPerInch></o:OfficeDocumentSettings></xml>
<![endif]-->
{style_block()}
</head>
<body style="margin:0;padding:0;background:#F5F2EA;">
<div style="display:none;font-size:1px;color:#F5F2EA;max-height:0;overflow:hidden;">{LABEL} · 邮件通知（预览文字）</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#F5F2EA;" class="bg">
<tr><td align="center" style="padding:0;">
<table role="presentation" class="container card" width="600" cellpadding="0" cellspacing="0" border="0"
       style="width:600px;max-width:600px;background:#FFFFFF;">
{body_rows}
</table>
</td></tr>
</table>
</body>
</html>
"""


def assemble() -> str:
    """组件按订单清单全量组装（9 类组件全部在场）。"""
    rows = (
        DARK_LOGO_SWAP                                        # 页眉（图片版 + 深色背景版双图切换）
        + header_text()                                       # 页眉纯文字回退版（独立组件在场）
        + title("event_title")                                # 主标题
        + paragraph("summary")                                # 正文段落
        + info_card([("活动时间", "event_time"), ("活动地点", "event_location")])   # 信息卡片
        + primary_button("立即报名", "cta_url")               # 主按钮（≥44px 表格按钮）
        + secondary_button("查看详情", "secondary_url")       # 次按钮
        + image_slot()                                        # 图片位（alt 必填）
        + divider()                                           # 分隔线
        + footer()                                            # 页脚（退订/隐私政策/发送原因）
    )
    return document(rows)


def plain_text() -> str:
    """纯文本孪生：与 HTML 语义等价（同一内容正源生成）。"""
    return f"""{LABEL}

{{{{event_title}}}}

{{{{member_name}}}}，您好：

{{{{summary}}}}

活动时间：{{{{event_time}}}}
活动地点：{{{{event_location}}}}

[立即报名] {{{{cta_url}}}}
[查看详情] {{{{secondary_url}}}}

图片说明：{{{{image_alt}}}}（ {{{{image_prefix}}}}/event-hero.png ）

———————————————————————
{SEND_REASON}
退订：{{{{unsubscribe_url}}}}
隐私政策：{{{{privacy_policy_url}}}}
"""


def variables_md() -> str:
    lines = ["# 变量清单（placeholder manifest）", "",
             "模板占位语法统一为双花括号包裹的变量名（如 member_name）；下表枚举全部占位变量（不多不少，"
             "与 sample.html / sample.txt 中实际出现的占位集合一致）。", "",
             "| 变量 | 说明 |", "|---|---|"]
    lines += [f"| {{{{{k}}}}} | {v} |" for k, v in VARIABLES.items()]
    lines += ["", "填充规则：值一律 HTML 转义后插入；未填充即发送属于构建失败（fail closed）。", ""]
    return "\n".join(lines)


PLACEHOLDER_RE = re.compile(r"\{\{([a-z_][a-z0-9_]*)\}\}")


def placeholders(text: str) -> set[str]:
    return set(PLACEHOLDER_RE.findall(text))


def validate(html: str, txt: str) -> dict:
    """构建期机械校验（fail closed）：alt/按钮高度/页脚三件套/尺寸/变量集合。"""
    errors = []
    if 'alt=""' in html or 'alt=" "' in html:
        errors.append("empty alt attribute")
    imgs = re.findall(r"<img\b[^>]*>", html)
    for img in imgs:
        if not re.search(r'alt="[^"]+"', img):
            errors.append(f"img without alt: {img[:60]}")
    # 主按钮高度 = 垂直 padding + line-height
    m = re.search(r'display:inline-block;padding:(\d+)px \d+px;.*?line-height:(\d+)px', html)
    if not m:
        errors.append("primary button inline style not found")
    else:
        h = int(m.group(1)) * 2 + int(m.group(2))
        if h < CTA_MIN_HEIGHT:
            errors.append(f"primary button height {h} < {CTA_MIN_HEIGHT}")
    # 页脚三件套
    for token in (SEND_REASON, "{{unsubscribe_url}}", "{{privacy_policy_url}}"):
        if token not in html:
            errors.append(f"footer missing {token[:30]}")
    if re.search(r'href="tel:', html) or re.search(r'href="mailto:', html):
        errors.append("footer must not contain phone/email links")
    # 变量集合相等
    pv, pt = placeholders(html), placeholders(txt)
    if pv != pt or pv != set(VARIABLES):
        errors.append(f"placeholder set mismatch: html={sorted(pv)} txt={sorted(pt)} manifest={sorted(VARIABLES)}")
    size = len(html.encode("utf-8"))
    if size >= MAX_BYTES:
        errors.append(f"html too large: {size} >= {MAX_BYTES}")
    return {"errors": errors, "size_bytes": size, "placeholders": sorted(pv),
            "button_height_px": (int(m.group(1)) * 2 + int(m.group(2))) if m else None}


def fill(text: str, vars_map: dict[str, str]) -> str:
    """渲染副本填充（截图矩阵用）：未定义变量 fail closed。"""
    def _sub(m):
        k = m.group(1)
        if k not in vars_map:
            raise SystemExit(f"ABORT: unset variable {{{{{k}}}}} (fail closed)")
        return vars_map[k]
    return PLACEHOLDER_RE.sub(_sub, text)


def make_eml(html: str, txt: str) -> str:
    """multipart/alternative 实物（text/plain 在前，RFC 2046）；标准库 email 包生成。"""
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    root = MIMEMultipart("alternative")
    root["Subject"] = LABEL + " · 邮件通知"
    root["From"] = LABEL + " <noreply@mail.example-cn.cn>"
    root["To"] = "{{member_name}} <member@mail.example-cn.cn>"
    root["X-Unsubscribe-Link"] = "{{unsubscribe_url}}"
    # RFC 2046：alternative 各部分按呈现能力递增排列——text/plain 必须在前
    root.attach(MIMEText(txt, "plain", "utf-8"))
    root.attach(MIMEText(html, "html", "utf-8"))
    return root.as_string()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--filled", default=None, help="额外写出填充虚构值的渲染副本到指定目录")
    a = ap.parse_args()

    html, txt, md = assemble(), plain_text(), variables_md()
    report = validate(html, txt)
    if report["errors"]:
        for e in report["errors"]:
            print("BUILD-FAIL:", e)
        sys.exit(1)

    SAMPLES.mkdir(exist_ok=True)
    (SAMPLES / "sample.html").write_text(html, encoding="utf-8")
    (SAMPLES / "sample.txt").write_text(txt, encoding="utf-8")
    (SAMPLES / "variables.md").write_text(md, encoding="utf-8")
    (SAMPLES / "sample.eml").write_text(make_eml(html, txt), encoding="utf-8")
    footer_hash = hashlib.sha256(footer().encode("utf-8")).hexdigest()
    manifest = {
        "deliverable": "HTML email base framework (responsive components, dark mode, plain-text twin)",
        "brand_placeholder": LABEL,
        "all_copy_fictional": True,
        "palette": {"primary": "#1F2A44", "accent": "#E4572E", "cream": "#E8DCC8"},
        "width_desktop_px": WIDTH_DESKTOP, "stack_breakpoint_px": STACK_BREAKPOINT,
        "cta_min_height_px": CTA_MIN_HEIGHT, "max_bytes": MAX_BYTES,
        "files": {"sample_html": "samples/sample.html", "sample_txt": "samples/sample.txt",
                  "sample_eml": "samples/sample.eml",
                  "variables": "samples/variables.md", "components": "framework/components.py",
                  "build": "framework/build.py", "check_resources": "tools/check_resources.py",
                  "render_matrix": "tools/render_matrix.py"},
        "components": ["header_image(logo swap dark)", "header_text(fallback)", "title",
                       "paragraph", "info_card", "primary_button(vml fallback)",
                       "secondary_button", "image_slot(alt required)", "divider", "footer"],
        "footer_sha256": footer_hash,
        "size_bytes": report["size_bytes"],
        "variables": sorted(VARIABLES),
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"build OK: sample.html {report['size_bytes']} bytes, placeholders={report['placeholders']}, "
          f"button_height={report['button_height_px']}px, footer_sha256={footer_hash[:12]}")

    if a.filled:
        out = Path(a.filled)
        out.mkdir(parents=True, exist_ok=True)
        (out / "render.html").write_text(fill(html, SAMPLE_VARS), encoding="utf-8")
        print(f"filled render copy -> {out/'render.html'}")


if __name__ == "__main__":
    main()
