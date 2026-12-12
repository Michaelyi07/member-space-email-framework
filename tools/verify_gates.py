# -*- coding: utf-8 -*-
"""verify_gates.py — 交付机械闸（G1–G7）。

对应订单验收标准（逐条）：
  AC1 320/600 正确渲染（附截图）                        -> G1（render_320_600.json + 截图）
  AC2 三档客户端 × 浅色深色 = 6 截图、文字清晰           -> G2
  AC3 单封 <100KB；检查脚本确认无追踪像素/境外 URL       -> G3
  AC4 纯文本版本 + 变量清单枚举全部占位                  -> G4
  AC5 页脚退订/隐私政策/发送原因                        -> G5
  附加：G6 组件全覆盖（9 类），G7 头部兼容声明（viewport/color-scheme/VML/深色规则）

用法：python tools/verify_gates.py（输出 evidence/gates_run.json，全部 PASS exit 0）
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SEND_REASON = "您收到此邮件是因为您是会员空间平台的会员"
CLIENTS = ["desktop", "webmail", "mobile"]
MODES = ["light", "dark"]
SHOTS_EXPECTED = {f"{c}-{m}.png" for c in CLIENTS for m in MODES}
MAX_BYTES = 102400
COMPONENT_MARKERS = {
    "header_logo_swap": 'class="logo-light"',
    "header_text_fallback": ">会员空间平台</span>",
    "title": "<h1",
    "paragraph": '<p class="ink"',
    "primary_button": 'class="primary-btn"',
    "primary_button_vml": "<v:roundrect",
    "secondary_button": 'class="secondary-btn"',
    "info_card": 'class="info-card"',
    "divider": '<hr class="line"',
    "image_slot_alt": 'alt="{{image_alt}}"',
    "footer": 'class="footer bg-light"',
}


def png_size(data: bytes) -> tuple[int, int]:
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", data[16:24])


def g1_render_320_600() -> dict:
    """AC1：320/600 scrollWidth ≤ 视口（Edge headless + CDP 真实渲染断言）。"""
    p = ROOT / "evidence" / "render_320_600.json"
    if not p.exists():
        return {"gate": "G1_ac1_render_320_600", "status": "FAIL",
                "errors": ["evidence/render_320_600.json missing — run tools/render_matrix.py"]}
    r = json.loads(p.read_text(encoding="utf-8"))
    ok = r.get("all_pass") is True and set(r["results"]) == {"320", "600"}
    return {"gate": "G1_ac1_render_320_600", "status": "PASS" if ok else "FAIL",
            "engine": r.get("engine"), "results": r.get("results"), "errors": [] if ok else ["render assert failed"]}


def g2_screenshot_matrix() -> dict:
    """AC2：6 张截图覆盖 三档客户端 × 浅色/深色；PNG 有效；视口记录在案。"""
    sdir = ROOT / "evidence" / "screenshots"
    errors, shots = [], {}
    for name in sorted(SHOTS_EXPECTED):
        p = sdir / name
        if not p.exists():
            errors.append(f"missing screenshot {name}")
            continue
        w, h = png_size(p.read_bytes()[:33])
        shots[name] = [w, h]
    matrix_p = ROOT / "evidence" / "screenshots_matrix.json"
    matrix = json.loads(matrix_p.read_text(encoding="utf-8")) if matrix_p.exists() else {}
    covered = matrix.get("covers") or {}
    ok = (not errors and len(shots) == 6
          and covered.get("clients") == CLIENTS and covered.get("modes") == MODES)
    return {"gate": "G2_ac2_screenshot_matrix", "status": "PASS" if ok else "FAIL",
            "shots": shots, "clients": covered.get("clients"), "modes": covered.get("modes"),
            "viewport_annotation": matrix.get("viewport_annotation"), "errors": errors}


def g3_resource_checks() -> dict:
    """AC3：<100KB + 无追踪像素 + 无境外/非白名单 URL（fail-closed 脚本）。"""
    sys.path.insert(0, str(ROOT / "tools"))
    import check_resources as cr
    errors = []
    files = []
    for p in sorted((ROOT / "samples").glob("*.html")):
        f = cr.check_file(p)
        files.append(f)
        if not f["all_pass"]:
            errors.append(f"{f['file']}: " + ", ".join(
                k for k, v in f["rules"].items() if v["status"] != "PASS"))
    ok = bool(files) and not errors
    return {"gate": "G3_ac3_resource_checks", "status": "PASS" if ok else "FAIL",
            "files": [{k: v for k, v in f.items() if k != "details"} for f in files],
            "errors": errors}


def g4_plaintext_and_manifest() -> dict:
    """AC4：sample.txt 存在；变量清单集合 == 模板占位集合（不多不少）。"""
    sys.path.insert(0, str(ROOT))
    from framework import build as fb
    from framework.content import VARIABLES
    errors = []
    html = (ROOT / "samples" / "sample.html").read_text(encoding="utf-8")
    txt_p = ROOT / "samples" / "sample.txt"
    if not txt_p.exists():
        errors.append("samples/sample.txt missing")
        txt = ""
    else:
        txt = txt_p.read_text(encoding="utf-8")
    md_p = ROOT / "samples" / "variables.md"
    md = md_p.read_text(encoding="utf-8") if md_p.exists() else ""
    pv, pt = fb.placeholders(html), fb.placeholders(txt)
    manifest_vars = set(VARIABLES)
    md_vars = set(re.findall(r"\{\{([a-z_][a-z0-9_]*)\}\}", md))
    if pv != pt:
        errors.append(f"html/txt placeholder mismatch: {sorted(pv ^ pt)}")
    if pv != manifest_vars:
        errors.append(f"html placeholders != manifest: extra={sorted(pv - manifest_vars)} missing={sorted(manifest_vars - pv)}")
    if md_vars != manifest_vars:
        errors.append(f"variables.md != manifest: {sorted(md_vars ^ manifest_vars)}")
    ok = not errors
    return {"gate": "G4_ac4_plaintext_manifest", "status": "PASS" if ok else "FAIL",
            "placeholder_count": len(pv), "plaintext_exists": txt_p.exists(),
            "variables_md_exists": md_p.exists(), "errors": errors}


def g5_footer() -> dict:
    """AC5：页脚三件套（退订/隐私政策/发送原因逐字），无电话邮箱；页脚 hash 与 manifest 一致。"""
    errors = []
    html = (ROOT / "samples" / "sample.html").read_text(encoding="utf-8")
    for token in (SEND_REASON, "{{unsubscribe_url}}", "{{privacy_policy_url}}", ">退订</a>", ">隐私政策</a>"):
        if token not in html:
            errors.append(f"footer missing {token[:40]}")
    if re.search(r'href="tel:', html) or re.search(r'href="mailto:', html):
        errors.append("phone/email link present in footer")
    m = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(ROOT))
    from framework.components import footer
    digest = hashlib.sha256(footer().encode("utf-8")).hexdigest()
    if m.get("footer_sha256") != digest:
        errors.append("footer hash mismatch vs manifest")
    ok = not errors
    return {"gate": "G5_ac5_footer", "status": "PASS" if ok else "FAIL",
            "footer_sha256": digest[:12], "errors": errors}


def g6_components_coverage() -> dict:
    """9 类组件全部在场（含 VML 回退与深色 logo 双图）。"""
    html = (ROOT / "samples" / "sample.html").read_text(encoding="utf-8")
    missing = [k for k, marker in COMPONENT_MARKERS.items() if marker not in html]
    ok = not missing
    return {"gate": "G6_components_coverage", "status": "PASS" if ok else "FAIL",
            "components_checked": sorted(COMPONENT_MARKERS), "errors": [f"missing {m}" for m in missing]}


def g7_head_compat_and_size() -> dict:
    """viewport / color-scheme / prefers-color-scheme / [if mso] VML / <100KB。"""
    html = (ROOT / "samples" / "sample.html").read_text(encoding="utf-8")
    errors = []
    if 'name="viewport"' not in html:
        errors.append("viewport meta missing")
    if 'name="color-scheme"' not in html:
        errors.append("color-scheme meta missing")
    if "prefers-color-scheme: dark" not in html:
        errors.append("dark mode media query missing")
    if "logo-dark" not in html:
        errors.append("dark-background logo variant missing")
    if "PixelsPerInch" not in html:
        errors.append("[if mso] PixelsPerInch missing")
    size = len(html.encode("utf-8"))
    if size >= MAX_BYTES:
        errors.append(f"size {size} >= {MAX_BYTES}")
    ok = not errors
    return {"gate": "G7_head_compat_size", "status": "PASS" if ok else "FAIL",
            "size_bytes": size, "errors": errors}


GATES = [g1_render_320_600, g2_screenshot_matrix, g3_resource_checks,
         g4_plaintext_and_manifest, g5_footer, g6_components_coverage, g7_head_compat_and_size]


def run_all() -> dict:
    logs = [g() for g in GATES]
    return {"root": ROOT.name, "gates": logs,
            "all_pass": all(g["status"] == "PASS" for g in logs)}


def main() -> None:
    report = run_all()
    out = ROOT / "evidence" / "gates_run.json"
    for g in report["gates"]:
        print(f"[{g['status']}] {g['gate']}")
        for e in g.get("errors", []):
            print("   -", e)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL_PASS" if report["all_pass"] else "HAS_FAIL")
    sys.exit(0 if report["all_pass"] else 1)


if __name__ == "__main__":
    main()
