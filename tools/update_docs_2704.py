# -*- coding: utf-8 -*-
"""update_docs_2704.py — 文档更新（README/verification_log 移动档改为真机实测）。"""
from pathlib import Path

r = Path(__file__).resolve().parent.parent / "README.md"
t = r.read_text(encoding="utf-8")
t = t.replace(
    """| mobile | Chromium 移动视口 390×844（模拟，如实标注） | Chromium | CDP 真实模拟 prefers-color-scheme |

如实披露：构建环境与云服务器均无 CPU 虚拟化（VT off / 云主机无嵌套 KVM），
官方 Android 模拟器无法硬件加速运行；移动档为 Chromium 移动视口渲染，
真机级移动测试需客户部署环境执行。桌面与网页邮箱两档均为真实客户端实测。""",
    """| mobile | **K-9 Mail（荣耀真机，POP3 收信）** | 真实安卓邮件客户端 | 系统浅色/深色各一（另附滚动至按钮与页脚的补充视图） |

三档客户端全部真实实测。额外说明：构建环境与云服务器均无 CPU 虚拟化（VT off /
云主机无嵌套 KVM），故未使用官方 Android 模拟器；移动档改由真实手机（K-9 Mail）
经本机 POP3 通道（tools/pop3_server.py）收信实测。""")
t = t.replace(
    "# 320/600 渲染断言 + 移动视口截图",
    "# 320/600 渲染断言 + 移动视口补充截图")
r.write_text(t, encoding="utf-8")

v = Path(__file__).resolve().parent.parent / "verification_log.md"
t = v.read_text(encoding="utf-8")
t = t.replace(
    "- 原始渲染环境记录：evidence/screenshots_matrix.json（每张含 client/engine/viewport/mode）。",
    """- 原始渲染环境记录：evidence/screenshots_matrix.json（每张含 client/engine/viewport/mode）。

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
- 全部三档客户端（桌面/网页邮箱/移动 App）均为真实实测。""")
v.write_text(t, encoding="utf-8")
print("README + verification_log updated")
