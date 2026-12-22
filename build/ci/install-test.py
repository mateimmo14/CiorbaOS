#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Automated two-phase QEMU install and bootability harness for CiorbaOS.

Phase 1 creates a 16 GiB qcow2 disk and boots the CiorbaOS ISO with the virtio
disk attached, capturing the serial console log and PNG screenshots.
Phase 2 removes the ISO completely and boots strictly from the qcow2 disk to
verify installed UEFI bootability.

Use --dry-run to inspect the full plan and QEMU command lines without running
or requiring QEMU. Standard library only.
"""
import argparse
import os
import re
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib

OVMF_DIR = "/usr/share/OVMF"
AAVMF_DIR = "/usr/share/AAVMF"
DISK_SIZE = "16G"

# The display manager is GDM (Bors), LightDM or SDDM (Polonic); the graphical target is reached either way.
SUCCESS = re.compile(
    r"Started .*(GNOME Display Manager|gdm|Light Display Manager|lightdm|Simple Desktop Display Manager|sddm)"
    r"|Reached target .*Graphical Interface",
    re.I,
)
TROUBLE = re.compile(r"Kernel panic|emergency mode", re.I)
# Fatal at once: the login manager itself failed (only the login manager units; optional units do not match).
LOGIN_FAILED = re.compile(
    r"\b(?:gdm3?|lightdm|sddm)\.service: Failed"
    r"|Failed to start .*(?:Display Manager|gdm3?|lightdm|sddm)",
    re.I,
)
WARNING = re.compile(r"Dependency failed for|Failed to mount", re.I)
# Same policy as boot-test.py: check only the last frame, after a settle time, with a retry window.
SETTLE_SECONDS = 25
BLACK_GRACE_SECONDS = 120


def read_ppm(path):
    with open(path, "rb") as f:
        data = f.read()
    tokens, pos = [], 0
    while len(tokens) < 4:
        while data[pos:pos + 1].isspace():
            pos += 1
        if data[pos:pos + 1] == b"#":
            pos = data.index(b"\n", pos) + 1
            continue
        start = pos
        while not data[pos:pos + 1].isspace():
            pos += 1
        tokens.append(data[start:pos])
    pos += 1
    w, h = int(tokens[1]), int(tokens[2])
    return w, h, data[pos:pos + w * h * 3]


def write_png(path, w, h, rgb):
    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))

    def chunk(tag, body):
        c = struct.pack(">I", len(body)) + tag + body
        return c + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    with open(path, "wb") as f:
        f.write(
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6))
            + chunk(b"IEND", b"")
        )


def near_black(w, h, rgb, share=0.95, max_level=2):
    """True when (almost) the whole frame is one dark colour (quantised 8 levels per channel, grid sampled).
    Same rule as boot-test.py: a dark wallpaper or a normal desktop is not near-black."""
    if w <= 0 or h <= 0 or len(rgb) < w * h * 3:
        return False
    step = max(1, min(w, h) // 180)
    counts, n = {}, 0
    for y in range(0, h, step):
        base = y * w * 3
        for x in range(0, w * 3, step * 3):
            i = base + x
            key = (rgb[i] >> 3, rgb[i + 1] >> 3, rgb[i + 2] >> 3)
            counts[key] = counts.get(key, 0) + 1
            n += 1
    if not n:
        return False
    key, top = max(counts.items(), key=lambda kv: kv[1])
    return top >= share * n and max(key) <= max_level


def load_frame(path):
    """(w, h, rgb) of a complete screendump, or None while QEMU is still writing it."""
    if not os.path.exists(path) or os.path.getsize(path) <= 100:
        return None
    try:
        w, h, rgb = read_ppm(path)
    except (ValueError, IndexError):
        return None
    return (w, h, rgb) if w and h and len(rgb) >= w * h * 3 else None


def _menu_bar_pixel(r, g, b):
    if r >= 220 and 55 <= g <= 125 and 55 <= b <= 125:
        return True
    return 140 <= r <= 200 and g <= 30 and b <= 30


def grub_menu_visible(w, h, rgb):
    need = 300
    for y in range(0, h, 2):
        run = 0
        base = y * w * 3
        for x in range(w):
            i = base + x * 3
            if _menu_bar_pixel(rgb[i], rgb[i + 1], rgb[i + 2]):
                run += 1
                if run >= need:
                    return True
            else:
                run = 0
    return False


class Monitor:
    def __init__(self, path):
        self.path = path
        self.sock = None

    def connect(self, tries=50):
        for _ in range(tries):
            try:
                s = socket.socket(socket.AF_UNIX)
                s.connect(self.path)
                s.settimeout(2)
                self.sock = s
                try:
                    s.recv(4096)
                except OSError:
                    pass
                return
            except OSError:
                time.sleep(0.2)
        raise RuntimeError("Cannot connect to QEMU monitor socket")

    def cmd(self, text):
        self.sock.sendall(text.encode() + b"\n")
        time.sleep(0.15)
        try:
            self.sock.recv(65536)
        except OSError:
            pass

    def close(self):
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None


def firmware_paths(arch):
    if arch == "arm64":
        return f"{AAVMF_DIR}/AAVMF_CODE.fd", f"{AAVMF_DIR}/AAVMF_VARS.fd"
    return f"{OVMF_DIR}/OVMF_CODE_4M.fd", f"{OVMF_DIR}/OVMF_VARS_4M.fd"


def disk_create_cmd(disk):
    return ["qemu-img", "create", "-f", "qcow2", disk, DISK_SIZE]


def build_qemu_cmd(arch, disk, vars_fd, serial, mon, kvm, iso=None):
    code_fd, _ = firmware_paths(arch)
    if arch == "arm64":
        machine = "virt,gic-version=max" + (",accel=kvm" if kvm else ",accel=tcg")
        cpu = "host" if kvm else "max,pauth-impdef=on"
        cmd = [
            "qemu-system-aarch64",
            "-machine", machine,
            "-m", "4096",
            "-smp", "2",
            "-cpu", cpu,
            "-display", "none",
            "-device", "virtio-gpu-pci",
            "-device", "qemu-xhci",
            "-device", "usb-kbd",
            "-drive", f"if=pflash,format=raw,readonly=on,file={code_fd}",
            "-drive", f"if=pflash,format=raw,file={vars_fd}",
        ]
        if iso is not None:
            cmd += [
                "-drive", f"file={iso},if=none,id=cd0,media=cdrom,format=raw,readonly=on",
                "-device", "virtio-scsi-pci,id=scsi0",
                "-device", "scsi-cd,bus=scsi0.0,drive=cd0,bootindex=0",
            ]
        disk_bootindex = 1 if iso is not None else 0
        cmd += [
            "-drive", f"file={disk},if=none,id=hd0,format=qcow2",
            "-device", f"virtio-blk-pci,drive=hd0,bootindex={disk_bootindex}",
            "-serial", f"file:{serial}",
            "-monitor", f"unix:{mon},server,nowait",
            "-nic", "user,model=virtio-net-pci",
            "-no-reboot",
        ]
        return cmd

    machine = "q35" + (",accel=kvm" if kvm else ",accel=tcg")
    cpu = "host" if kvm else "max"
    cmd = [
        "qemu-system-x86_64",
        "-machine", machine,
        "-m", "4096",
        "-smp", "2",
        "-cpu", cpu,
        "-display", "none",
        "-vga", "std",
        "-drive", f"if=pflash,format=raw,readonly=on,file={code_fd}",
        "-drive", f"if=pflash,format=raw,file={vars_fd}",
    ]
    if iso is not None:
        cmd += [
            "-drive", f"file={iso},if=none,id=cd0,media=cdrom,format=raw,readonly=on",
            "-device", "ide-cd,drive=cd0,bootindex=0",
        ]
    disk_bootindex = 1 if iso is not None else 0
    cmd += [
        "-drive", f"file={disk},if=none,id=hd0,format=qcow2",
        "-device", f"virtio-blk-pci,drive=hd0,bootindex={disk_bootindex}",
        "-serial", f"file:{serial}",
        "-monitor", f"unix:{mon},server,nowait",
        "-nic", "user,model=virtio-net-pci",
        "-no-reboot",
    ]
    return cmd


def run_phase(phase_name, cmd, serial, mon_path, out_dir, tmp_dir, timeout, select_serial_grub=True):
    open(serial, "w").close()
    print(f"[{phase_name}] Starting QEMU (timeout={timeout}s)")
    print(f"[{phase_name}] Command: {shlex.join(cmd)}")
    qemu = subprocess.Popen(cmd)
    verdict, reason = False, "timeout"
    m = Monitor(mon_path)
    try:
        m.connect()
        t0 = time.time()
        keys_sent = not select_serial_grub
        last_shot = 0.0
        done_at = None
        black_since = None
        warned = None
        ppm = os.path.join(tmp_dir, f"{phase_name}.ppm")
        while time.time() - t0 < timeout:
            if qemu.poll() is not None:
                reason = f"QEMU exited early with code {qemu.returncode}"
                break
            now = time.time() - t0
            m.cmd(f"screendump {ppm}")
            if os.path.exists(ppm) and os.path.getsize(ppm) > 100:
                try:
                    w, h, rgb = read_ppm(ppm)
                except (ValueError, IndexError):
                    w = h = 0
                if w and not keys_sent and grub_menu_visible(w, h, rgb):
                    write_png(os.path.join(out_dir, f"{phase_name}-1-grub-menu.png"), w, h, rgb)
                    print(f"[{phase_name}] GRUB menu detected at {now:.0f}s; selecting verbose/serial entry")
                    for key in ("down", "down", "ret"):
                        m.cmd(f"sendkey {key}")
                        time.sleep(0.4)
                    keys_sent = True
                elif w and now - last_shot >= 45:
                    write_png(os.path.join(out_dir, f"{phase_name}-t{int(now):04d}s.png"), w, h, rgb)
                    last_shot = now
            text = open(serial, errors="replace").read()
            trouble_match = TROUBLE.search(text)
            if trouble_match:
                reason = f"boot trouble in serial log: {trouble_match.group(0)}"
                break
            if LOGIN_FAILED.search(text):
                line = next((ln for ln in text.splitlines() if LOGIN_FAILED.search(ln)), "")
                reason = f"login manager failed: {line.strip()[:200]}"
                break
            if warned is None and WARNING.search(text):
                line = next((ln for ln in text.splitlines() if WARNING.search(ln)), "")
                warned = line.strip()[:200]
                print(f"[{phase_name}] warning in serial log (non-fatal): {warned}")
            if SUCCESS.search(text) and done_at is None:
                done_at = now
                print(f"[{phase_name}] display manager reached at {now:.0f}s")
            if done_at is not None and now - done_at >= SETTLE_SECONDS:
                # Only the last screendump counts (taken at the top of this iteration).
                frame = load_frame(ppm)
                if frame is None:
                    if now - done_at >= SETTLE_SECONDS + BLACK_GRACE_SECONDS:
                        verdict, reason = True, "display manager started (no readable final screenshot)"
                        break
                elif not near_black(*frame):
                    write_png(os.path.join(out_dir, f"{phase_name}-9-final.png"), *frame)
                    verdict, reason = True, "display manager started"
                    break
                else:
                    if black_since is None:
                        black_since = now
                        print(f"[{phase_name}] final frame is near-black {now - done_at:.0f}s after the display manager; re-checking")
                    if now - done_at >= SETTLE_SECONDS + BLACK_GRACE_SECONDS:
                        write_png(os.path.join(out_dir, f"{phase_name}-9-final.png"), *frame)
                        reason = (f"final screenshot is near-black {now - done_at:.0f}s after the display manager "
                                  "started (no login screen drawn)")
                        break
            time.sleep(1 if not keys_sent else 3)
        else:
            if select_serial_grub and not keys_sent:
                reason = "GRUB menu never appeared"
            else:
                reason = "no display manager within the time limit"
            if black_since is not None:
                reason += " (last frame was near-black)"
            if warned:
                reason += f" (serial log warned: {warned})"
    finally:
        m.close()
        qemu.terminate()
        try:
            qemu.wait(10)
        except subprocess.TimeoutExpired:
            qemu.kill()
            qemu.wait(5)
    print(f"[{phase_name}] {'PASS' if verdict else 'FAIL'}: {reason}")
    return verdict, reason


def print_dry_run_plan(args, kvm, timeout, disk_cmd, phase1_cmd, phase2_cmd, vars_fd):
    print("CiorbaOS Install Test Plan (dry-run)")
    print(f"  Architecture : {args.arch}")
    print(f"  ISO          : {args.iso}")
    print(f"  Disk (16 GiB): {args.disk}")
    print(f"  Output dir   : {args.out}")
    print(f"  KVM          : {'yes' if kvm else 'no (TCG emulation)'}")
    print(f"  Timeout/phase: {timeout}s")
    print(f"  UEFI NVRAM   : {vars_fd}")
    print()
    print("[Step 0] Create 16 GiB qcow2 disk:")
    print(f"  {shlex.join(disk_cmd)}")
    print()
    print("[Phase 1] Boot ISO + attached virtio qcow2 disk (capture serial log + screenshots):")
    print(f"  {shlex.join(phase1_cmd)}")
    print()
    print("[Phase 2] Boot strictly from installed qcow2 disk (NO ISO attached):")
    print(f"  {shlex.join(phase2_cmd)}")


def parse_args(argv=None):
    ap = argparse.ArgumentParser(
        description="Automated two-phase QEMU install and disk-boot harness for CiorbaOS."
    )
    ap.add_argument("--iso", required=True, help="Path to the CiorbaOS ISO image")
    ap.add_argument("--disk", required=True, help="Path to the 16 GiB qcow2 disk image to create and test")
    ap.add_argument("--arch", choices=("amd64", "arm64"), default="amd64", help="Target architecture (default: amd64)")
    ap.add_argument("--out", default="install-test-out", help="Directory for serial logs and PNG screenshots")
    ap.add_argument(
        "--timeout",
        type=int,
        default=0,
        help="Per-phase timeout in seconds (default: 420 with KVM, 1500 amd64 TCG, 2400 arm64 TCG)",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the disk creation and Phase 1 / Phase 2 QEMU commands without requiring QEMU",
    )
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
    timeout = args.timeout or (420 if kvm else (2400 if args.arch == "arm64" else 1500))

    disk_cmd = disk_create_cmd(args.disk)

    if args.dry_run:
        preview_tmp = os.path.join(tempfile.gettempdir(), "ciorba-install-test-dryrun")
        vars_fd = os.path.join(preview_tmp, "vars.fd")
        phase1_serial = os.path.join(args.out, "phase1-serial.log")
        phase2_serial = os.path.join(args.out, "phase2-serial.log")
        phase1_mon = os.path.join(preview_tmp, "phase1-mon.sock")
        phase2_mon = os.path.join(preview_tmp, "phase2-mon.sock")
        phase1_cmd = build_qemu_cmd(args.arch, args.disk, vars_fd, phase1_serial, phase1_mon, kvm, iso=args.iso)
        phase2_cmd = build_qemu_cmd(args.arch, args.disk, vars_fd, phase2_serial, phase2_mon, kvm, iso=None)
        print_dry_run_plan(args, kvm, timeout, disk_cmd, phase1_cmd, phase2_cmd, vars_fd)
        return 0

    qemu_bin = "qemu-system-aarch64" if args.arch == "arm64" else "qemu-system-x86_64"
    for tool in ("qemu-img", qemu_bin):
        if shutil.which(tool) is None:
            print(f"ERROR: Required tool not found on PATH: {tool}", file=sys.stderr)
            return 2

    if not os.path.isfile(args.iso):
        print(f"ERROR: ISO file not found: {args.iso}", file=sys.stderr)
        return 2

    code_fd, vars_src = firmware_paths(args.arch)
    for fw in (code_fd, vars_src):
        if not os.path.isfile(fw):
            print(f"ERROR: Required UEFI firmware file not found: {fw}", file=sys.stderr)
            return 2

    os.makedirs(args.out, exist_ok=True)
    disk_dir = os.path.dirname(os.path.abspath(args.disk))
    if disk_dir:
        os.makedirs(disk_dir, exist_ok=True)

    print(f"[setup] Creating 16 GiB qcow2 disk at {args.disk}")
    print(f"[setup] Command: {shlex.join(disk_cmd)}")
    res = subprocess.run(disk_cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"ERROR: qemu-img create failed (exit {res.returncode}): {res.stderr.strip()}", file=sys.stderr)
        return 2

    tmp_dir = tempfile.mkdtemp(prefix="ciorba-install-")
    try:
        vars_fd = os.path.join(tmp_dir, "vars.fd")
        shutil.copyfile(vars_src, vars_fd)

        phase1_serial = os.path.join(args.out, "phase1-serial.log")
        phase1_mon = os.path.join(tmp_dir, "phase1-mon.sock")
        phase1_cmd = build_qemu_cmd(args.arch, args.disk, vars_fd, phase1_serial, phase1_mon, kvm, iso=args.iso)
        p1_ok, p1_reason = run_phase(
            "phase1",
            phase1_cmd,
            phase1_serial,
            phase1_mon,
            args.out,
            tmp_dir,
            timeout,
            select_serial_grub=True,
        )
        if not p1_ok:
            print(f"[summary] FAIL in Phase 1 (ISO + virtio disk boot): {p1_reason}", file=sys.stderr)
            return 1

        phase2_serial = os.path.join(args.out, "phase2-serial.log")
        phase2_mon = os.path.join(tmp_dir, "phase2-mon.sock")
        phase2_cmd = build_qemu_cmd(args.arch, args.disk, vars_fd, phase2_serial, phase2_mon, kvm, iso=None)
        p2_ok, p2_reason = run_phase(
            "phase2",
            phase2_cmd,
            phase2_serial,
            phase2_mon,
            args.out,
            tmp_dir,
            timeout,
            select_serial_grub=False,
        )
        if not p2_ok:
            print(f"[summary] FAIL in Phase 2 (installed qcow2 disk boot, no ISO): {p2_reason}", file=sys.stderr)
            return 1

        print("[summary] PASS: Phase 1 (ISO + disk) and Phase 2 (disk-only boot) succeeded")
        return 0
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
