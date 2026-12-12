# -*- coding: utf-8 -*-
"""real_clients_matrix.py — 真实客户端实测截图矩阵（备用方案，订单 AC2）。

  webmail  = 自托管网页邮箱 Mailpit v1.35（本机 SMTP 收信，浏览器真实渲染，浅/深 = CDP
             prefers-color-scheme 真实媒体模拟）
  desktop  = Mozilla Thunderbird 162.0（真实桌面客户端，Gecko 引擎，打开 render.eml，
             浅色/深色主题各一次，窗口实截）

  mobile   = 硬件约束披露：本机与服务器均无虚拟化加速（VT off / 云主机无嵌套 KVM），
             官方 Android 模拟器不可行；移动档保留 Chromium 移动视口渲染
             （tools/render_matrix.py），文件名如实标注 emulated。

产出：evidence/screenshots/{webmail,desktop}-{light,dark}.png + screenshots_matrix.json 更新
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import render_matrix as rm  # noqa: E402  复用 CDP 会话与浏览器生命周期

OUT = ROOT / "evidence" / "screenshots"
EML = ROOT / "evidence" / "render_copy" / "render.eml"

# Mailpit web UI 地址：默认本机回环（可经环境变量覆盖为任意部署地址）
MAILPIT_HTTP = os.environ.get(
    "MAILPIT_HTTP", "http://" + os.environ.get("MAILPIT_HOST", "127.0.0.1") + ":8025")
TB_EXE = os.environ.get("TB_EXE", "E:/Apps/Thunderbird/thunderbird.exe")
TB_PROFILE = os.environ.get("TB_PROFILE", "E:/Apps/2704-clients/tb-profile")
WEBMAIL_VIEWPORT = (1366, 768)
DESKTOP_VIEWPORT = (1280, 800)

LIGHT_THEME = "thunderbird-compactlight@mozilla.org"
DARK_THEME = "thunderbird-compact-dark@mozilla.org"


def shot_mailpit() -> list[dict]:
    """网页邮箱：Mailpit web UI（真实浏览器渲染邮件 iframe）。"""
    import asyncio
    msg_id = json.loads(subprocess.run(
        ["curl", "-s", f"{MAILPIT_HTTP}/api/v1/messages?limit=1"],
        capture_output=True, text=True, timeout=30).stdout)["messages"][0]["ID"]
    view_url = f"{MAILPIT_HTTP}/view/{msg_id}"
    shots = []

    async def run():
        proc, ws_url, tmp = rm.start_edge(view_url)
        try:
            async with rm.cdp_session(ws_url) as s:
                await s.cmd("Runtime.enable")
                await s.cmd("Page.enable")
                for scheme in ("light", "dark"):
                    await s.cmd("Emulation.setDeviceMetricsOverride",
                                {"width": WEBMAIL_VIEWPORT[0], "height": WEBMAIL_VIEWPORT[1],
                                 "deviceScaleFactor": 1.5, "mobile": False})
                    await s.cmd("Emulation.setEmulatedMedia",
                                {"features": [{"name": "prefers-color-scheme", "value": scheme}]})
                    await s.cmd("Page.navigate", {"url": view_url})
                    await asyncio.sleep(2.0)
                    cap = await s.cmd("Page.captureScreenshot", {"format": "png"})
                    import base64
                    data = base64.b64decode(cap["data"])
                    out = OUT / f"webmail-{scheme}.png"
                    out.write_bytes(data)
                    shots.append({"file": out.name, "client": "webmail (self-hosted Mailpit v1.35 web UI)",
                                  "viewport": list(WEBMAIL_VIEWPORT), "mode": scheme,
                                  "engine": "browser rendering (Chromium 159 via CDP)",
                                  "png_size": list(rm.png_size(data))})
                    print("shot:", out.name)
        finally:
            rm.stop_edge(proc, tmp)
    asyncio.run(run())
    return shots


def tb_set_theme(theme_id: str) -> None:
    # 1) user.js：主题 id + 深色档开邮件深色适配（TB 162 DarkReader.mjs）
    user_js = Path(TB_PROFILE) / "user.js"
    lines = user_js.read_text(encoding="utf-8").splitlines()
    lines = [ln for ln in lines if not ln.startswith("user_pref(\"extensions.activeThemeID\"")
             and not ln.startswith("user_pref(\"mail.dark-reader.enabled\"")]
    lines.append(f'user_pref("extensions.activeThemeID", "{theme_id}");')
    if theme_id == DARK_THEME:
        lines.append('user_pref("mail.dark-reader.enabled", true);')
    user_js.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # 2) extensions.json：主题激活态存在 addons 存储里，直接 patch（prefs 会被它覆盖）
    ext = Path(TB_PROFILE) / "extensions.json"
    data = json.loads(ext.read_text(encoding="utf-8"))
    for a in data["addons"]:
        if a.get("type") == "theme":
            want_active = a["id"] == theme_id
            a["userDisabled"] = not want_active
            a["active"] = want_active
    ext.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    # 3) addonStartup 缓存由 extensions.json 重建
    startup = Path(TB_PROFILE) / "addonStartup.json.lz4"
    if startup.exists():
        startup.unlink()


def kill_thunderbird() -> None:
    subprocess.run(["taskkill", "/IM", "thunderbird.exe", "/F"], capture_output=True)
    time.sleep(2)


def shot_thunderbird() -> list[dict]:
    """桌面客户端：Thunderbird 真实打开 render.eml，窗口实截（浅/深主题）。"""
    import ctypes
    from ctypes import wintypes
    from PIL import ImageGrab
    shots = []
    user32 = ctypes.windll.user32
    for scheme, theme in (("light", LIGHT_THEME), ("dark", DARK_THEME)):
        kill_thunderbird()
        tb_set_theme(theme)
        subprocess.Popen([TB_EXE, "-profile", TB_PROFILE, str(EML)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rect = None
        deadline = time.time() + 30
        while time.time() < deadline:
            time.sleep(1.5)

            def find_window():
                result = []

                @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
                def cb(hwnd, _l):
                    length = user32.GetWindowTextLengthW(hwnd)
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    title = buf.value
                    # 消息窗口标题 = 「<主题> - Mozilla Thunderbird」；按主题前缀精确匹配
                    if ("会员空间平台 · 邮件通知" in title and "Thunderbird" in title) \
                            and user32.IsWindowVisible(hwnd):
                        r = wintypes.RECT()
                        user32.GetWindowRect(hwnd, ctypes.byref(r))
                        if (r.right - r.left) > 400 and (r.bottom - r.top) > 300:
                            result.append((hwnd, r))
                    return True
                user32.EnumWindows(cb, 0)
                return result[0] if result else None

            win = find_window()
            if win:
                hwnd, r = win
                user32.SetForegroundWindow(hwnd)
                time.sleep(1.5)
                img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
                out = OUT / f"desktop-{scheme}.png"
                img.save(out)
                shots.append({"file": out.name, "client": "Mozilla Thunderbird 162.0 (desktop)",
                              "viewport": [img.width, img.height], "mode": scheme,
                              "engine": "Gecko (real client window capture)",
                              "theme_pref": theme,
                              "png_size": [img.width, img.height]})
                print("shot:", out.name, img.size)
                break
        else:
            raise SystemExit(f"ABORT: Thunderbird window not found for {scheme}")
    kill_thunderbird()
    return shots


def main() -> None:
    shots = shot_mailpit() + shot_thunderbird()
    # 更新矩阵记录：mobile 保持 Chromium 移动视口（emulated，如实标注）
    matrix_p = ROOT / "evidence" / "screenshots_matrix.json"
    matrix = json.loads(matrix_p.read_text(encoding="utf-8"))
    old = {s["file"]: s for s in matrix.get("shots", [])}
    mobile = [old[f] for f in ("mobile-light.png", "mobile-dark.png") if f in old]
    for m in mobile:
        m["client"] = "mobile viewport emulation (Chromium; no VT on build machine — disclosed)"
    matrix["shots"] = shots + mobile
    matrix["clients"] = ["desktop", "webmail", "mobile"]
    matrix["client_labels"] = {"desktop": "Mozilla Thunderbird 162.0 (real client)",
                               "webmail": "self-hosted Mailpit v1.35 web UI (real webmail)",
                               "mobile": "Chromium mobile viewport emulation (disclosed)"}
    matrix["modes"] = ["light", "dark"]
    matrix["real_client_note"] = ("desktop 与 webmail 为真实客户端实测；mobile 档受硬件约束"
                                  "（本机 VT off、云服务器无嵌套 KVM）为 Chromium 移动视口渲染，如实披露")
    matrix_p.write_text(json.dumps(matrix, ensure_ascii=False, indent=2), encoding="utf-8")
    print("matrix updated:", [s["file"] for s in matrix["shots"]])


if __name__ == "__main__":
    main()
