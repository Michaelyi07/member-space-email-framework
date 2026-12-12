# -*- coding: utf-8 -*-
"""components.py — 邮件组件库（表格布局 + 内联样式 + 深色模式 + Outlook 兼容）。

组件清单（订单原文）：页眉（图片版 + 纯文字回退版）/ 主标题 / 正文段落 /
主按钮（≥44px，表格按钮写法）/ 次按钮 / 信息卡片（键值对）/ 分隔线 /
图片位（必须带 alt）/ 页脚（退订 + 隐私政策 + 发送原因，无电话邮箱）。

写法规矩：
  - 全部表格布局，table role="presentation"；样式内联（media query 留在 <style>）；
  - 深色模式 = <style> 里 prefers-color-scheme 块 + <meta name="color-scheme">；
  - 主按钮 Word 引擎走 [if mso] VML roundrect，文字在无图/CSS 关闭时仍可读。
"""
from __future__ import annotations

from .content import (
    CTA_MIN_HEIGHT, DARK_PALETTE, FONT_STACK, LABEL, PALETTE, SEND_REASON,
    STACK_BREAKPOINT,
)

P = PALETTE
D = DARK_PALETTE


def header_image(image_prefix_var: str, alt_var: str = "image_alt") -> str:
    """页眉·图片版：alt 即纯文字回退（图片被拦截时显示占位文字标）。"""
    return (
        f'<tr><td align="left" style="padding:0 40px;background:{P["navy"]};">'
        f'<img src="{{{{{image_prefix_var}}}}}/header-logo.png" alt="{LABEL}" width="180" '
        f'style="display:block;width:180px;height:auto;padding:24px 0 20px;border:0;outline:none;"/></td></tr>'
        f'<tr><td style="background:{P["navy"]};padding:0 40px 4px;" class="header-fallback">'
        f'<span style="display:none;mso-hide:all;font-family:{FONT_STACK};font-size:18px;'
        f'font-weight:700;color:{P["cream"]};">{LABEL}</span></td></tr>'
    )


def header_text() -> str:
    """页眉·纯文字回退版（独立组件，供不支持图片的模板直接使用）。"""
    return (
        f'<tr><td align="left" style="padding:26px 40px 22px;background:{P["navy"]};">'
        f'<span style="font-family:{FONT_STACK};font-size:18px;font-weight:700;color:{P["cream"]};'
        f'letter-spacing:2px;">{LABEL}</span></td></tr>'
    )


def title(text_var: str = "event_title") -> str:
    return (
        f'<tr><td class="card" style="padding:34px 40px 6px;background:{P["paper"]};">'
        f'<h1 style="margin:0;font-family:{FONT_STACK};font-size:24px;line-height:34px;'
        f'font-weight:700;color:{P["navy"]};">{{{{{text_var}}}}}</h1>'
        f'<p style="margin:8px 0 0;font-family:{FONT_STACK};font-size:14px;color:{P["cream_dark"]};">'
        f'{{{{member_name}}}}，您好：</p></td></tr>'
    )


def paragraph(text_var: str = "summary") -> str:
    return (
        f'<tr><td class="card" style="padding:10px 40px 18px;background:{P["paper"]};">'
        f'<p class="ink" style="margin:0;font-family:{FONT_STACK};font-size:15px;line-height:26px;'
        f'color:{P["ink"]};">{{{{{text_var}}}}}</p></td></tr>'
    )


def primary_button(label: str, url_var: str = "cta_url") -> str:
    """主按钮：表格按钮写法（padding 驱动），可点击区高 ≥44px；Word 引擎走 VML。"""
    pad_v, pad_h, font_px, line_px = 14, 34, 16, 16   # 14+16+14 = 44px
    inline = (
        f'background:{P["accent"]};border-radius:6px;mso-padding-alt:{pad_v}px {pad_h}px;'
    )
    link = (
        f'display:inline-block;padding:{pad_v}px {pad_h}px;font-family:{FONT_STACK};'
        f'font-size:{font_px}px;line-height:{line_px}px;font-weight:700;color:#FFFFFF;'
        f'text-decoration:none;border-radius:6px;'
    )
    return (
        f'<tr><td class="card" align="center" style="padding:14px 40px 8px;background:{P["paper"]};">'
        '<!--[if mso]>'
        f'<v:roundrect xmlns:v="urn:schemas-microsoft-com:vml" '
        f'xmlns:w="urn:schemas-microsoft-com:office:word" href="{{{{{url_var}}}}}" '
        f'style="height:{CTA_MIN_HEIGHT}px;v-text-anchor:middle;" arcsize="13%" '
        f'stroke="f" fillcolor="{P["accent"]}">'
        f'<w:anchorlock/><center style="color:#FFFFFF;font-family:{FONT_STACK};'
        f'font-size:{font_px}px;font-weight:700;">{label}</center></v:roundrect>'
        '<![endif]-->'
        f'<!--[if !mso]><!--><table role="presentation" cellpadding="0" cellspacing="0" '
        f'border="0" style="{inline}"><tr><td class="primary-btn" style="{inline}">'
        f'<a href="{{{{{url_var}}}}}" style="{link}">{label}</a>'
        '</td></tr></table><!--<![endif]-->'
        '</td></tr>'
    )


def secondary_button(label: str, url_var: str = "secondary_url") -> str:
    return (
        f'<tr><td class="card" align="center" style="padding:6px 40px 16px;background:{P["paper"]};">'
        f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
        f'<td class="secondary-btn" style="border:1px solid {P["navy"]};border-radius:6px;background:{P["paper"]};'
        f'mso-padding-alt:11px 26px;">'
        f'<a href="{{{{{url_var}}}}}" style="display:inline-block;padding:11px 26px;'
        f'font-family:{FONT_STACK};font-size:14px;line-height:20px;font-weight:500;'
        f'color:{P["navy"]};text-decoration:none;border-radius:6px;">{label}</a>'
        '</td></tr></table></td></tr>'
    )


