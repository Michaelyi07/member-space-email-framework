# -*- coding: utf-8 -*-
"""pop3_server.py — 微型 POP3 服务器（RFC 1939 子集，纯标准库）。

用途：给 Android 模拟器内的真实邮件应用（K-9 Mail）提供收信通道，
让样例邮件（evidence/render_copy/render.eml，multipart/alternative，内容全虚构）
进入真实移动邮件客户端展示。仅 LIST/RETR/UIDL/STAT/TOP/NOOP/QUIT，
单用户（USER=member / PASS=demo，凭据为本机演示用，非密钥）。

用法：python tools/pop3_server.py --port 11110 [--eml evidence/render_copy/render.eml]
"""
from __future__ import annotations

import argparse
import socket
import sys
import threading
from email import policy
from email.parser import BytesParser
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
USER, PASS = "member", "demo"


class PopSession(threading.Thread):
    def __init__(self, conn, msg_bytes: bytes):
        super().__init__(daemon=True)
        self.conn = conn
        self.f = conn.makefile("rb")
        self.w = conn.makefile("wb")
        self.authed = False
        self.msg = msg_bytes

    def send(self, line: str) -> None:
        self.w.write((line + "\r\n").encode("utf-8"))
        self.w.flush()

    def run(self) -> None:
        self.send("+OK POP3 sample server ready")
        while True:
            try:
                raw = self.f.readline()
            except Exception:
                break
            if not raw:
                break
            cmd = raw.decode("utf-8", "ignore").strip()
            upper = cmd.upper()
            try:
                if upper.startswith("USER"):
                    self.authed = False
                    self.send("+OK user accepted")
                elif upper.startswith("PASS") and cmd[4:].strip() == PASS:
                    self.authed = True
                    self.send("+OK locked")
                elif upper == "STAT" and self.authed:
                    self.send(f"+OK 1 {len(self.msg)}")
                elif upper == "LIST" and self.authed:
                    self.send("+OK 1 messages")
                    self.send(f"1 {len(self.msg)}")
                    self.send(".")
                elif upper == "UIDL" and self.authed:
                    self.send("+OK")
                    self.send("1 sample-0001")
                    self.send(".")
                elif upper.startswith("RETR 1") and self.authed:
                    self.send(f"+OK {len(self.msg)} bytes")
                    self.w.write(self.msg)
                    self.w.write(b"\r\n.\r\n")
                    self.w.flush()
                elif upper.startswith("TOP") and self.authed:
                    self.send("+OK")
                    head = self.msg.split(b"\r\n\r\n")[0]
                    self.w.write(head + b"\r\n\r\n.\r\n")
                    self.w.flush()
                elif upper == "NOOP":
                    self.send("+OK")
                elif upper == "QUIT":
                    self.send("+OK bye")
                    break
                else:
                    self.send("-ERR")
            except Exception as e:
                print("session error:", e)
                break
        try:
            self.conn.close()
        except Exception:
            pass
        print("session closed")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=11110)
    ap.add_argument("--eml", default=str(ROOT / "evidence" / "render_copy" / "render.eml"))
    a = ap.parse_args()
    msg_bytes = Path(a.eml).read_bytes()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", a.port))
    srv.listen(4)
    print(f"POP3 serving 1 message ({len(msg_bytes)} bytes) on 0.0.0.0:{a.port} (USER={USER})")
    while True:
        conn, addr = srv.accept()
        PopSession(conn, msg_bytes).start()


if __name__ == "__main__":
    main()
