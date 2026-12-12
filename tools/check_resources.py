# -*- coding: utf-8 -*-
"""check_resources.py — 资源检查脚本（fail closed）。

三条规则（订单 AC3）：
  FC-1 tracking_pixels == 0   —— 禁外部追踪像素：1x1/2x2 尺寸图、文件名含
                                 track/pixel/open/beacon 的图、display:none 隐蔽图
  FC-2 overseas_urls == 0     —— 每个 href/src/url() 域名必须命中白名单
                                 （{{...}} 占位、# 锚点、示例域 mail.example-cn.cn）；
                                 http:// 明文一律 FAIL；白名单未命中 FAIL
  FC-3 size < 100 KB          —— UTF-8 字节数 < 102400

用法：
  python tools/check_resources.py [paths...]     # 默认检查 samples/*.html
输出：JSON 日志 evidence/resources_check.json（逐规则 PASS/FAIL + 明细），全部 PASS 才 exit 0。
纯标准库，零网络调用。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 102400
TRACK_NAME_RE = re.compile(r"track|pixel|open\.|beacon", re.I)
# 资源域白名单：{{...}} 占位前缀（客户自有对象存储，可配置）+ 交付示例域（RFC 风格虚构域）
WHITELIST_HOSTS = {"mail.example-cn.cn"}
PLACEHOLDER_RE = re.compile(r"^\{\{[a-z_][a-z0-9_]*\}\}")
URL_RE = re.compile(r'(?:href|src)="([^"]+)"|url\((["\']?)([^)"\']+)\2\)')
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)


def extract_urls(html: str) -> list[str]:
    urls = []
    for m in URL_RE.finditer(html):
        u = m.group(1) or m.group(3) or ""
        u = u.strip()
        if u and not u.startswith("#") and u.lower() not in ("about:blank",):
            urls.append(u)
    return urls


def check_file(path: Path) -> dict:
    data = path.read_bytes()
    html = data.decode("utf-8")
    try:
        rel = str(path.relative_to(ROOT))
    except ValueError:                     # 仓库外文件（如负向测试的临时件）
        rel = path.name
    findings = {"file": rel, "rules": {}, "details": []}

    # FC-1 追踪像素
    tracking = []
    for img in IMG_RE.finditer(html):
        tag = img.group(0)
        src = re.search(r'src="([^"]+)"', tag)
        srcv = src.group(1) if src else ""
        w = re.search(r'width="(\d+)"', tag) or re.search(r"width:(\d+)px", tag)
        h = re.search(r'height="(\d+)"', tag) or re.search(r"height:(\d+)px", tag)
        tiny = w and h and int(w.group(1)) <= 2 and int(h.group(1)) <= 2
        named = bool(srcv and TRACK_NAME_RE.search(srcv))
        hidden = ("display:none" in tag or "visibility:hidden" in tag) and tiny
        # 隐蔽图只在「极小尺寸 + 隐藏」叠加时判追踪像素；
        # 深色模式双图切换（合法的 display:none 大图，如深底 logo）不误伤。
        if tiny or named or hidden:
            tracking.append(tag[:80])
    findings["rules"]["FC-1_tracking_pixels"] = {
        "status": "PASS" if not tracking else "FAIL", "count": len(tracking)}
    findings["details"] += [f"FC-1: {t}" for t in tracking]

    # FC-2 境外/非白名单 URL
    violations = []
    for u in extract_urls(html):
        if PLACEHOLDER_RE.match(u) or u.startswith("{{"):
            continue  # {{image_prefix}} 等可配置前缀占位
        if u.lower().startswith("http://"):
            violations.append(f"non-https: {u[:80]}")
            continue
        if not u.lower().startswith("https://"):
            violations.append(f"non-http(s) scheme: {u[:80]}")
            continue
        host = re.match(r"https://([^/]+)", u)
        if not host or host.group(1).lower() not in WHITELIST_HOSTS:
            violations.append(f"host not in whitelist: {u[:80]}")
    findings["rules"]["FC-2_overseas_urls"] = {
        "status": "PASS" if not violations else "FAIL", "count": len(violations)}
    findings["details"] += [f"FC-2: {v}" for v in violations]

    # FC-3 尺寸
    ok_size = len(data) < MAX_BYTES
    findings["rules"]["FC-3_size_bytes"] = {
        "status": "PASS" if ok_size else "FAIL", "size_bytes": len(data), "limit": MAX_BYTES}
    findings["all_pass"] = all(r["status"] == "PASS" for r in findings["rules"].values())
    return findings


def main() -> None:
    paths = [Path(p) for p in sys.argv[1:]] or sorted((ROOT / "samples").glob("*.html"))
    if not paths:
        raise SystemExit("ABORT: no html files to check")
    report = {"whitelist_hosts": sorted(WHITELIST_HOSTS), "files": [], "all_pass": True}
    for p in paths:
        if not p.exists():
            raise SystemExit(f"ABORT: missing {p}")
        f = check_file(p)
        report["files"].append(f)
        report["all_pass"] &= f["all_pass"]
        for rule, r in f["rules"].items():
            print(f"[{r['status']}] {f['file']} :: {rule}")
            for d in f["details"]:
                if d.startswith(rule[:4]):
                    print("   -", d)
    out = ROOT / "evidence" / "resources_check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL_PASS" if report["all_pass"] else "HAS_FAIL")
    sys.exit(0 if report["all_pass"] else 1)


if __name__ == "__main__":
    main()
