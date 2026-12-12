# Verification Log — HTML 邮件基础框架（验证记录）

> 环境：Windows 10 (19045) / Python 3.13.14 / pytest 9.2.0 / Microsoft Edge 159.0.4402.55
> （headless 渲染器 + CDP Emulation.setEmulatedMedia 媒体特性模拟）。websockets 用于 CDP 通道。
> 所有输出为真实命令原始输出（路径已脱敏为 `<repo-root>`）。

## 1. 构建（真实命令）

```
$ python -m framework.build
build OK: sample.html 8329 bytes, placeholders=[11 项集合与 variables.md 一致], button_height=44px, footer_sha256=be722b92c94d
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

## 3. 渲染断言与截图矩阵（AC1/AC2）

### 3a. 320/600 渲染断言（`python tools/render_matrix.py`）

```
render 320/600: {'320': {'scrollWidth': 320, 'viewport': 320, 'pass': True},
                 '600': {'scrollWidth': 600, 'viewport': 600, 'pass': True}}
ALL_PASS
```
scrollWidth ≤ 视口宽 = 320/600 两档均无横向溢出（单列堆叠生效）；mobile-light/dark.png
为 Chromium 移动视口渲染（构建环境与云主机均无 CPU 虚拟化，如实披露）。

### 3b. 真实客户端实测（备用方案，`python tools/make_render_eml.py && python tools/real_clients_matrix.py`）

```
shot: webmail-light.png      (webmail: 自托管 Mailpit v1.35 web UI，浏览器真实渲染)
shot: webmail-dark.png       (CDP prefers-color-scheme 真实媒体模拟)
shot: desktop-light.png (876, 728)   (desktop: Mozilla Thunderbird 162.0 消息窗口实截)
shot: desktop-dark.png  (876, 728)   (TB 深色主题 + mail.dark-reader.enabled 邮件深色适配)
```
- 桌面：Thunderbird 162.0（E:\Apps\Thunderbird）以专用 profile 打开 render.eml
  （multipart/alternative，text/plain 在前），浅色/深色两档窗口实截；深色档用 TB
  内置 DarkReader 机制（DarkReader.mjs adaptMessageForDarkMode）适配邮件为深色可读。
- 网页邮箱：Mailpit SMTP 收信后经浏览器查看 HTML 视图；深色档为 CDP 真实媒体模拟。
- 原始渲染环境记录：evidence/screenshots_matrix.json（每张含 client/engine/viewport/mode）。

### 3c. 移动邮件 App 真机实测（tools/pop3_server.py + K-9 Mail）

```
$ python tools/make_render_eml.py && python tools/pop3_server.py --port 11110
POP3 serving 1 message (37821 bytes) on 0.0.0.0:11110 (USER=member)
$ adb install k9.apk   -> Success
```
- 真机：荣耀 DIO-AN00，K-9 Mail（POP3 192.168.1.7:11110 / SMTP 192.168.1.7:1025），
  收件箱收到样例邮件并打开渲染：浅色（系统浅色）与深色（系统深色，K-9 界面转深、
  邮件文字清晰可读）各一张，另附滚动至主/次按钮与页脚的补充视图；
- evidence/screenshots/mobile-light.png / mobile-light-2.png / mobile-dark.png / mobile-dark-2.png；
- 全部三档客户端（桌面/网页邮箱/移动 App）均为真实实测。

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
...（25 项逐行输出）
============================= 25 passed in 1.73s ==============================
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
