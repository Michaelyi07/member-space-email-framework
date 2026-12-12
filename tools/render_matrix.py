# -*- coding: utf-8 -*-
"""render_matrix.py — 截图矩阵与渲染断言（Edge headless + CDP 真实媒体特性模拟）。

产出（evidence/）：
  screenshots/desktop-light.png  desktop-dark.png   桌面客户端档 1280x800
  screenshots/webmail-light.png webmail-dark.png    网页邮箱档   1366x768
  screenshots/mobile-light.png  mobile-dark.png     移动邮件档   390x844
  render_320_600.json                               320/600 渲染断言（scrollWidth ≤ 视口）
  screenshots_matrix.json                           渲染环境记录（引擎/版本/视口/媒体模拟方式）

深色模式 = CDP Emulation.setEmulatedMedia prefers-color-scheme:dark —— 真实媒体特性
模拟（非截图后处理）。客户端档位为三档真实浏览器视口；Outlook(Word 引擎)/iOS Mail
(WebKit) 专有引擎差异由框架的表格布局/VML/[if mso] 标准兼容层覆盖并在 README 披露。
依赖：websockets（标准安装），其余纯标准库。
"""
from __future__ import annotations

import base64
import json
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    import websockets  # noqa: F401  探测依赖
except ImportError:
    websockets = None

import os