def info_card(rows: list[tuple[str, str]]) -> str:
    """信息卡片：键值对（键为固定标签，值为 {{...}} 占位）。"""
    trs = "".join(
        f'<tr>'
        f'<td class="muted" style="padding:12px 18px;font-family:{FONT_STACK};font-size:14px;color:{P["cream_dark"]};'
        f'width:88px;border-bottom:1px solid {P["line"]};">{k}</td>'
        f'<td class="ink" style="padding:12px 18px;font-family:{FONT_STACK};font-size:14px;color:{P["ink"]};'
        f'border-bottom:1px solid {P["line"]};">{{{{{v}}}}}</td></tr>'
        for k, v in rows
    )
    return (
        f'<tr><td class="card" style="padding:6px 40px;background:{P["paper"]};">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'class="info-card" style="background:{P["bg"]};border-radius:8px;border-collapse:separate;">{trs}</table>'
        '</td></tr>'
    )


def divider() -> str:
    return (
        f'<tr><td class="card" style="padding:20px 40px;background:{P["paper"]};">'
        f'<hr class="line" style="border:0;border-top:1px solid {P["line"]};margin:0;"/></td></tr>'
    )


def image_slot() -> str:
    """图片位：必须带 alt（构建时强制校验，缺失即失败）。"""
    return (
        f'<tr><td class="card" style="padding:4px 40px 12px;background:{P["paper"]};">'
        f'<img src="{{{{image_prefix}}}}/event-hero.png" alt="{{{{image_alt}}}}" width="520" '
        f'style="display:block;width:100%;max-width:520px;height:auto;border-radius:8px;'
        f'border:0;outline:none;"/></td></tr>'
    )


def footer() -> str:
    """页脚三件套：退订链接、隐私政策链接、发送原因说明（订单原文逐字）；无电话与邮箱。"""
    return (
        f'<tr><td class="footer bg-light" style="padding:26px 40px 30px;background:{P["bg"]};">'
        f'<p style="margin:0 0 8px;font-family:{FONT_STACK};font-size:12px;line-height:20px;'
        f'color:{P["cream_dark"]};">{SEND_REASON}</p>'
        f'<p style="margin:0;font-family:{FONT_STACK};font-size:12px;line-height:20px;">'
        f'<a href="{{{{unsubscribe_url}}}}" style="color:{P["accent"]};text-decoration:underline;">退订</a>'
        f'<span style="color:{P["cream_dark"]};"> · </span>'
        f'<a href="{{{{privacy_policy_url}}}}" style="color:{P["accent"]};text-decoration:underline;">隐私政策</a>'
        '</p></td></tr>'
    )


def style_block() -> str:
    """媒体查询与深色模式块（内联无法承载，置于 <style>；客户端按能力渐进增强）。"""
    return f"""
    <style type="text/css">
      :root {{ color-scheme: light dark; }}
      body {{ margin:0; padding:0; background:{P["bg"]}; }}
      .container {{ width:100%; max-width:600px; margin:0 auto; }}
      table {{ border-collapse:collapse; }}
      img {{ border:0; }}
      a {{ text-decoration:none; }}
      @media only screen and (max-width:{STACK_BREAKPOINT}px) {{
        .container {{ width:100% !important; max-width:100% !important; }}
        .stack {{ display:block !important; width:100% !important; padding-left:20px !important; padding-right:20px !important; }}
        .stack-inner {{ padding-left:0 !important; padding-right:0 !important; }}
        h1 {{ font-size:21px !important; line-height:30px !important; }}
      }}
      @media (prefers-color-scheme: dark) {{
        body, .bg {{ background:{D["bg"]} !important; }}
        .card, .card td {{ background:{D["card"]} !important; }}
        td.primary-btn {{ background:{D["accent"]} !important; }}
        td.navy {{ background:{D["navy"]} !important; }}
        .bg-light {{ background:{D["bg"]} !important; }}
        h1, .ink {{ color:{D["ink"]} !important; }}
        .muted {{ color:{D["muted"]} !important; }}
        .accent-text {{ color:{D["accent"]} !important; }}
        .line {{ border-color:{D["line"]} !important; border-top-color:{D["line"]} !important; }}
        .info-card {{ background:{D["card"]} !important; }}
        .info-card td {{ background:{D["card"]} !important; border-bottom-color:{D["line"]} !important; }}
        .secondary-btn {{ border-color:{D["ink"]} !important; background:transparent !important; }}
        .secondary-btn a {{ color:{D["ink"]} !important; }}
        /* 深色背景标识：深色模式下切换深底 logo（双图切换，另一图 display:none） */
        .logo-light {{ display:none !important; }}
        .logo-dark {{ display:block !important; }}
      }}
      @media (forced-colors: active) {{
        .secondary-btn, .secondary-btn a {{ border:1px solid CanvasText; }}
      }}
    </style>"""


DARK_LOGO_SWAP = (
    # 页眉双图：浅色用 logo-light，深色模式切换为深色背景版 logo（默认 .logo-dark 隐藏）
    f'<tr><td align="left" style="padding:24px 40px 20px;background:{P["navy"]};" class="navy">'
    f'<img src="{{{{image_prefix}}}}/header-logo.png" alt="{LABEL}" width="180" '
    f'style="display:block;width:180px;height:auto;border:0;outline:none;" class="logo-light"/>'
    f'<img src="{{{{image_prefix}}}}/header-logo-dark.png" alt="{LABEL}" width="180" '
    f'style="display:none;width:180px;height:auto;border:0;outline:none;" class="logo-dark"/>'
    '</td></tr>'
)
