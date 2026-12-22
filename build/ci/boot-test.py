#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Smoke-test a CiorbaOS ISO in QEMU (used by .github/workflows/build-iso.yml).

    boot-test.py ISO --mode bios|uefi|uefi-secureboot|uefi-arm64 --out DIR [--timeout SECONDS] [--memory MB]

--memory sets guest RAM (default 4096, the Bors run). The Polonic BIOS run uses 2048.

What it proves, in order:
  1. the firmware finds the bootloader on the ISO (a GRUB menu shows up on screen),
  2. GRUB loads kernel + initrd (we pick the "verbose boot + serial console" entry),
  3. casper mounts the live system and systemd reaches the display manager,
  4. the screen is drawn; on a Polonic ISO (known by its file name) with our look, not the stock XFCE one.
It saves PNG screenshots to DIR so a human can look at what the machine actually showed.
It does NOT prove that the desktop session or the installer work; read the screenshots.

Mode "uefi-arm64" boots the arm64 ISO with qemu-system-aarch64 (machine "virt", AAVMF firmware) on a native
arm64 host (build-iso-arm64.yml); there is no BIOS and no Secure Boot variant on arm64.
Standard library only (the runner needs no extra Python packages).
"""
import argparse
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib

OVMF = "/usr/share/OVMF"
AAVMF = "/usr/share/AAVMF"      # package qemu-efi-aarch64
MODES = ["bios", "uefi", "uefi-secureboot", "uefi-arm64"]
DEFAULT_MEMORY_MB = 4096   # today's value; the Polonic BIOS run passes --memory 2048
# The display manager is GDM (Bors), LightDM or SDDM (Polonic); the graphical target is reached either way.
SUCCESS = re.compile(
    r"Started .*(GNOME Display Manager|gdm|Light Display Manager|lightdm|Simple Desktop Display Manager|sddm)"
    r"|Reached target .*Graphical Interface",
    re.I,
)
# Fatal at once: the machine cannot continue.
TROUBLE = re.compile(r"Kernel panic|emergency mode", re.I)
# Fatal at once: the login manager itself failed, so there is no login screen. Only the login manager units
# match; a failed printing, Bluetooth or VM-tools unit does not.
LOGIN_FAILED = re.compile(
    r"\b(?:gdm3?|lightdm|sddm)\.service: Failed"
    r"|Failed to start .*(?:Display Manager|gdm3?|lightdm|sddm)",
    re.I,
)
# Reported, but only fatal if the display manager never starts: a failed optional unit (printing, Bluetooth,
# a VM-tools mount ...) prints these too and must not fail an otherwise good boot.
WARNING = re.compile(r"Dependency failed for|Failed to mount", re.I)
# After the display manager starts, wait this long for the greeter/desktop to draw. If the last frame is then
# near-black (or not our look), keep re-checking for GRACE_SECONDS before failing. Without KVM there is no such
# limit: emulation can need many minutes to draw the desktop, so only the overall timeout ends the wait.
SETTLE_SECONDS = 25
GRACE_SECONDS = 120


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
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def _menu_bar_pixel(r, g, b):
    # graphical GRUB (gfxterm): light-red highlight (255,85,85); Calamares/desktop reds have a higher green part
    if r >= 220 and 55 <= g <= 125 and 55 <= b <= 125:
        return True
    # plain text-mode GRUB (what Secure Boot ends up with when gfxterm is refused): VGA red (170,0,0)
    return 140 <= r <= 200 and g <= 30 and b <= 30


def grub_menu_visible(w, h, rgb):
    """GRUB's highlighted entry is a long red bar. Look for >= 300 px of it in one row.

    A plain pixel count is not enough: the red Plymouth logo has plenty of similar pixels but is round,
    so it never forms a straight run that long."""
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


def serial_fatal(text):
    """The reason to stop now, or None. Kernel trouble and a failed login manager are both fatal at once.
    A failed optional unit (CUPS, Bluetooth, VM tools) is not: that only goes to WARNING in main()."""
    m = TROUBLE.search(text)
    if m:
        return f"boot trouble in serial log: {m.group(0)}"
    line = next((ln for ln in text.splitlines() if LOGIN_FAILED.search(ln)), None)
    if line is not None:
        return "login manager failed: " + line.strip()[:200]
    return None


def near_black(w, h, rgb, share=0.95, max_level=2):
    """True when (almost) the whole frame is one near-black colour: a black screen, a blank VT.

    Colours are quantised to 8 levels per channel and the frame is sampled on a grid of about 180 rows,
    so this stays fast in pure Python. The dominant colour must cover `share` of the samples and be dark:
    every channel bin <= max_level (<= 23/255). A dark wallpaper (#2B1810 is bin 5) is not near-black, and
    neither is a normal desktop with a bright panel."""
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


def stock_look(w, h, rgb):
    """What on a Polonic desktop is not ours, or None. For frames that are not near-black.

    Our dark look is warm brown everywhere. Stock XFCE has a navy wallpaper with a blue mouse and a light grey
    panel. Bun venit may cover half of the screen, so a small bluish share is already too much."""
    step = max(1, min(w, h) // 180)
    cool = n = 0
    for y in range(0, h, step):
        for x in range(0, w, step):
            i = (y * w + x) * 3
            cool += rgb[i + 2] > rgb[i] + 8
            n += 1
    if cool > 0.15 * n:
        return f"{100 * cool // n} % of the screen is bluish, like the stock wallpaper"
    # the panel: a strip inside the bottom 36 of 800 rows (its icons cover little of it)
    strip = [max(rgb[(y * w + x) * 3:(y * w + x) * 3 + 3])
             for y in range(h - max(1, h * 3 // 100), h - h // 100, step) for x in range(0, w, step)]
    if sorted(strip)[len(strip) // 2] > 128:
        return "the panel is light, like the stock theme"
    return None


def frame_problem(frame, polonic):
    """Why this frame does not prove a good boot, or None."""
    if near_black(*frame):
        return "near-black (no login screen drawn)"
    look = stock_look(*frame) if polonic else None
    return f"not our look: {look}" if look else None


def load_frame(path):
    """(w, h, rgb) of a complete screendump, or None while QEMU is still writing it."""
    if not os.path.exists(path) or os.path.getsize(path) <= 100:
        return None
    try:
        w, h, rgb = read_ppm(path)
    except (ValueError, IndexError):
        return None
    return (w, h, rgb) if w and h and len(rgb) >= w * h * 3 else None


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
        raise RuntimeError("cannot reach the QEMU monitor")

    def cmd(self, text):
        self.sock.sendall(text.encode() + b"\n")
        time.sleep(0.15)
        try:
            self.sock.recv(65536)
        except OSError:
            pass


def qemu_cmd_arm64(iso, tmp, serial, mon, kvm, memory=DEFAULT_MEMORY_MB):
    """qemu-system-aarch64 on the generic "virt" board: UEFI (AAVMF) is the only way to boot."""
    code = f"{AAVMF}/AAVMF_CODE.fd"
    vars_src = f"{AAVMF}/AAVMF_VARS.fd"
    vars_dst = os.path.join(tmp, "vars.fd")
    shutil.copy(vars_src, vars_dst)
    # gic-version=max: GICv3 where available (needed for >8 CPUs and what the firmware expects), both for KVM and TCG.
    # pauth-impdef=on makes the "max" CPU much faster under TCG (no real pointer-authentication hashing).
    machine = "virt,gic-version=max" + (",accel=kvm" if kvm else ",accel=tcg")
    cpu = "host" if kvm else "max,pauth-impdef=on"
    return ["qemu-system-aarch64", "-machine", machine, "-m", str(memory), "-smp", "2", "-cpu", cpu,
            "-display", "none", "-device", "virtio-gpu-pci",
            # the virt board has no PS/2: GRUB and the monitor's sendkey need a USB keyboard
            "-device", "qemu-xhci", "-device", "usb-kbd",
            "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,file={vars_dst}",
            # no IDE/SATA on virt: present the ISO as a SCSI CD-ROM
            "-drive", f"file={iso},if=none,id=cd0,media=cdrom,format=raw,readonly=on",
            "-device", "virtio-scsi-pci,id=scsi0", "-device", "scsi-cd,bus=scsi0.0,drive=cd0,bootindex=0",
            "-serial", f"file:{serial}", "-monitor", f"unix:{mon},server,nowait",
            "-nic", "user,model=virtio-net-pci", "-no-reboot"], kvm


def qemu_cmd(iso, mode, tmp, serial, mon, memory=DEFAULT_MEMORY_MB):
    kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
    if mode == "uefi-arm64":
        return qemu_cmd_arm64(iso, tmp, serial, mon, kvm, memory)
    machine = "q35" + (",accel=kvm" if kvm else ",accel=tcg") + (",smm=on" if mode == "uefi-secureboot" else "")
    cmd = ["qemu-system-x86_64", "-machine", machine, "-m", str(memory), "-smp", "2",
           "-cpu", "host" if kvm else "max", "-display", "none", "-vga", "std",
           "-cdrom", iso, "-boot", "d", "-serial", f"file:{serial}",
           "-monitor", f"unix:{mon},server,nowait", "-nic", "user,model=virtio-net-pci", "-no-reboot"]
    if mode != "bios":
        sb = mode == "uefi-secureboot"
        code = f"{OVMF}/OVMF_CODE_4M{'.ms' if sb else ''}.fd"
        vars_src = f"{OVMF}/OVMF_VARS_4M{'.ms' if sb else ''}.fd"
        vars_dst = os.path.join(tmp, "vars.fd")
        shutil.copy(vars_src, vars_dst)
        cmd += ["-drive", f"if=pflash,format=raw,readonly=on,file={code}",
                "-drive", f"if=pflash,format=raw,file={vars_dst}"]
        if sb:
            cmd += ["-global", "driver=cfi.pflash01,property=secure,value=on"]
    return cmd, kvm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iso")
    ap.add_argument("--mode", choices=MODES, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=int, default=0, help="seconds; default 420 with KVM, 1500 without (2400 for uefi-arm64: TCG is slower there)")
    ap.add_argument("--memory", type=int, default=DEFAULT_MEMORY_MB, metavar="MB",
                    help=f"guest RAM in MB (default {DEFAULT_MEMORY_MB}; the Polonic BIOS run uses 2048)")
    a = ap.parse_args()
    if a.memory < 512:
        ap.error("--memory must be at least 512 MB")
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="ciorba-boot-")
    serial = os.path.join(a.out, f"serial-{a.mode}.log")
    mon = os.path.join(tmp, "mon.sock")
    open(serial, "w").close()

    cmd, kvm = qemu_cmd(a.iso, a.mode, tmp, serial, mon, a.memory)
    polonic = "polonic" in os.path.basename(a.iso)
    timeout = a.timeout or (420 if kvm else (2400 if a.mode == "uefi-arm64" else 1500))
    print(f"[{a.mode}] KVM={'yes' if kvm else 'NO (slow emulation)'} memory={a.memory}MB timeout={timeout}s")
    print("   ", " ".join(cmd))
    qemu = subprocess.Popen(cmd)
    verdict, reason = False, "timeout"
    try:
        m = Monitor(mon)
        m.connect()
        t0 = time.time()
        keys_sent = False
        last_shot = 0
        done_at = None
        problem = None
        warned = None
        while time.time() - t0 < timeout:
            if qemu.poll() is not None:
                reason = f"QEMU exited early with code {qemu.returncode}"
                break
            now = time.time() - t0
            ppm = os.path.join(tmp, "s.ppm")
            m.cmd(f"screendump {ppm}")
            if os.path.exists(ppm) and os.path.getsize(ppm) > 100:
                try:
                    w, h, rgb = read_ppm(ppm)
                except (ValueError, IndexError):
                    w = h = 0
                if w and not keys_sent and grub_menu_visible(w, h, rgb):
                    write_png(os.path.join(a.out, f"{a.mode}-1-grub-menu.png"), w, h, rgb)
                    print(f"[{a.mode}] GRUB menu seen at {now:.0f}s; choosing the serial/verbose entry")
                    for k in ("down", "down", "ret"):
                        m.cmd(f"sendkey {k}")
                        time.sleep(0.4)
                    keys_sent = True
                elif w and now - last_shot >= 45:
                    write_png(os.path.join(a.out, f"{a.mode}-t{int(now):04d}s.png"), w, h, rgb)
                    last_shot = now
            text = open(serial, errors="replace").read()
            fatal = serial_fatal(text)
            if fatal:
                reason = fatal
                break
            if warned is None and WARNING.search(text):
                line = next((ln for ln in text.splitlines() if WARNING.search(ln)), "")
                warned = line.strip()[:200]
                print(f"[{a.mode}] warning in serial log (not fatal): {warned}")
            if SUCCESS.search(text) and done_at is None:
                done_at = now
                print(f"[{a.mode}] display manager reached at {now:.0f}s")
            if done_at is not None and now - done_at >= SETTLE_SECONDS:
                # Only the LAST screendump counts. It is taken at the top of this iteration, so it is current.
                frame = load_frame(ppm)
                grace_over = now - done_at >= SETTLE_SECONDS + GRACE_SECONDS
                if frame is None:
                    # QEMU is still writing it: no decision yet. Give up waiting after the grace window and pass
                    # as before, so a broken screendump alone never turns a good boot into a FAIL.
                    if grace_over:
                        verdict, reason = True, "display manager started (no readable final screenshot)"
                        break
                else:
                    write_png(os.path.join(a.out, f"{a.mode}-9-final.png"), *frame)
                    previous, problem = problem, frame_problem(frame, polonic)
                    if problem is None:
                        verdict, reason = True, f"desktop drawn {now - done_at:.0f}s after the display manager started"
                        break
                    if problem != previous:
                        print(f"[{a.mode}] {now - done_at:.0f}s after the display manager the screen is {problem}; re-checking")
                    if grace_over and kvm:
                        reason = f"{now - done_at:.0f}s after the display manager started the screen is {problem}"
                        break
            time.sleep(1 if not keys_sent else 3)
        else:
            if not keys_sent:
                reason = "GRUB menu never appeared"
            elif done_at is None:
                reason = "no display manager within the time limit"
            else:
                reason = f"time limit reached, the screen is {problem or 'unreadable'}"
            if warned:
                reason += f" (serial log warned: {warned})"
    finally:
        qemu.terminate()
        try:
            qemu.wait(10)
        except subprocess.TimeoutExpired:
            qemu.kill()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"[{a.mode}] {'PASS' if verdict else 'FAIL'}: {reason}")
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main())
