# -*- coding: utf-8 -*-
"""test_gates.py — 交付验证测试（纯标准库）。

AC1 -> TestG1Render；AC2 -> TestG2Matrix；AC3 -> TestG3Resources（含负向 fail-closed）；
AC4 -> TestG4Plaintext；AC5 -> TestG5Footer；组件/头部 -> TestG6Coverage / TestG7Head。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import check_resources as cr  # noqa: E402
from framework import build as fb  # noqa: E402
from framework.components import footer, primary_button  # noqa: E402
from framework.content import CTA_MIN_HEIGHT, MAX_BYTES, SAMPLE_VARS, SEND_REASON, VARIABLES  # noqa: E402

SAMPLE = (ROOT / "samples" / "sample.html").read_text(encoding="utf-8")
SAMPLE_TXT = (ROOT / "samples" / "sample.txt").read_text(encoding="utf-8")


class TestG1Render:
    def test_render_320_600_no_horizontal_overflow(self):
        r = json.loads((ROOT / "evidence" / "render_320_600.json").read_text(encoding="utf-8"))
        assert r["all_pass"] is True
        assert r["results"]["320"]["scrollWidth"] <= 320
        assert r["results"]["600"]["scrollWidth"] <= 600

    def test_stack_media_query_present(self):
        assert "@media only screen and (max-width:620px)" in SAMPLE
        assert "width:100% !important" in SAMPLE


class TestG2Matrix:
    def test_six_screenshots_cover_clients_and_modes(self):
        m = json.loads((ROOT / "evidence" / "screenshots_matrix.json").read_text(encoding="utf-8"))
        assert set(m["covers"]["clients"]) == {"desktop", "webmail", "mobile"}
        assert set(m["covers"]["modes"]) == {"light", "dark"}
        names = {s["file"] for s in m["shots"]}
        assert names == {f"{c}-{mode}.png" for c in m["covers"]["clients"] for mode in m["covers"]["modes"]}

    def test_dark_mode_is_real_media_emulation(self):
        m = json.loads((ROOT / "evidence" / "screenshots_matrix.json").read_text(encoding="utf-8"))
        assert "prefers-color-scheme" in m["dark_mode_method"]

    def test_screenshot_files_valid_png(self):
        for p in (ROOT / "evidence" / "screenshots").glob("*.png"):
            assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


class TestG3Resources:
    def test_check_resources_all_pass(self):
        import subprocess
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "check_resources.py")],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout
        report = json.loads((ROOT / "evidence" / "resources_check.json").read_text(encoding="utf-8"))
        assert report["all_pass"] is True

    def test_sample_under_100kb_utf8(self):
        size = (ROOT / "samples" / "sample.html").stat().st_size
        assert size < MAX_BYTES

    def test_tracking_pixel_fail_closed(self, tmp_path):
        html = (ROOT / "samples" / "sample.html").read_text(encoding="utf-8")
        bad = html.replace('<meta name="viewport"', '<img src="https://cdn.evil-example.net/open.png" width="1" height="1" alt=""><meta name="viewport"', 1)
        f = tmp_path / "bad.html"
        f.write_text(bad, encoding="utf-8")
        assert cr.check_file(f)["rules"]["FC-1_tracking_pixels"]["status"] == "FAIL"

    def test_overseas_url_fail_closed(self, tmp_path):
        html = (ROOT / "samples" / "sample.html").read_text(encoding="utf-8")
        bad = html.replace('href="{{cta_url}}"', 'href="https://cdn.some-cdn.net/x.png"', 1)
        f = tmp_path / "bad.html"
        f.write_text(bad, encoding="utf-8")
        assert cr.check_file(f)["rules"]["FC-2_overseas_urls"]["status"] == "FAIL"

    def test_http_url_fail_closed(self, tmp_path):
        html = (ROOT / "samples" / "sample.html").read_text(encoding="utf-8")
        bad = html.replace('href="{{cta_url}}"', 'href="http://mail.example-cn.cn/x.png"', 1)
        f = tmp_path / "bad.html"
        f.write_text(bad, encoding="utf-8")
        assert cr.check_file(f)["rules"]["FC-2_overseas_urls"]["status"] == "FAIL"

    def test_unset_variable_fails_closed(self):
        with pytest.raises(SystemExit):
            fb.fill("hello {{unknown_var}}", SAMPLE_VARS)


class TestG4Plaintext:
    def test_plaintext_exists_and_semantic_equivalent(self):
        assert SAMPLE_TXT.strip()
        for token in ("{{event_title}}", "{{member_name}}", SEND_REASON,
                      "{{unsubscribe_url}}", "{{privacy_policy_url}}"):
            assert token in SAMPLE_TXT

    def test_placeholder_set_equality(self):
        pv, pt = fb.placeholders(SAMPLE), fb.placeholders(SAMPLE_TXT)
        assert pv == pt == set(VARIABLES)

    def test_variables_md_covers_all(self):
        import re
        md = (ROOT / "samples" / "variables.md").read_text(encoding="utf-8")
        md_vars = set(re.findall(r"\{\{([a-z_][a-z0-9_]*)\}\}", md))
        assert md_vars == set(VARIABLES)


class TestG5Footer:
    def test_footer_three_items_verbatim(self):
        for token in (SEND_REASON, "{{unsubscribe_url}}", "{{privacy_policy_url}}"):
            assert token in SAMPLE

    def test_no_phone_or_email_links(self):
        assert 'href="tel:' not in SAMPLE and 'href="mailto:' not in SAMPLE

    def test_footer_hash_matches_manifest(self):
        import hashlib
        m = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        assert m["footer_sha256"] == hashlib.sha256(footer().encode("utf-8")).hexdigest()


class TestG6Coverage:
    def test_all_component_markers_present(self):
        from tools.verify_gates import COMPONENT_MARKERS
        missing = [k for k, v in COMPONENT_MARKERS.items() if v not in SAMPLE]
        assert missing == [], missing

    def test_image_slot_has_alt(self):
        assert 'alt="{{image_alt}}"' in SAMPLE


class TestG7HeadCompat:
    def test_viewport_and_color_scheme_meta(self):
        assert 'name="viewport"' in SAMPLE and 'name="color-scheme"' in SAMPLE

    def test_dark_mode_rules_and_dark_logo(self):
        assert "prefers-color-scheme: dark" in SAMPLE and "logo-dark" in SAMPLE

    def test_primary_button_table_based_min_height(self):
        h = primary_button("立即报名")
        assert "v:roundrect" in h          # Outlook Word 引擎回退
        assert "mso-padding-alt" in h      # 表格按钮写法
        # 从 sample.html 实际解析主按钮的 padding+line-height，反推可点击区高度
        import re
        m = re.search(r'display:inline-block;padding:(\d+)px (\d+)px;.*?line-height:(\d+)px', SAMPLE)
        assert m, "primary button inline style not found in sample.html"
        height = int(m.group(1)) * 2 + int(m.group(3))
        assert height >= CTA_MIN_HEIGHT, height

    def test_button_height_gate_fails_below_44(self):
        # 负向：把主按钮垂直 padding 改小后，构建期校验必须报 button height 失败
        import re
        doctored = SAMPLE.replace(
            "display:inline-block;padding:14px 34px;", "display:inline-block;padding:8px 34px;", 1)
        report = fb.validate(doctored, SAMPLE_TXT)
        assert any("button height" in e for e in report["errors"]), report["errors"]

    def test_vml_and_mso_conditional(self):
        assert "<!--[if mso]>" in SAMPLE and "PixelsPerInch" in SAMPLE

    def test_eml_is_multipart_alternative_plain_first(self):
        import email as email_mod
        from email import policy
        msg = email_mod.message_from_bytes(
            (ROOT / "samples" / "sample.eml").read_bytes(), policy=policy.default)
        assert msg.get_content_type() == "multipart/alternative"
        parts = [p.get_content_type() for p in msg.iter_parts()]
        assert parts == ["text/plain", "text/html"]  # RFC 2046：plain 在前


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
