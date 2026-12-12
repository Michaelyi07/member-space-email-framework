# -*- coding: utf-8 -*-
"""content.py — 邮件框架单一内容正源：色板、文案（虚构）、变量、规格。

订单原词逐字保留（E233）：会员空间平台 / 您收到此邮件是因为您是会员空间平台的会员 /
{{member_name}} / {{event_title}}。
全部文案虚构；无真实个人/企业信息；无客户名。
"""
from __future__ import annotations

LABEL = "会员空间平台"                       # 占位文字标「会员空间平台」（订单原文）
SEND_REASON = "您收到此邮件是因为您是会员空间平台的会员"   # 发送原因说明（订单原文逐字）

# ---------------------------------------------------------------- 规格（订单原文）
WIDTH_DESKTOP = 600                          # 单栏 600 px
WIDTH_MOBILE = 320                           # 手机屏堆叠断点验证宽
STACK_BREAKPOINT = 620                       # @media (max-width:620px) 全宽堆叠
CTA_MIN_HEIGHT = 44                          # 主按钮高度 ≥ 44 px（可点击区域）
MAX_BYTES = 102400                           # 单封 < 100 KB

PALETTE = {                                  # 颜色沿用上线物料基础规范（订单原色值）
    "navy":        "#1F2A44",   # 主色
    "accent":      "#E4572E",   # 强调色
    "cream":       "#E8DCC8",
    "cream_dark":  "#8A7B5C",
    "ink":         "#2B2B2B",
    "paper":       "#FFFFFF",
    "bg":          "#F5F2EA",
    "line":        "#D8D2C4",
}
DARK_PALETTE = {                             # 深色模式：全部颜色保持可读
    "bg":        "#141C30",
    "card":      "#1F2A44",
    "ink":       "#E8DCC8",
    "muted":     "#AAB2C5",
    "accent":    "#E4572E",   # 深底上仍 ≥4.5:1（相对 #141C30）
    "line":      "#3E4C6E",
    "navy":      "#141C30",
}

FONT_STACK = "'Helvetica Neue',Helvetica,Arial,'PingFang SC','Microsoft YaHei',sans-serif"

# ---------------------------------------------------------------- 变量（{{...}} 占位语法）
# 变量清单 variables.md 由此生成；断言 = 清单集合 == 模板占位集合（不多不少）
VARIABLES = {
    "member_name":         "会员称呼（如：张三），邮件正文与纯文本均 HTML 转义后插入",
    "event_title":         "活动标题，主标题与纯文本首行",
    "event_time":          "活动时间占位（虚构示例：12 月 25 日 14:00）",
    "event_location":      "活动地点占位（虚构示例：三层路演厅）",
    "summary":             "正文段落（运营侧提供的 1–2 句摘要）",
    "image_alt":           "图片位 alt 文本（图片必须带 alt，订单原文）",
    "image_prefix":        "客户自有对象存储前缀（可配置，如 https://mail.example-cn.cn/assets）；末尾不带 /",
    "cta_url":             "主按钮跳转地址（https）",
    "secondary_url":       "次按钮跳转地址（https）",
    "unsubscribe_url":     "退订链接（https）",
    "privacy_policy_url":  "隐私政策链接（https）",
}
# 示例渲染用虚构值（sample.html / sample.txt 以此填充占位？不——示例保留 {{...}} 原文，
# 见 build.py 说明：交付的示例为「填好框架结构、保留变量原文」的可复用模板。）

SAMPLE_VARS = {                              # 截图矩阵渲染用虚构值（全部虚构，无真实信息）
    "member_name": "张三（虚构）",
    "event_title": "十二月产业闭门会报名开启",
    "event_time": "12 月 25 日 14:00–16:30",
    "event_location": "三层路演厅（虚构地址）",
    "summary": "本期闭门会将围绕产业资源连接展开，名额有限，欢迎报名。",
    "image_alt": "活动会场示意占位图",
    "cta_url": "https://mail.example-cn.cn/event/rsvp",
    "secondary_url": "https://mail.example-cn.cn/event/detail",
    "unsubscribe_url": "https://mail.example-cn.cn/unsubscribe?token=DEMO",
    "privacy_policy_url": "https://mail.example-cn.cn/privacy",
    "image_prefix": "https://mail.example-cn.cn/assets",
}

# 示例渲染时占位是否填充：交付的 sample.html 保留 {{...}} 原文（与变量清单互证），
# 截图矩阵用 RENDER 标志渲染填充版（渲染临时件不入库）。
