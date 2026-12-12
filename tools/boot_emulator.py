# -*- coding: utf-8 -*-
"""boot_emulator.py — VT-x 开启后以硬件加速启动模拟器并等待就绪（E 盘 SDK）。

前置：BIOS 已启用 VT-x（python -c "import win32com..." 不可用，直接 PowerShell 查询
Win32_Processor.VirtualizationFirmwareEnabled == True）。

流程：验证 VT → 启动 emulator（默认硬件加速）→ adb wait-for-device →
轮询 sys.boot_completed（硬件加速下 1-5 分钟）。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

SDK = os.environ.get("ANDROID_SDK", "E:/Apps/android-sdk")
AVD = os.environ.get("AVD_NAME", "test2704")


def vt_enabled() -> bool:
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-CimInstance Win32_Processor).VirtualizationFirmwareEnabled"],
        capture_output=True, text=True)
    return r.stdout.strip().lower() == "true"


def main() -> None:
    if not vt_enabled():
        raise SystemExit("ABORT: VT-x 仍未启用（VirtualizationFirmwareEnabled != True），先完成 BIOS 设置")
    print("VT-x: enabled")
    env = {**os.environ, "JAVA_HOME": "E:/Apps/2704-clients/jdk/jdk-17.0.21.1+2"}
    subprocess.Popen(
        [f"{SDK}/emulator/emulator.exe", "-avd", AVD, "-no-window",
         "-gpu", "swiftshader_indirect", "-no-snapshot", "-no-boot-anim",
         "-memory", "2560", "-cores", "4"],
        stdout=open("E:/Apps/2704-clients/emulator-vt.log", "w"),
        stderr=subprocess.STDOUT, env=env)
    adb = f"{SDK}/platform-tools/adb.exe"
    subprocess.run([adb, "wait-for-device"], timeout=600, check=True)
    print("device online")
    for i in range(60):
        r = subprocess.run([adb, "shell", "getprop", "sys.boot_completed"],
                           capture_output=True, text=True)
        b = r.stdout.strip()
        print(f"poll {i}: boot_completed={b}")
        if b == "1":
            print("BOOTED")
            return
        time.sleep(15)
    raise SystemExit("ABORT: boot timeout")


if __name__ == "__main__":
    main()
