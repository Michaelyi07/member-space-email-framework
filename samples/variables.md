# 变量清单（placeholder manifest）

模板占位语法统一为双花括号包裹的变量名（如 member_name）；下表枚举全部占位变量（不多不少，与 sample.html / sample.txt 中实际出现的占位集合一致）。

| 变量 | 说明 |
|---|---|
| {{member_name}} | 会员称呼（如：张三），邮件正文与纯文本均 HTML 转义后插入 |
| {{event_title}} | 活动标题，主标题与纯文本首行 |
| {{event_time}} | 活动时间占位（虚构示例：12 月 25 日 14:00） |
| {{event_location}} | 活动地点占位（虚构示例：三层路演厅） |
| {{summary}} | 正文段落（运营侧提供的 1–2 句摘要） |
| {{image_alt}} | 图片位 alt 文本（图片必须带 alt，订单原文） |
| {{image_prefix}} | 客户自有对象存储前缀（可配置，如 https://mail.example-cn.cn/assets）；末尾不带 / |
| {{cta_url}} | 主按钮跳转地址（https） |
| {{secondary_url}} | 次按钮跳转地址（https） |
| {{unsubscribe_url}} | 退订链接（https） |
| {{privacy_policy_url}} | 隐私政策链接（https） |

填充规则：值一律 HTML 转义后插入；未填充即发送属于构建失败（fail closed）。
