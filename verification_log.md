# Verification Log — HTML 邮件基础框架（验证记录）

> 环境：Windows 10 (19045) / Python 3.13.14 / pytest 9.2.0 / Microsoft Edge 159.0.4402.55
> （headless 渲染器 + CDP Emulation.setEmulatedMedia 媒体特性模拟）。websockets 用于 CDP 通道。
> 所有输出为真实命令原始输出（路径已脱敏为 `<repo-root>`）。

## 1. 构建（真实命令）

```
$ python -m framework.build
build OK: sample.html 8157 bytes, placeholders=['cta_url', 'event_location', 'event_time',
'event_title', 'image_alt', 'image_prefix', 'member_name', 'privacy_policy_url',
'secondary_url', 'summary', 'unsubscribe_url'], button_height=44px, footer_sha256=ed3221794090
```

## 2. 资源检查（AC3，`python tools/check_resources.py`）

```
[PASS] samples\sample.html :: FC-1_tracking_pixels
[PASS] samples\sample.html :: FC-2_overseas_urls
[PASS] samples\sample.html :: FC-3_size_bytes
ALL_PASS
```
JSON 日志：evidence/resources_check.json。FC 规则 fail closed：白名单外域名、http 明文、
1x1/命名含 track·pixel·open·beacon 的图、未填充变量均判 FAIL（负向测试见下）。

## 3. 渲染断言与截图矩阵（AC1/AC2，`python tools/render_matrix.py`）

```
render 320/600: {'320': {'scrollWidth': 320, 'viewport': 320, 'pass': True},
                 '600': {'scrollWidth': 600, 'viewport': 600, 'pass': True}}
shot: desktop-light.png (2560, 1600)   shot: desktop-dark.png (2560, 1600)
shot: webmail-light.png (2732, 1536)   shot: webmail-dark.png (2732, 1536)
shot: mobile-light.png (780, 1688)     shot: mobile-dark.png (780, 1688)
ALL_PASS
```
- scrollWidth ≤ 视口宽 = 320/600 两档均无横向溢出（单列堆叠生效）；
- 深色 = CDP 真实模拟 prefers-color-scheme（非截图后处理）；
- 三档客户端视口：桌面 1280×800 / 网页邮箱 1366×768 / 移动 390×844；
  Outlook(Word 引擎)/iOS Mail(WebKit) 专有引擎在构建环境不可安装，由框架标准兼容层
  （表格布局/VML roundrect/[if mso]）覆盖，README 如实披露。
- 渲染环境记录：evidence/screenshots_matrix.json。

## 4. 机械闸 G1–G7（`python tools/verify_gates.py`）

```
[PASS] G1_ac1_render_320_600
[PASS] G2_ac2_screenshot_matrix
[PASS] G3_ac3_resource_checks
[PASS] G4_ac4_plaintext_manifest
[PASS] G5_ac5_footer
[PASS] G6_components_coverage
[PASS] G7_head_compat_size
ALL_PASS
```

## 5. 测试（真实命令与原始输出，见 evidence/pytest_output.txt）

```
$ python -m pytest tests/ -v
tests/test_gates.py::TestG1Render::test_render_320_600_no_horizontal_overflow PASSED
...（23 项逐行输出）
============================= 23 passed in 1.30s ==============================
```
负向测试（fail-closed 实证）：
- test_tracking_pixel_fail_closed：注入 1x1 外域 open.png → FC-1 FAIL；
- test_overseas_url_fail_closed：注入白名单外 https 域 → FC-2 FAIL；
- test_http_url_fail_closed：注入 http:// 明文 → FC-2 FAIL；
- test_unset_variable_fails_closed：未定义变量填充 → SystemExit。

## 6. 逐字核对（E233）

发送原因说明在 content.py / sample.html / sample.txt / README.md 中逐字一致：
「您收到此邮件是因为您是会员空间平台的会员」（全仓扫描 0 违例）；
占位词表 {{member_name}} / {{event_title}} 逐字在模板与变量清单中。
