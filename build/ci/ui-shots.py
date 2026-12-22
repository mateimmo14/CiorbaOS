#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Take screenshots of a booted CiorbaOS live ISO in QEMU (used by .github/workflows/ui-shots.yml).

    ui-shots.py ISO --desktop bors|polonic --out DIR [--arch amd64|arm64] [--scenes a,b] [--memory MB]

Boots the ISO's serial console entry, logs in on the serial console as the live user and, from there, starts and
closes the apps inside the graphical session. The QEMU monitor is used only for the pictures, the GRUB menu and
the installer pages (keys), and QMP for the mouse. Every scene starts from an empty desktop that is checked
against a reference picture. One PNG per scene plus report.txt; a failed scene is reported (exit code 1 at the
end) and does not stop the others.

The installer scene gets an empty scratch disk and clicks no further than the extra apps page: it never
reaches the summary, so the installation is never started. Standard library only.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_boot_test():
    spec = importlib.util.spec_from_file_location("boot_test", os.path.join(HERE, "boot-test.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bt = _load_boot_test()

WIDTH, HEIGHT = 1920, 1080
LIVE_USER = "ciorba"
# Apps a scene may leave open: python apps by command line, the rest by process name.
SCRIPT_APPS = "bin/ciorba-(welcome|store|gusturi)"
BINARY_APPS = "kitty|xfce4-terminal|nautilus|[Tt]hunar|calamares|epiphany"
# Run once in the serial shell: take over the environment of a program of the graphical session (display, language,
# desktop). gnome-shell's own environment cannot be read, so use a helper the session itself started.
SESSION_ENV = [
    # ~/.bashrc makes terminals speak English; the apps must not inherit that.
    "unset LANG LANGUAGE LC_ALL LC_MESSAGES",
    "export XDG_RUNTIME_DIR=/run/user/$(id -u)",
    'p=$(pgrep -u "$(id -u)" -f "gsd-media-keys|xfce4-panel" | head -n 1)',
    "if [ -r /proc/$p/environ ]; then while IFS= read -r -d '' e; do "
    'case "$e" in TERM=*|SHLVL=*|_=*) ;; *) export "$e" ;; esac; done < /proc/$p/environ; fi',
    "export DBUS_SESSION_BUS_ADDRESS=${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}",
    "for v in DISPLAY WAYLAND_DISPLAY XAUTHORITY LANG LANGUAGE XDG_CURRENT_DESKTOP XDG_SESSION_DESKTOP "
    "XDG_SESSION_TYPE XDG_DATA_DIRS XDG_CONFIG_DIRS DESKTOP_SESSION; do "
    'if [ -z "${!v}" ]; then x=$(systemctl --user show-environment | sed -n "s/^$v=//p"); '
    'if [ -n "$x" ]; then export "$v=$x"; fi; fi; done',
    "export LANGUAGE=${LANGUAGE:-ro:en}",
    'if [ -z "$WAYLAND_DISPLAY" ] && [ -S "$XDG_RUNTIME_DIR/wayland-0" ]; then export WAYLAND_DISPLAY=wayland-0; fi',
    'cd "$HOME"',
]
OVERVIEW = "org.gnome.Shell /org/gnome/Shell org.gnome.Shell OverviewActive"
KITTY_SOCKET = "unix:/tmp/shots-kitty"
OALA = ("kitty -o allow_remote_control=yes --listen-on " + KITTY_SOCKET + " -o remember_window_size=no "
        "-o initial_window_width=110c -o initial_window_height=32c")
POLONIC_OALA = "xfce4-terminal --geometry=110x32"
# Polonic's Gusturi opens in the top left corner; these are its two look cards.
POLONIC_DARK_CARD, POLONIC_LIGHT_CARD = (390, 190), (634, 190)

# Only characters that sit on the same key in the US and Romanian standard layouts.
# [ ] ; ' \ ` are Romanian letters on the latter, so they must never be typed.
_PLAIN = {" ": "spc", "-": "minus", ".": "dot", "/": "slash", ",": "comma", "=": "equal"}


def key_for(ch):
    """The QEMU sendkey name for one character."""
    if ch in _PLAIN:
        return _PLAIN[ch]
    if "a" <= ch <= "z" or "0" <= ch <= "9":
        return ch
    if "A" <= ch <= "Z":
        return "shift-" + ch.lower()
    raise ValueError(f"character not safe to type on every layout: {ch!r}")


def keys_for(text):
    return [key_for(c) for c in text]


def abs_value(pos, size):
    """Pixel position -> the 0..32767 range of a USB tablet."""
    return max(0, min(32767, round(pos * 32767 / max(1, size - 1))))


def changed_fraction(a, b, step=6, tolerance=12):
    """Share of sampled pixels that differ between two (w, h, rgb) frames (1.0 if the sizes differ)."""
    if a[0] != b[0] or a[1] != b[1]:
        return 1.0
    w, h, x, y = a[0], a[1], a[2], b[2]
    changed = total = 0
    for row in range(0, h, step):
        base = row * w * 3
        for i in range(base, base + w * 3, step * 3):
            total += 1
            if (abs(x[i] - y[i]) > tolerance or abs(x[i + 1] - y[i + 1]) > tolerance
                    or abs(x[i + 2] - y[i + 2]) > tolerance):
                changed += 1
    return changed / total if total else 0.0


def rtc_base(today):
    """A morning clock: the lunch-break reminder (13:30-14:30) must not cover a picture."""
    return f"{today.isoformat()}T09:05:00"


def qemu_args(cmd, arch, width, height, qmp, serial_socket, disk=None):
    """boot-test's QEMU command with a display of width x height, a tablet, QMP and a two-way serial console
    (still logged to the same file)."""
    cmd = list(cmd)
    if arch == "arm64":
        i = cmd.index("virtio-gpu-pci")
        cmd[i] = f"virtio-gpu-pci,edid=on,xres={width},yres={height}"
    else:
        i = cmd.index("-vga")
        cmd[i:i + 2] = ["-vga", "none", "-device", f"VGA,edid=on,xres={width},yres={height},vgamem_mb=64",
                        "-device", "qemu-xhci"]
    i = cmd.index("-serial")
    log = cmd[i + 1].removeprefix("file:")
    cmd[i:i + 2] = ["-chardev", f"socket,id=ser0,path={serial_socket},server=on,wait=off,logfile={log}",
                    "-serial", "chardev:ser0"]
    cmd[cmd.index("-smp") + 1] = "4"
    cmd += ["-device", "usb-tablet", "-qmp", f"unix:{qmp},server,nowait",
            "-rtc", "base=" + rtc_base(datetime.date.today())]
    if disk:
        cmd += ["-drive", f"file={disk},if=virtio,format=qcow2"]
    return cmd


class Console:
    """A login shell on the guest's serial port. A thread drains the socket so the guest never blocks."""

    def __init__(self, sock):
        self.sock = sock
        self.buffer = ""
        self.lock = threading.Lock()
        self.count = 0
        threading.Thread(target=self._drain, daemon=True).start()

    def _drain(self):
        while True:
            try:
                data = self.sock.recv(4096)
            except OSError:
                return
            if not data:
                return
            with self.lock:
                self.buffer += data.decode(errors="replace")

    def send(self, text):
        self.sock.sendall(text.encode())

    def clear(self):
        with self.lock:
            self.buffer = ""

    def wait(self, pattern, timeout=30):
        """(text before the match, match); what was matched is consumed."""
        end = time.time() + timeout
        regex = re.compile(pattern)
        while True:
            with self.lock:
                m = regex.search(self.buffer)
                if m:
                    before, self.buffer = self.buffer[:m.start()], self.buffer[m.end():]
                    return before, m
            if time.time() > end:
                raise RuntimeError(f"serial console: no {pattern!r} within {timeout}s")
            time.sleep(0.1)

    def login(self, user, attempts=5):
        """Log in (the live user has an empty password) and make the shell quiet and predictable."""
        for _ in range(attempts):
            try:
                self.clear()
                self.send("\n")
                _, m = self.wait(r"login: |\$ ", 20)
                if m.group(0) == "login: ":
                    self.send(user + "\n")
                    _, m = self.wait(r"Password: |\$ ", 30)
                    if m.group(0) == "Password: ":
                        self.send("\n")
                        self.wait(r"\$ ", 30)
                self.send("exec bash --norc --noprofile --noediting\n")
                time.sleep(2)
                self.send("stty -echo; PS1=; PS2=\n")
                time.sleep(1)
                self.clear()
                self.run("sudo -n dmesg -n 1")
                return
            except RuntimeError as e:
                print(f"    serial login failed, trying again: {e}")
                time.sleep(5)
        raise RuntimeError("cannot log in on the serial console")

    def run(self, command, timeout=60):
        """(exit status, output) of one command line."""
        self.count += 1
        mark = f"@@{self.count}"
        # One line, so bash has read all of it before the command starts: sudo (use_pty) would otherwise swallow a
        # second line. printf puts the marker together, so an echoed command line cannot match it.
        self.send(f"{command}; printf '@''@{self.count} %d\\n' $?\n")
        before, m = self.wait(re.escape(mark) + r" (\d+)\r?\n", timeout)
        return int(m.group(1)), before.replace("\r", "").strip()


class Guest:
    def __init__(self, monitor, qmp_path, tmp, out, proc, console, desktop):
        self.mon, self.tmp, self.out, self.proc = monitor, tmp, out, proc
        self.console, self.desktop, self.reference = console, desktop, None
        self.size = (WIDTH, HEIGHT)
        self.qmp = socket.socket(socket.AF_UNIX)
        self.qmp.connect(qmp_path)
        self.qmp.settimeout(10)
        self.qmp_file = self.qmp.makefile("rb")
        self.qmp_file.readline()  # greeting
        self._qmp("qmp_capabilities")

    def _qmp(self, command, arguments=None):
        msg = {"execute": command}
        if arguments:
            msg["arguments"] = arguments
        self.qmp.sendall(json.dumps(msg).encode() + b"\n")
        while True:
            line = self.qmp_file.readline()
            if not line:
                raise RuntimeError("QMP connection closed")
            answer = json.loads(line)
            if "return" in answer:
                return answer["return"]
            if "error" in answer:
                raise RuntimeError(f"QMP {command}: {answer['error']}")

    def move(self, x, y):
        self._qmp("input-send-event", {"events": [
            {"type": "abs", "data": {"axis": "x", "value": abs_value(x, self.size[0])}},
            {"type": "abs", "data": {"axis": "y", "value": abs_value(y, self.size[1])}}]})

    def click(self, x, y):
        self.move(x - 4, y)
        time.sleep(0.3)
        self.move(x, y)
        time.sleep(0.5)
        for down in (True, False):
            self._qmp("input-send-event", {"events": [{"type": "btn", "data": {"down": down, "button": "left"}}]})
            time.sleep(0.3)

    def park_pointer(self):
        self.move(self.size[0] - 2, self.size[1] // 2)

    def key(self, name, pause=0.3):
        self.mon.cmd(f"sendkey {name}")
        time.sleep(pause)

    def type(self, text):
        for name in keys_for(text):
            self.key(name, 0.08)

    def frame(self):
        if self.proc.poll() is not None:
            raise RuntimeError(f"QEMU exited with code {self.proc.returncode}")
        ppm = os.path.join(self.tmp, "frame.ppm")
        if os.path.exists(ppm):
            os.remove(ppm)
        self.mon.cmd(f"screendump {ppm}")
        for _ in range(50):
            frame = bt.load_frame(ppm)
            if frame:
                self.size = frame[:2]
                return frame
            time.sleep(0.2)
        raise RuntimeError("no screendump from QEMU")

    def wait_stable(self, timeout=60, quiet=3, interval=2, limit=0.003):
        """The last frame once `quiet` comparisons in a row show (almost) no change, or at the timeout."""
        end = time.time() + timeout
        last, calm = self.frame(), 0
        while time.time() < end:
            time.sleep(interval)
            now = self.frame()
            calm = calm + 1 if changed_fraction(last, now) <= limit else 0
            last = now
            if calm >= quiet and not bt.near_black(*now):
                return last
        print(f"    still changing after {timeout}s, using the last frame")
        return last

    def wait_change(self, before, minimum=0.02, timeout=90):
        end = time.time() + timeout
        while time.time() < end:
            time.sleep(2)
            if changed_fraction(before, self.frame()) >= minimum:
                return
        raise RuntimeError(f"nothing appeared on screen within {timeout}s")

    def shot(self, name, frame=None):
        frame = frame or self.frame()
        bt.write_png(os.path.join(self.out, name + ".png"), *frame)
        print(f"    saved {name}.png ({frame[0]}x{frame[1]})")

    def sh(self, command, timeout=60):
        status, output = self.console.run(command, timeout)
        print(f"    $ {command} -> {status}" + (f": {output[-200:]}" if status and output else ""))
        return status, output

    def launch(self, command):
        self.sh(f"setsid -f {command} </dev/null >>/tmp/shots-apps.log 2>&1")

    def running(self, pattern, full=False):
        return self.console.run(f"pgrep {'-f' if full else '-x'} '{pattern}' >/dev/null")[0] == 0

    def overview_active(self):
        return self.console.run(f"busctl --user get-property {OVERVIEW}")[1].endswith("true")

    def set_overview(self, value):
        self.sh(f"busctl --user set-property {OVERVIEW} b {'true' if value else 'false'}")

    def kill_apps(self):
        for signal in ("TERM", "KILL"):
            self.console.run(f"sudo -n pkill -{signal} -f '{SCRIPT_APPS}'; sudo -n pkill -{signal} -x '{BINARY_APPS}'")
            for _ in range(10):
                time.sleep(1)
                if not (self.running(SCRIPT_APPS, full=True) or self.running(BINARY_APPS)):
                    return
        raise RuntimeError("an app of an earlier scene would not close")

    def reset(self):
        """An empty desktop, checked against the reference picture (which the first call takes)."""
        for attempt in range(1, 5):
            self.kill_apps()
            if self.desktop == "bors":
                self.set_overview(False)
            self.park_pointer()
            frame = self.wait_stable(30)
            clean = not (self.desktop == "bors" and self.overview_active())
            if clean and self.reference is None:
                self.reference = frame
            if clean and changed_fraction(self.reference, frame) <= 0.01:
                return frame
            print(f"    the desktop is not empty yet (try {attempt})")
            self.key("esc", 2)  # a menu or dialog; harmless on an empty desktop of both editions
        self.shot("not-empty", frame)
        raise RuntimeError("could not get back to the empty desktop")

    def open(self, command, process, full=False, settle=60, minimum=0.02):
        """Start an app from an empty desktop; the picture of its window once it is calm."""
        before = self.reset()
        self.launch(command)
        for _ in range(30):
            if self.running(process, full):
                break
            time.sleep(1)
        else:
            raise RuntimeError(f"{command} did not start: {self.console.run('tail -n 5 /tmp/shots-apps.log')[1]}")
        self.wait_change(before, minimum)
        frame = self.wait_stable(settle)
        if not self.running(process, full):
            raise RuntimeError(f"{command} quit by itself")
        if self.desktop == "bors" and self.overview_active():
            self.set_overview(False)
            frame = self.wait_stable(settle)
        return frame


# ---- scenes: each takes the guest and the desktop name ----

def scene_welcome(g, desktop):
    if desktop == "bors":
        g.set_overview(False)
    if not g.running("bin/ciorba-welcome", full=True):
        g.launch("ciorba-welcome")
        time.sleep(10)
    g.park_pointer()
    g.shot("01-bun-venit", g.wait_stable(30))


def scene_desktop(g, desktop):
    g.shot("02-desktop", g.reset())


def scene_menu(g, desktop):
    before = g.reset()
    if desktop == "polonic":
        g.launch("xfce4-popup-whiskermenu")
        g.wait_change(before, timeout=20)
        g.shot("04-app-menu", g.wait_stable(20))
        g.key("esc", 2)
        return
    g.set_overview(True)
    g.wait_change(before, timeout=20)
    g.shot("03-overview", g.wait_stable(20))
    g.set_overview(False)
    before = g.reset()
    g.key("meta_l-a", 1)  # only ever from the checked empty desktop, where it opens the app grid
    g.wait_change(before, timeout=20)
    if not g.overview_active():
        raise RuntimeError("Super+A did not open the app grid")
    g.shot("04-app-menu", g.wait_stable(20))


def scene_store(g, desktop):
    g.open("ciorba-store", "bin/ciorba-store", full=True, settle=30)
    time.sleep(25)  # Flathub shelf and icons come from the network
    g.shot("05-ciorba-store", g.wait_stable(90))


def scene_gusturi(g, desktop):
    g.shot("06-gusturi", g.open("ciorba-gusturi", "bin/ciorba-gusturi", full=True))


def scene_oala(g, desktop):
    # A dark window on the dark wallpaper changes only a few percent of the screen.
    if desktop == "polonic":
        before = g.open(POLONIC_OALA, "xfce4-terminal", minimum=0.005)
        g.type("ciorbafetch --backend ascii")
        g.key("ret", 1)
        g.wait_change(before, minimum=0.004, timeout=30)
        g.shot("07-oala-ciorbafetch", g.wait_stable(30))
        return
    before = g.open(OALA, "kitty", minimum=0.005)
    # With --backend ciorbafetch does not open gov.ciorba.me over the terminal.
    status, output = g.sh(f"kitty @ --to {KITTY_SOCKET} send-text 'ciorbafetch --backend kitty\\r'")
    if status:
        raise RuntimeError(f"could not type into Oala: {output}")
    g.wait_change(before, minimum=0.004, timeout=30)
    frame = g.wait_stable(30)
    if g.running("epiphany"):
        raise RuntimeError("a browser opened over the terminal")
    g.shot("07-oala-ciorbafetch", frame)


def files_app(desktop):
    return "thunar" if desktop == "polonic" else "nautilus"


def files_process(desktop):
    return "[Tt]hunar" if desktop == "polonic" else "nautilus"


def open_files(g, desktop):
    g.open(files_app(desktop), files_process(desktop))
    time.sleep(8)  # the window is calm before the folder has been listed
    return g.wait_stable(30)


def scene_files(g, desktop):
    g.shot("08-camara", open_files(g, desktop))


def scene_light(g, desktop):
    def look(scheme):
        if desktop == "polonic":  # pick the look in Gusturi, as a user does: that changes theme and wallpaper
            g.open("ciorba-gusturi", "bin/ciorba-gusturi", full=True)
            g.click(*(POLONIC_LIGHT_CARD if scheme == "prefer-light" else POLONIC_DARK_CARD))
            g.park_pointer()
            time.sleep(8)
            g.kill_apps()
        else:
            g.sh(f"gsettings set org.gnome.desktop.interface color-scheme {scheme}")

    dark = g.reset()
    look("prefer-light")
    try:
        g.wait_change(dark, timeout=30)
        g.reference = None  # the empty light desktop is the new reference
        time.sleep(5)
        g.shot("09-light-desktop", g.reset())
        g.shot("10-light-camara", open_files(g, desktop))
        g.shot("11-light-gusturi", g.open("ciorba-gusturi", "bin/ciorba-gusturi", full=True))
    finally:
        g.kill_apps()
        look("prefer-dark")
        g.reference = dark
        time.sleep(5)


# Calamares pages up to the extra apps page: (shot name, what moves on to the next page).
# The last entry has no action, so the script never presses the install button.
# Users page: the name fills in the user name; Tab goes over user name and host name to the two password fields.
PASSWORD = "ciorba-cu-perisoare-24"
# A pixel inside the "Următorul" button, left of its text.
NEXT_BUTTON = (1246, 842)
INSTALLER_PAGES = [
    ("12-installer-welcome", [("key", "alt-u")]),
    ("13-installer-locale", [("key", "alt-u")]),
    ("14-installer-keyboard", [("key", "alt-u")]),
    ("15-installer-partition", [("erase",), ("key", "alt-u")]),
    ("16-installer-users", [("key", "ctrl-a"), ("type", "ana"), ("key", "tab"), ("key", "tab"), ("key", "tab"), ("key", "ctrl-a"), ("type", PASSWORD),
                            ("key", "tab"), ("key", "ctrl-a"), ("type", PASSWORD), ("key", "alt-u")]),
    ("17-installer-presets", [("key", "alt-u")]),
    ("18-installer-desktops", [("key", "alt-u")]),
    ("19-installer-apps", []),
]


def next_enabled(frame):
    """Is the installer's "Următorul" button active? Disabled it is pale beige, active a dark red."""
    w, _, rgb = frame
    i = (NEXT_BUTTON[1] * w + NEXT_BUTTON[0]) * 3
    red, green = rgb[i], rgb[i + 1]
    return red > 110 and green < 110


def choose_erase(g):
    """Select "Șterge discul" (of the scratch disk). The window is centred, but its title bar differs per desktop,
    so try a few heights, on the radio button and on its text; all stay above the manual partitioning row."""
    for x in (654, 760, 654):
        for y in (326, 312, 340, 298):
            g.click(x, y)
            g.park_pointer()
            time.sleep(3)
            if next_enabled(g.frame()):
                return
    raise RuntimeError("could not select the erase option on the partition page")


def scene_installer(g, desktop):
    frame = g.open("ciorba-installer", "calamares", settle=60, minimum=0.1)
    g.click(960, 228)  # the title bar: the keys below must go to this window
    g.park_pointer()
    frame = g.wait_stable(20)
    for index, (name, actions) in enumerate(INSTALLER_PAGES):
        g.shot(name, frame)
        if not actions:
            break
        if not g.running("calamares"):
            raise RuntimeError(f"the installer closed on {name}")
        for action in actions:
            if action[0] == "key":
                g.key(action[1], 1)
            elif action[0] == "type":
                g.type(action[1])
                time.sleep(1)
            else:
                choose_erase(g)
        g.park_pointer()
        previous, frame = frame, g.wait_stable(45)
        if changed_fraction(previous, frame) < 0.005:
            g.shot(name + "-stuck", frame)
            raise RuntimeError(f"the installer did not leave the page {name} "
                               f"(next expected: {INSTALLER_PAGES[index + 1][0]})")


SCENES = [("welcome", scene_welcome), ("desktop", scene_desktop), ("menu", scene_menu),
          ("store", scene_store), ("gusturi", scene_gusturi), ("oala", scene_oala),
          ("files", scene_files), ("light", scene_light), ("installer", scene_installer)]


def select_scenes(spec):
    names = [n for n, _ in SCENES]
    if not spec:
        return list(SCENES)
    wanted = [s.strip() for s in spec.split(",") if s.strip()]
    unknown = [s for s in wanted if s not in names]
    if unknown:
        raise ValueError(f"unknown scene(s): {', '.join(unknown)} (known: {', '.join(names)})")
    return [(n, f) for n, f in SCENES if n in wanted]


def boot(g, serial, mode, timeout):
    """Pick the verbose/serial GRUB entry, wait for the login manager, log in and join the graphical session."""
    start, keys_sent = time.time(), False
    while time.time() - start < timeout:
        frame = g.frame()
        if not keys_sent and bt.grub_menu_visible(*frame):
            for k in ("down", "down", "ret"):
                g.key(k, 0.4)
            keys_sent = True
            print(f"[{mode}] GRUB menu at {time.time() - start:.0f}s")
        text = open(serial, errors="replace").read()
        fatal = bt.serial_fatal(text)
        if fatal:
            raise RuntimeError(fatal)
        if bt.SUCCESS.search(text):
            print(f"[{mode}] login manager at {time.time() - start:.0f}s; logging in on the serial console")
            break
        time.sleep(1 if not keys_sent else 4)
    else:
        raise RuntimeError("no login manager within the time limit" if keys_sent else "GRUB menu never appeared")
    time.sleep(10)
    g.console.login(LIVE_USER)
    session = "xfce4-session" if g.desktop == "polonic" else "gnome-shell"
    for _ in range(90):
        if g.running(session):
            break
        time.sleep(2)
    else:
        raise RuntimeError(f"no {session} in the live session")
    time.sleep(45)  # autostarted things
    for line in SESSION_ENV:
        g.sh(line)
    status, output = g.sh('echo "DISPLAY=$DISPLAY WAYLAND=$WAYLAND_DISPLAY LANG=$LANG LANGUAGE=$LANGUAGE DESKTOP=$XDG_CURRENT_DESKTOP helper=$p"; '
                          'test -n "$DISPLAY" && [[ $LANG == ro_* ]] && [[ $LANGUAGE == ro* ]] && test -z "$LC_MESSAGES"')
    print("    " + output)
    if status:
        raise RuntimeError(f"the session environment is incomplete (no display, or not Romanian): {output}")


def prepare(g, desktop):
    """No blanking, no lock and no notification banners while the pictures are taken."""
    if desktop == "polonic":
        commands = ["xset s off -dpms",
                    "xfconf-query -c xfce4-screensaver -p /saver/enabled -n -t bool -s false",
                    "xfconf-query -c xfce4-notifyd -p /do-not-disturb -n -t bool -s true"]
    else:
        # The Bors screensaver has its own idle timer, and apps started from the serial console are not user activity.
        commands = ["gsettings --schemadir /usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas "
                    "set org.gnome.shell.extensions.bors screensaver-enabled false",
                    "gsettings set org.gnome.desktop.session idle-delay 0",
                    "gsettings set org.gnome.desktop.screensaver lock-enabled false",
                    "gsettings set org.gnome.desktop.notifications show-banners false"]
    for command in commands:
        g.sh(command)
    time.sleep(5)
    g.park_pointer()
    g.shot("00-after-boot", g.wait_stable(240, quiet=5, interval=3))


def run_scene(g, name, func, tries=2):
    """One report line. A failed scene gets a second chance from the empty desktop (runners are uneven)."""
    for attempt in range(1, tries + 1):
        print(f"--- {name}")
        try:
            func(g, g.desktop)
            return f"ok   {name}" + (" (second try)" if attempt > 1 else "")
        except Exception as e:
            error = str(e)
            print(f"    FAIL: {error}")
            try:
                g.shot(f"fail-{name}-{attempt}")
            except Exception:
                pass
    return f"FAIL {name}: {error}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iso")
    ap.add_argument("--desktop", choices=["bors", "polonic"], default="bors")
    ap.add_argument("--arch", choices=["amd64", "arm64"], default="amd64")
    ap.add_argument("--out", required=True)
    ap.add_argument("--scenes", default="", help="comma list; default: all")
    ap.add_argument("--memory", type=int, default=6144, metavar="MB")
    ap.add_argument("--timeout", type=int, default=0, help="boot time limit in seconds")
    a = ap.parse_args()
    try:
        scenes = select_scenes(a.scenes)
    except ValueError as e:
        ap.error(str(e))
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="ciorba-shots-")
    serial = os.path.join(a.out, "serial.log")
    open(serial, "w").close()
    mon, qmp = os.path.join(tmp, "mon.sock"), os.path.join(tmp, "qmp.sock")
    tty = os.path.join(tmp, "serial.sock")
    disk = None
    if any(n == "installer" for n, _ in scenes):
        disk = os.path.join(tmp, "scratch.qcow2")
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", disk, "40G"], check=True)
    mode = "uefi-arm64" if a.arch == "arm64" else "bios"
    cmd, kvm = bt.qemu_cmd(a.iso, mode, tmp, serial, mon, a.memory)
    cmd = qemu_args(cmd, a.arch, WIDTH, HEIGHT, qmp, tty, disk)
    print(f"KVM={'yes' if kvm else 'NO (slow emulation)'}\n   ", " ".join(cmd))
    proc = subprocess.Popen(cmd)
    report = []
    try:
        monitor = bt.Monitor(mon)
        monitor.connect()
        serial_socket = socket.socket(socket.AF_UNIX)
        serial_socket.connect(tty)
        g = Guest(monitor, qmp, tmp, a.out, proc, Console(serial_socket), a.desktop)
        try:
            boot(g, serial, mode, a.timeout or (600 if kvm else 2400))
            prepare(g, a.desktop)
        except Exception as e:  # without a desktop no scene can run
            report.append(f"FAIL boot: {e}")
            try:
                g.shot("00-boot-failed")
            except Exception:
                pass
            scenes = []
        for name, func in scenes:
            report.append(run_scene(g, name, func))
    except Exception as e:
        report.append(f"FAIL setup: {e}")
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(a.out, "report.txt"), "w") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))
    return 1 if not report or any(line.startswith("FAIL") for line in report) else 0


if __name__ == "__main__":
    sys.exit(main())
