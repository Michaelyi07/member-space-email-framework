# HTML Email Base Framework — Member Space Platform

通知类与营销类邮件复用的 HTML 邮件基础框架：单栏 600px 表格布局、内联 CSS、
320px 自动单列堆叠；9 类组件；深色模式（prefers-color-scheme + 深色背景标识）；
纯文本孪生版本；{{...}} 变量体系；fail-closed 资源检查。全部文案虚构，无客户名。

## Contents

```
framework/content.py      内容单一正源：色板（#1F2A44 / #E4572E）、文案（虚构）、变量表、规格
framework/components.py   组件库（表格布局 + 内联样式 + 深色模式 + VML 兼容）
framework/build.py        构建脚本：组装 → 内联单文件 HTML + 纯文本 + 变量清单 + manifest
samples/sample.html       内联后的示例邮件（保留 {{...}} 占位原文，8.3KB << 100KB）
samples/sample.eml        multipart/alternative 实物（text/plain 在前，RFC 2046）
samples/sample.txt        纯文本孪生（与 HTML 语义等价，同一内容正源生成）
samples/variables.md      变量清单（枚举全部占位变量，不多不少）
tools/check_resources.py  资源检查（FC-1 追踪像素 / FC-2 白名单外 URL / FC-3 尺寸，fail closed）
tools/render_matrix.py    截图矩阵与 320/600 渲染断言（Edge headless + CDP 媒体特性模拟）
tools/verify_gates.py     机械闸 G1–G7（对应 5 条 AC + 组件覆盖 + 头部兼容）
tests/test_gates.py       25 项 pytest（含追踪像素/境外 URL/未填充变量 fail-closed 负向测试）
evidence/                 闸门日志、pytest 原始输出、6 张客户端截图、渲染环境记录
manifest.json             交付清单（含页脚 sha256、规格数值）
```

## 组件清单（9 类，订单原文）

页眉（图片版 + 深色模式双图切换 + 纯文字回退版）· 主标题 · 正文段落 · 主按钮
（≥44px，表格按钮写法，Word 引擎走 VML roundrect）· 次按钮 · 信息卡片（键值对）·
分隔线 · 图片位（alt 必填，构建期强制）· 页脚（退订链接、隐私政策链接、发送原因说明
「您收到此邮件是因为您是会员空间平台的会员」，无电话与邮箱链接）。

## 深色模式

- `<meta name="color-scheme" content="light dark">` + `prefers-color-scheme: dark` 媒体查询；
- 深色下全部文字与底色重映射（正文 #E8DCC8 / 底 #141C30 / 卡片 #1F2A44），对比度保持可读；
- 标识提供深色背景版本：页眉双图切换（浅色 logo 深色下自动换深底 logo）；
- `forced-colors: active` 下次按钮保留边框。

## Run

```bash
# 构建（Python 3.11+，纯标准库）：产出 samples/ 与 manifest.json
python -m framework.build

# 产出填充虚构值的渲染副本（截图矩阵用）
python -m framework.build --filled evidence/render_copy

# 资源检查（fail closed）：JSON 日志 evidence/resources_check.json
python tools/check_resources.py

# 截图矩阵（3 档客户端视口 × 浅色/深色 = 6 张）+ 320/600 渲染断言（依赖 websockets）
python tools/render_matrix.py

# 机械闸 G1–G7
python tools/verify_gates.py

# 测试（pytest.ini 已配 pythonpath=.）
python -m pytest tests/ -v
```

## 客户端截图矩阵说明（如实披露）

6 张截图 = 三档客户端视口（桌面 1280×800 / 网页邮箱 1366×768 / 移动 390×844）×
浅色/深色，由 Chromium headless（Edge 159）经 CDP `Emulation.setEmulatedMedia`
真实模拟 prefers-color-scheme 渲染（非截图后处理）。构建环境无法安装
Outlook(Word 引擎) 与 iOS Mail(WebKit) 专有客户端；引擎差异由框架的标准兼容层覆盖
（表格布局、role=presentation、表格按钮、[if mso] VML roundrect、PixelsPerInch=96、
-webkit 前缀、forced-colors 回退），每个截图文件名含档位与色系标注，渲染环境记录见
evidence/screenshots_matrix.json。

## 变量与对接点

占位语法 `{{variable_name}}`，共 11 个变量（清单见 samples/variables.md）：
{{member_name}}、{{event_title}}、{{event_time}}、{{event_location}}、{{summary}}、
{{image_alt}}、{{image_prefix}}、{{cta_url}}、{{secondary_url}}、{{unsubscribe_url}}、
{{privacy_policy_url}}。填充规则：HTML 转义后插入；未填充即发送 = 构建失败（fail closed）。
对接点：{{image_prefix}} 指向客户自有对象存储前缀（可配置）；邮件发送侧按
multipart/alternative 封装（text/plain 在前，RFC 2046）。

## 边界声明

全部文案虚构；无真实个人/企业信息；无客户名；不含追踪像素；不引用境外 CDN；
构建/测试零网络调用（check_resources 为本地静态断言）；单封 HTML 8.3KB < 100KB。