ROOT = Path(__file__).resolve().parent.parent
FILLED = ROOT / "evidence" / "render_copy"
OUT = ROOT / "evidence"
EDGE = os.environ.get("EMAIL_EDGE_PATH", r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
TMP_DIR = os.environ.get("EMAIL_TMP_DIR", tempfile.gettempdir())

VIEWPORTS = {
    "desktop": (1280, 800),
    "webmail": (1366, 768),
    "mobile": (390, 844),
}
RENDER_WIDTHS = [320, 600]


def png_size(data: bytes) -> tuple[int, int]:
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", data[16:24])


def start_edge(page_url: str) -> tuple[subprocess.Popen, str, Path]:
    """启动 headless Edge 并返回 (进程, 页面 ws url, 临时 profile)。"""
    tmp = Path(tempfile.mkdtemp(prefix="mailrender_", dir=TMP_DIR))
    port = 9227
    proc = subprocess.Popen(
        [EDGE, "--headless", "--disable-gpu", "--no-first-run",
         f"--user-data-dir={tmp}", f"--remote-debugging-port={port}", page_url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ws_url = None
    for _ in range(40):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2) as r:
                targets = json.loads(r.read().decode("utf-8"))
            pages = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
            if pages:
                ws_url = pages[0]["webSocketDebuggerUrl"]
                break
        except Exception:
            continue
    if not ws_url:
        stop_edge(proc, tmp)
        raise SystemExit("ABORT: CDP target not reachable")
    return proc, ws_url, tmp


def stop_edge(proc: subprocess.Popen, tmp: Path) -> None:
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like '%msedge%'\" "
          f"| Where-Object {{$_.CommandLine -like '*{tmp.as_posix()}*'}} "
          "| ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
    proc.terminate()
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)


def cdp_session(ws_url: str):
    """CDP WebSocket 会话：send(method, params) -> id 对应结果。"""
    import asyncio
    import websockets

    class Session:
        def __init__(self):
            self._id = 0

        async def __aenter__(self):
            self._ws = await websockets.connect(ws_url, max_size=50 * 1024 * 1024)
            return self

        async def __aexit__(self, *exc):
            await self._ws.close()

        async def cmd(self, method: str, params: dict | None = None, timeout: float = 20):
            self._id += 1
            await self._ws.send(json.dumps({"id": self._id, "method": method,
                                            "params": params or {}}))
            deadline = time.time() + timeout
            while time.time() < deadline:
                raw = await asyncio.wait_for(self._ws.recv(), timeout=deadline - time.time())
                msg = json.loads(raw)
                if msg.get("id") == self._id:
                    if "error" in msg:
                        raise RuntimeError(f"CDP error {method}: {msg['error']}")
                    return msg.get("result", {})
            raise TimeoutError(method)

    return Session()


def make_logo(color_bg: tuple, color_text: tuple) -> str:
    """PIL 生成品牌 logo 占位图（无外部资源）。"""
    import io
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


def make_hero() -> str:
    import io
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


def render_all() -> None:
    import asyncio

    if websockets is None:
        raise SystemExit("ABORT: websockets 未安装（渲染矩阵依赖）")
    html = FILLED / "render.html"
    if not html.exists():
        raise SystemExit(f"ABORT: {html} missing — 先跑 python -m framework.build --filled evidence/render_copy")
    # 截图副本内嵌本地生成的占位图（data URI）：外链占位域不解析，截图可见真实图
    logo_light = make_logo((31, 42, 68), (232, 220, 200))
    logo_dark = make_logo((20, 28, 48), (232, 220, 200))
    hero = make_hero()
    src = html.read_text(encoding="utf-8")
    src = src.replace("https://mail.example-cn.cn/assets/header-logo.png", logo_light)
    src = src.replace("https://mail.example-cn.cn/assets/header-logo-dark.png", logo_dark)
    src = src.replace("https://mail.example-cn.cn/assets/event-hero.png", hero)
    html.write_text(src, encoding="utf-8")

    async def run():
        proc, ws_url, tmp = start_edge(html.as_uri())
        try:
            async with cdp_session(ws_url) as s:
                await s.cmd("Runtime.enable")
                await s.cmd("Page.enable")
                env = {}
                ver = await s.cmd("Browser.getVersion")
                env["browser"] = ver.get("product"), ver.get("userAgent")[:80]

                # --- 320/600 渲染断言（scrollWidth ≤ 视口宽 = 无横向溢出）---
                widths_result = {}
                for w in RENDER_WIDTHS:
                    await s.cmd("Emulation.setDeviceMetricsOverride",
                                {"width": w, "height": 900, "deviceScaleFactor": 1, "mobile": w < 500})
                    r = await s.cmd("Runtime.evaluate",
                                    {"expression": "document.documentElement.scrollWidth",
                                     "returnByValue": True})
                    sw = r["result"]["value"]
                    widths_result[str(w)] = {"scrollWidth": sw, "viewport": w, "pass": sw <= w}
                (OUT / "render_320_600.json").write_text(
                    json.dumps({"engine": "Chromium (Edge headless, CDP)",
                                "results": widths_result,
                                "all_pass": all(v["pass"] for v in widths_result.values())},
                               ensure_ascii=False, indent=2), encoding="utf-8")
                print("render 320/600:", widths_result)

                # --- 6 截图矩阵（3 档视口 × 浅色/深色）---
                shots = []
                for name, (w, h) in VIEWPORTS.items():
                    for scheme in ("light", "dark"):
                        await s.cmd("Emulation.setDeviceMetricsOverride",
                                    {"width": w, "height": h, "deviceScaleFactor": 2,
                                     "mobile": name == "mobile"})
                        await s.cmd("Emulation.setEmulatedMedia",
                                    {"features": [{"name": "prefers-color-scheme", "value": scheme}]})
                        await s.cmd("Page.navigate", {"url": html.as_uri()})
                        await asyncio.sleep(1.0)
                        cap = await s.cmd("Page.captureScreenshot", {"format": "png"})
                        data = base64.b64decode(cap["data"])
                        out = OUT / "screenshots" / f"{name}-{scheme}.png"
                        out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(data)
                        shots.append({"file": out.name, "viewport": [w, h],
                                      "prefers_color_scheme": scheme,
                                      "png_size": list(png_size(data))})
                        print("shot:", out.name, png_size(data))
                env["browser"] = {"product": ver.get("product"), "user_agent_prefix": ver.get("userAgent", "")[:100]}
                (OUT / "screenshots_matrix.json").write_text(json.dumps({
                    "engine": "Chromium headless (Edge) via CDP",
                    "dark_mode_method": "Emulation.setEmulatedMedia prefers-color-scheme (real media-feature emulation)",
                    "viewport_annotation": "每个截图文件名含档位与色系，尺寸见 screenshots_matrix.json",
                    "browser": env["browser"], "shots": shots,
                    "covers": {"clients": ["desktop", "webmail", "mobile"],
                               "modes": ["light", "dark"]},
                }, ensure_ascii=False, indent=2), encoding="utf-8")
        finally:
            stop_edge(proc, tmp)

    asyncio.run(run())
    if websockets is None:
        raise SystemExit("unreachable")


def main() -> None:
    render_all()
    report = json.loads((OUT / "render_320_600.json").read_text(encoding="utf-8"))
    shots = json.loads((OUT / "screenshots_matrix.json").read_text(encoding="utf-8"))
    ok = report["all_pass"] and len(shots["shots"]) == 6
    print("ALL_PASS" if ok else "HAS_FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
