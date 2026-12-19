#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Patch Ubuntu 24.04 Calamares bootloader/main.py when /dev/disk/by-id is missing.

Ubuntu's debian/patches/grub-debconf-config.patch adds get_disk_id(), which calls
os.listdir("/dev/disk/by-id") unconditionally right after grub-install succeeds.
In environments without /dev/disk/by-id (e.g. VirtualBox on arm64), that raises
FileNotFoundError and aborts bootloader/main.py before installing the EFI fallback
and running grub-mkconfig.
"""
import glob
from pathlib import Path
import py_compile
import sys

OLD = """    device_path = os.path.realpath(device_name)

    for entry in os.listdir(by_id_path):"""

NEW = """    if not device_name or not os.path.isdir(by_id_path):
        return None

    device_path = os.path.realpath(device_name)

    for entry in os.listdir(by_id_path):"""


def patch_file(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if "def get_disk_id(" not in text:
        return "skipped (get_disk_id not present)"
    if "if not device_name or not os.path.isdir(by_id_path):" in text:
        return "already patched"
    if text.count(OLD) != 1:
        raise RuntimeError(f"{path}: expected exactly one get_disk_id anchor, found {text.count(OLD)}")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    py_compile.compile(str(path), doraise=True)
    return "patched"


def main(argv: list[str]) -> int:
    targets = argv[1:] or sorted(glob.glob("/usr/lib/*/calamares/modules/bootloader/main.py"))
    if not targets:
        print("ERROR: no Calamares bootloader/main.py found", file=sys.stderr)
        return 1
    for target in targets:
        path = Path(target)
        status = patch_file(path)
        print(f"patch-calamares-bootloader: {path}: {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
