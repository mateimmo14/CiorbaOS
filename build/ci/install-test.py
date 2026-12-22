#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Install CiorbaOS from a live ISO onto an empty virtual disk, then boot that disk and check it
(used by .github/workflows/install-test.yml, amd64 only: the arm64 runners have no KVM).

    install-test.py --iso ISO --scenario NAME --out DIR [--patch-live] [--dry-run]

Phase 1 boots the ISO, starts "Instalează CiorbaOS" and goes through the real Calamares pages with keyboard and
mouse, presses the install button, waits for the job sequence, and restarts from the last page.
Phase 2 boots the disk alone, with nothing changed on it. On a text console it logs in as the new user and starts a
serial login (`systemctl start serial-getty@ttyS0`); build/ci/install-check.sh then checks the system from there.
Then somebody logs in (automatically, or by typing the password at the login screen) and the desktop is checked.
A unit that failed at any time since the start is a FAIL, also when it runs again by now.
Phase 3, in one scenario per edition: restart the installed system `restarts` times and look for failed units each time,
because some faults come and go.

DIR gets a PNG of every page and login step, the serial logs, Calamares' session.log, the whole journal of every start
of the installed system (journal-0.txt is the first) and report.txt.
Left out: a disk that already has another system, manual partitioning, encryption, Wi-Fi, real hardware.
--patch-live copies the installer files of this checkout (LIVE_FILES, the .ts files, the QML modules of packages.list)
over those of the ISO, to test a fix in them without a new ISO. It needs lrelease. Standard library only.
"""
import argparse
import base64
import gzip
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OVERLAY = os.path.join(HERE, "..", "..", "overlay")
BUILD = os.path.join(HERE, "..")
LIVE_FILES = ["etc/calamares/modules/welcome.conf", "etc/calamares/modules/users.conf",
              "usr/lib/ciorba/calamares-modules/ciorbaapps/main.py", "usr/bin/ciorba-installer",
              "usr/share/ciorba/translations/ro/calamares-python.json",
              "usr/share/calamares/branding/ciorba/stylesheet.qss"]


def _load_boot_test():
    spec = importlib.util.spec_from_file_location("boot_test", os.path.join(HERE, "boot-test.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bt = _load_boot_test()

# edition: the ISO; add: tick the other desktop; app: tick Gufw; memory: of all phases, in MB;
# restarts: how often the installed system starts again after the checks (none if missing).
SCENARIOS = {
    "bors": dict(edition="bors", add=False, app=False, autologin=True, mode="uefi", memory=4096, restarts=5),
    "polonic": dict(edition="polonic", add=False, app=False, autologin=False, mode="bios", memory=2048),
    "bors-polonic": dict(edition="bors", add=True, app=True, autologin=False, mode="uefi", memory=4096),
    "polonic-bors": dict(edition="polonic", add=True, app=False, autologin=True, mode="bios", memory=4096),
    "polonic-autologin": dict(edition="polonic", add=False, app=False, autologin=True, mode="uefi", memory=2048,
                              restarts=5),
}
WIDTH, HEIGHT = 1920, 1080
LIVE_USER = "ciorba"
USER = "ana"
# Only characters on the same key in the US and Romanian layouts ([ ] ; ' \ ` are letters on the latter).
PASSWORD = "ciorba-cu-perisoare-24"
KEYS = {" ": "spc", "-": "minus", ".": "dot", "/": "slash", ",": "comma", "=": "equal", "@": "shift-2"}
CREAM = (255, 244, 222)   # background of the installer pages (stylesheet.qss)


def key_for(ch):
    if ch in KEYS:
        return KEYS[ch]
    if re.fullmatch(r"[a-z0-9]", ch):
        return ch
    if re.fullmatch(r"[A-Z]", ch):
        return "shift-" + ch.lower()
    raise ValueError(f"not safe to type on every layout: {ch!r}")


def pixel(frame, x, y):
    i = (y * frame[0] + x) * 3
    return tuple(frame[2][i:i + 3])


def close_to(a, b, tolerance=6):
    return all(abs(p - q) <= tolerance for p, q in zip(a, b))


def changed(a, b, step=6, tolerance=12):
    """Share of sampled pixels that differ between two frames (1.0 if the sizes differ)."""
    if a[:2] != b[:2]:
        return 1.0
    w, h, x, y = a[0], a[1], a[2], b[2]
    different = total = 0
    for row in range(0, h, step):
        for i in range(row * w * 3, (row + 1) * w * 3, step * 3):
            total += 1
            different += any(abs(x[i + c] - y[i + c]) > tolerance for c in range(3))
    return different / total


def page(frame):
    """(left, top, bottom) of the installer's page, found by its cream left margin. The window is centred, but its
    frame has another size on each desktop, and the summary makes the window higher."""
    run = 0
    for y in range(frame[1]):
        if close_to(pixel(frame, 645, y), CREAM):
            run += 1
            continue
        if run >= 500:
            break
        run = 0
    else:
        raise RuntimeError("no installer page on the screen")
    left = 645
    while close_to(pixel(frame, left - 1, y - 10), CREAM):
        left -= 1
    return left, y - run, y


def autologin_box(frame, left, top):
    """The y of the check box for automatic login. ISOs before 2.0 final have "Require strong passwords." above it."""
    for offset in (356, 329):
        if close_to(pixel(frame, left + 16, top + offset), (255, 255, 255), 2):
            return top + offset
    raise RuntimeError("no empty check box for automatic login on the users page")


def qemu_cmd(iso, scenario, tmp, disk, log):
    """boot-test's machine with the disk, a full HD screen, a tablet and a serial console we can type on.
    Without iso: the disk alone, with the firmware settings the installer left behind."""
    stored = os.path.join(tmp, "vars.fd")
    kept = None
    if not iso and os.path.exists(stored):
        kept = stored + ".installed"
        shutil.copy(stored, kept)
    cmd, kvm = bt.qemu_cmd(iso or "", scenario["mode"], tmp, log, os.path.join(tmp, "mon.sock"), scenario["memory"])
    if kept:
        os.replace(kept, stored)
    cmd[cmd.index("-smp") + 1] = "4"
    i = cmd.index("-vga")
    cmd[i:i + 2] = ["-vga", "none", "-device", f"VGA,edid=on,xres={WIDTH},yres={HEIGHT},vgamem_mb=64",
                    "-device", "qemu-xhci", "-device", "usb-tablet"]
    i = cmd.index("-serial")
    cmd[i:i + 2] = ["-chardev", f"socket,id=console,path={tmp}/serial.sock,server=on,wait=off,logfile={log}",
                    "-serial", "chardev:console"]
    i = cmd.index("-cdrom")
    if not iso:
        del cmd[i:i + 4]   # and "-boot d"
    cmd += ["-qmp", f"unix:{tmp}/qmp.sock,server=on,wait=off",
            "-drive", f"file={disk},if=none,id=disk0,format=qcow2,cache=unsafe", "-device", "virtio-blk-pci,drive=disk0"]
    return cmd, kvm


class Serial:
    """A root shell on the serial console."""

    def __init__(self, path):
        self.sock = socket.socket(socket.AF_UNIX)
        for _ in range(50):
            try:
                self.sock.connect(path)
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise RuntimeError("cannot reach the serial console")
        self.text, self.count = "", 0
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        while True:
            try:
                data = self.sock.recv(65536)
            except OSError:
                return
            if not data:
                return
            self.text += data.decode("utf-8", "replace")

    def send(self, text):
        self.sock.sendall(text.encode())

    def wait(self, pattern, start, timeout):
        end = time.time() + timeout
        while time.time() < end:
            found = re.search(pattern, self.text[start:], re.S)
            if found:
                return found
            time.sleep(0.3)
        return None

    def login(self, user, password, timeout=120):
        """Whatever the console shows (a login prompt, a shell, or nothing yet), end up in a quiet root shell."""
        end, root = time.time() + timeout, False
        while time.time() < end:
            start = len(self.text)
            self.send("\n")
            time.sleep(3)
            tail = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07", "", self.text[start:]).rstrip()
            if re.search(r"(login|autentificare \S+):$", tail):   # the second is the Romanian repeat after a mistake
                start = len(self.text)
                self.send(user + "\n")
                asked = self.wait(r"(Password|Parola): ?$|[$#] $", start, 20)
                if asked and asked[1]:
                    self.send(password + "\n")
                time.sleep(4)
            elif tail.endswith("#"):
                root = True
                break
            elif tail.endswith("$"):
                start = len(self.text)
                self.send("sudo -k; LC_ALL=C sudo -p 'sudo-pw:' bash --norc\n")
                if self.wait(r"[\r\n]sudo-pw:", start, 6):
                    self.send(password + "\n")
                time.sleep(3)
        if not root:
            raise RuntimeError("no root shell on the serial console: " + repr(self.text[-300:]))
        self.send("bind 'set enable-bracketed-paste off'; dmesg -n 1; stty -echo cols 400; PS1=; PS2=\n")
        time.sleep(2)

    def run(self, command, timeout=60):
        """(exit code, output) of one command."""
        self.count += 1
        start = len(self.text)
        # Without /dev/null, apt or dpkg could swallow the line with the marker.
        self.send(f"{{ {command}\n}} </dev/null; echo \"<$?:{self.count}>\"\n")
        found = self.wait(rf"^(.*?)<(\d+):{self.count}>", start, timeout)
        if not found:
            raise RuntimeError(f"no answer on the serial console within {timeout}s: {command[:80]}")
        return int(found[2]), found[1].replace("\r", "").strip()

    def put(self, data, path):
        """Write a file, without needing the network of the guest."""
        lines = base64.encodebytes(data).decode().splitlines()
        self.run(f": > {path}.b64")
        for i in range(0, len(lines), 30):
            self.run(f"cat >> {path}.b64 <<'END'\n" + "\n".join(lines[i:i + 30]) + "\nEND")
        self.run(f"base64 -d {path}.b64 > {path}; rm {path}.b64")
        if hashlib.sha256(data).hexdigest() not in self.run(f"sha256sum {path}")[1]:
            raise RuntimeError(f"{path} arrived damaged")


class Guest:
    def __init__(self, cmd, tmp, out):
        self.tmp, self.out = tmp, out
        self.proc = subprocess.Popen(cmd)
        try:
            self.mon = bt.Monitor(os.path.join(tmp, "mon.sock"))
            self.mon.connect()
            self.serial = Serial(os.path.join(tmp, "serial.sock"))
            self.qmp = socket.socket(socket.AF_UNIX)
            self.qmp.connect(os.path.join(tmp, "qmp.sock"))
            self.qmp.settimeout(10)
            self.answers = self.qmp.makefile("rb")
            self.answers.readline()
            self.ask("qmp_capabilities")
        except Exception:
            self.stop()
            raise

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            self.proc.kill()

    def ask(self, command, **arguments):
        self.qmp.sendall(json.dumps({"execute": command, "arguments": arguments}).encode() + b"\n")
        while True:
            answer = json.loads(self.answers.readline() or '{"error": "closed"}')
            if "error" in answer:
                raise RuntimeError(f"QMP {command}: {answer['error']}")
            if "return" in answer:
                return

    def move(self, x, y):
        self.ask("input-send-event", events=[
            {"type": "abs", "data": {"axis": axis, "value": round(pos * 32767 / (size - 1))}}
            for axis, pos, size in (("x", x, WIDTH), ("y", y, HEIGHT))])

    def click(self, x, y):
        self.move(x, y)
        time.sleep(0.4)
        for down in (True, False):
            self.ask("input-send-event", events=[{"type": "btn", "data": {"down": down, "button": "left"}}])
            time.sleep(0.15)
        time.sleep(1.5)   # a slow page takes the focus late, and the first letters would go elsewhere

    def park(self):
        self.move(WIDTH - 2, HEIGHT // 2)

    def key(self, name, pause=0.3):
        self.mon.cmd(f"sendkey {name}")
        time.sleep(pause)

    def type(self, text):
        for ch in text:
            self.key(key_for(ch), 0.08)
        time.sleep(0.5)

    def frame(self):
        ppm = os.path.join(self.tmp, "frame.ppm")
        if os.path.exists(ppm):
            os.remove(ppm)
        self.mon.cmd(f"screendump {ppm}")
        for _ in range(50):
            frame = bt.load_frame(ppm)
            if frame:
                return frame
            if self.proc.poll() is not None:
                raise RuntimeError(f"QEMU exited with code {self.proc.returncode}")
            time.sleep(0.2)
        raise RuntimeError("no screendump from QEMU")

    def shot(self, name, frame=None):
        frame = frame or self.frame()
        bt.write_png(os.path.join(self.out, name + ".png"), *frame)
        print(f"    saved {name}.png")
        return frame

    def settle(self, timeout=60, quiet=3):
        """The frame once `quiet` comparisons in a row show (almost) no change, or at the timeout."""
        end, last, calm = time.time() + timeout, self.frame(), 0
        while time.time() < end and calm < quiet:
            time.sleep(2)
            now = self.frame()
            calm = calm + 1 if changed(last, now) <= 0.003 and not bt.near_black(*now) else 0
            last = now
        return last

    def wait_change(self, before, minimum, timeout):
        end = time.time() + timeout
        while time.time() < end:
            time.sleep(2)
            if changed(before, self.frame()) >= minimum:
                return
        raise RuntimeError(f"nothing changed on the screen within {timeout}s")


def boot_live(g):
    """Start the first entry of the boot menu, like everybody, and wait for the live desktop."""
    chosen, end = False, time.time() + 600
    while time.time() < end:
        if not chosen and bt.grub_menu_visible(*g.frame()):
            g.key("ret")
            chosen = True
            time.sleep(100)
        if chosen:
            # This works once the desktop is there; the console answers a moment later.
            for key in ("shift", "alt", "ctrl"):   # one pressed while the desktop took over may have got stuck
                g.key(key)
            g.key("alt-f2", 2.5)
            g.type("sudo systemctl start serial-getty@ttyS0")
            g.shot("00-command")
            g.key("ret", 5)
            if "login:" in g.serial.text:
                g.park()
                g.shot("00-live-desktop", g.settle(120, quiet=5))
                return
            g.key("esc")
            time.sleep(15)
        time.sleep(1)
    raise RuntimeError("the live desktop did not start" if chosen else "no GRUB menu")


def patch_live(serial):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as tar:
        for name in LIVE_FILES:
            tar.add(os.path.join(OVERLAY, name), name)
        for name in ("calamares", "kb"):
            with tempfile.NamedTemporaryFile(suffix=".qm") as qm:
                subprocess.run(["/usr/lib/qt5/bin/lrelease", "-silent", f"{BUILD}/installer/{name}_ro.ts", "-qm", qm.name],
                               check=True)
                os.chmod(qm.name, 0o644)
                tar.add(qm.name, f"usr/share/calamares/lang/{name}_ro.qm")
    serial.put(data.getvalue(), "/tmp/live.tgz")
    with open(f"{BUILD}/packages.list", encoding="utf-8") as f:
        qml = " ".join(re.findall(r"^qml-module-\S+", f.read(), re.M))
    with open(f"{BUILD}/chroot/setup.sh", encoding="utf-8") as f:
        casper = re.search(r"^sed .* /sbin/casper-stop$", f.read(), re.M)[0]
    # apt also runs rebrand.sh, which merges the translations
    code, text = serial.run("tar -xzf /tmp/live.tgz -C / --no-same-owner && rm /tmp/live.tgz && " + casper +
                            f" && apt-get -q update >/tmp/apt.log 2>&1 && DEBIAN_FRONTEND=noninteractive apt-get -q -y "
                            f"install --no-install-recommends {qml} >>/tmp/apt.log 2>&1 || (tail -5 /tmp/apt.log; false)", 400)
    if code:
        raise RuntimeError("could not patch the live system: " + text)


def install(g, scenario, patch):
    """Return the lines for the report."""
    lines = ["OK installed"]
    boot_live(g)
    g.serial.login(LIVE_USER, "")
    if patch:
        patch_live(g.serial)
    g.serial.run("pkill -f /usr/bin/ciorba-welcome")
    before = g.settle(20)
    g.key("alt-f2", 2.5)
    g.type("ciorba-installer")
    g.key("ret", 1)
    g.park()
    g.wait_change(before, 0.1, 90)
    time.sleep(10)   # the welcome page checks the network first
    frame = g.settle(60)
    left, top, _ = page(frame)

    def forward(name, key="alt-u"):
        nonlocal frame
        g.shot(name, g.settle(10))
        g.key(key, 1)
        g.park()
        try:
            g.wait_change(frame, 0.005, 60)
        except RuntimeError:
            g.shot(name + "-stuck")
            raise RuntimeError(f"the installer did not leave the page {name}") from None
        frame = g.settle(45)

    for name in ("01-welcome", "02-locale", "03-keyboard"):
        forward(name)
    for offset in (78, 64, 92, 50):   # "Șterge discul"; all above the row for manual partitioning
        g.click(left + 16, top + offset)
        g.park()
        time.sleep(3)
        if changed(frame, g.frame()) >= 0.004:
            break
    else:
        raise RuntimeError("could not select the erase option on the partition page")
    frame = g.settle(20)
    forward("04-partition")

    g.click(left + 109, top + 60)
    g.type(USER)
    for x in (109, 315):
        g.click(left + x, top + 288)
        g.type(PASSWORD)
    if scenario["autologin"]:
        g.click(left + 16, autologin_box(g.frame(), left, top))
    g.park()
    frame = g.settle(20)
    forward("05-users")
    forward("06-presets")
    if scenario["add"]:
        g.click(left + 162, top + 129)
        g.park()
        frame = g.settle(20)
    forward("07-desktops")
    if scenario["app"]:
        g.click(left + 162, top + 429)
        g.park()
        frame = g.settle(20)
    forward("08-apps")

    g.shot("09-summary", frame)
    left, _, bottom = page(frame)
    g.click(left + 648, bottom - 24)
    g.wait_change(frame, 0.003, 20)
    g.shot("10-confirm", g.settle(10))
    g.key("ret", 1)
    g.park()
    started = time.time()
    _, log = g.serial.run("ls /root/.cache/calamares/session.log /home/*/.cache/calamares/session.log 2>/dev/null | head -1")
    if not log:
        raise RuntimeError("Calamares has no session.log")
    # The exec phase is over once nothing below Calamares runs and its log has the last job (umount) or a failure.
    shots = 0
    while True:
        spent = time.time() - started
        if spent > shots * 60:
            g.shot(f"11-install-{shots:02d}min")
            shots += 1
        _, state = g.serial.run(f"grep -aE 'Starting job|Installation failed' {log} | tail -1; "
                                "pgrep -x calamares >/dev/null && echo runs")
        if not state.endswith("runs"):
            raise RuntimeError("Calamares is gone during the installation")
        if re.search(r"Installation failed|\(\s*(\d+)\s*/\s*\1\s*\)", state):
            break
        if spent > 2700:
            raise RuntimeError(f"the installation is not over after 45 minutes; it is at: {state}")
        time.sleep(5)
    time.sleep(15)
    print(f"    installation took {time.time() - started:.0f}s; last job: {state}")
    seen = g.shot("12-finished-untouched", g.settle(30))
    g.move(WIDTH // 2, 4)
    g.park()
    frame = g.settle(30)
    if changed(seen, frame) > 0.05:
        g.shot("12-finished", frame)
        lines.append("FAIL a screensaver covered the installer (12-finished-untouched)")
    for name, command in (("calamares-session.log", f"base64 {log}"),
                          ("disk-after-install.txt", "(lsblk -f; free -m; df -h / /cdrom) | base64")):
        with open(os.path.join(g.out, name), "wb") as f:
            f.write(base64.b64decode(g.serial.run(command, 300)[1]))
    if "Installation failed" in state:
        raise RuntimeError("Calamares says that the installation failed (12-finished.png, calamares-session.log)")
    # "Repornește acum" is ticked: the last button restarts, and QEMU leaves instead (-no-reboot).
    left, _, bottom = page(frame)
    g.click(left + 775, bottom - 24)
    try:
        time.sleep(20)
        g.shot("13-restart")
    except RuntimeError:
        pass
    for _ in range(40):
        try:
            g.proc.wait(5)
            break
        except subprocess.TimeoutExpired:
            g.key("ret")   # casper: "remove the installation medium, then press ENTER"
    else:
        g.shot("14-no-restart")
        raise RuntimeError("the computer did not restart from the last page")
    return lines + ["OK restarted from the last page"]


def text_login(g, name=None):
    """From the text console of the installed system to a root shell on the serial console, with install-check.sh."""
    g.key("ctrl-alt-f3", 4)
    g.type(USER)
    g.key("ret", 3)
    g.type(PASSWORD)
    g.key("ret", 5)
    g.type("sudo systemctl start serial-getty@ttyS0")
    g.key("ret", 3)
    g.type(PASSWORD)
    g.key("ret", 5)
    if name:
        g.shot(name)
    g.type("exit")
    g.key("ret", 1)
    g.serial.login(USER, PASSWORD)
    with open(os.path.join(HERE, "install-check.sh"), "rb") as f:
        g.serial.put(f.read(), "/run/install-check.sh")


def script(g, arguments, timeout):
    return g.serial.run("bash /run/install-check.sh " + arguments, timeout)[1].splitlines()


def save_journal(g, number):
    data = g.serial.run("journalctl -b -o short-precise --no-pager | gzip | base64", 180)[1]
    with open(os.path.join(g.out, f"journal-{number}.txt"), "wb") as f:
        f.write(gzip.decompress(base64.b64decode(data)))


def restart_check(g, scenario, number):
    """One more start of the installed disk: which units failed?"""
    time.sleep(75)
    g.park()
    g.shot(f"3{number}-restart", g.settle(120, quiet=5))
    text_login(g)
    lines = script(g, f"restart {'yes' if scenario['autologin'] else 'no'}", 500)
    save_journal(g, number)
    # "FAIL what" becomes "FAIL restart 2: what"
    return [re.sub(r"^(OK|FAIL|INFO) ", rf"\1 restart {number}: ", line) for line in lines]


def restart(g):
    """Restart the installed system as a user would; QEMU leaves instead (-no-reboot)."""
    g.serial.send("systemctl reboot\n")
    try:
        g.proc.wait(150)
    except subprocess.TimeoutExpired:
        raise RuntimeError("the installed system did not restart within 150s") from None


def check(g, scenario):
    """Boot the installed disk and return the lines of install-check.sh."""
    edition = scenario["edition"]
    desktops = [edition] + ([{"bors": "polonic", "polonic": "bors"}[edition]] if scenario["add"] else [])
    start = time.time()
    first = g.frame()
    try:
        g.wait_change(first, 0.02, 60)
        time.sleep(4)
        g.shot("20-boot")
    except RuntimeError:
        pass
    time.sleep(75)
    g.park()
    screen = g.shot("21-first-screen", g.settle(120, quiet=5))
    if bt.near_black(*screen):
        raise RuntimeError("the installed system shows only a black screen (21-first-screen.png)")
    text_login(g, "22-text-console")

    lines = [f"INFO text login after {time.time() - start:.0f}s"]
    lines += script(g, f"boot {edition} '{' '.join(desktops)}' {'yes' if scenario['autologin'] else 'no'} "
                    f"'{'gufw' if scenario['app'] else ''}'", 900)
    # Back to the login screen or the desktop.
    g.serial.run("for s in $(loginctl list-sessions --no-legend | awk '{print $1}'); do "
                 "loginctl show-session $s -p Type --value | grep -qE 'x11|wayland' && "
                 "chvt $(loginctl show-session $s -p VTNr --value); done")
    time.sleep(5)
    if not scenario["autologin"]:
        g.shot("23-login-screen", g.settle(30))
        if "bors" in desktops:   # GDM: the user is preselected, Enter asks for the password
            g.key("ret", 4)
            g.shot("24-login-password")
        g.type(PASSWORD)
        g.key("ret", 1)
        time.sleep(50)
    g.park()
    g.shot("25-desktop", g.settle(120, quiet=5))
    lines += script(g, f"session {edition}", 200)
    g.shot("26-empty-desktop", g.settle(30))
    lines += script(g, "journal", 60)
    save_journal(g, 0)
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", required=True)
    ap.add_argument("--scenario", choices=list(SCENARIOS), required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--patch-live", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the QEMU commands and stop")
    a = ap.parse_args()
    scenario = SCENARIOS[a.scenario]
    os.makedirs(a.out, exist_ok=True)
    report = []
    with tempfile.TemporaryDirectory(prefix="ciorba-install-") as tmp:
        # The image grows to about 15 GB; keep it beside the ISO, /tmp may be small.
        disk = os.path.join(os.path.dirname(os.path.abspath(a.iso)), "install-disk.qcow2")
        if not a.dry_run:
            subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", disk, "40G"], check=True)
        phases = ["install", "check"] + [f"restart-{n + 1}" for n in range(scenario.get("restarts", 0))]
        for phase in phases:
            iso = a.iso if phase == "install" else None
            cmd, kvm = qemu_cmd(iso, scenario, tmp, disk, os.path.join(a.out, f"serial-{phase}.log"))
            print(f"--- {phase} ({a.scenario}, KVM={'yes' if kvm else 'NO'})\n   ", " ".join(cmd), flush=True)
            if a.dry_run:
                continue
            g = Guest(cmd, tmp, a.out)
            try:
                if iso:
                    report += install(g, scenario, a.patch_live)
                else:
                    if phase == "check":
                        report += check(g, scenario)
                    else:
                        report += restart_check(g, scenario, int(phase.split("-")[1]))
                    if phase != phases[-1]:
                        restart(g)
            except Exception as e:
                report.append(f"FAIL {phase}: {e}")
                try:
                    g.shot(f"fail-{phase}")
                except Exception:
                    pass
                break
            finally:
                g.stop()
    if a.dry_run:
        return 0
    text = "\n".join(report) + "\n"
    with open(os.path.join(a.out, "report.txt"), "w") as f:
        f.write(text)
    print(text)
    return 1 if any(line.startswith("FAIL") for line in report) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    sys.exit(main())
