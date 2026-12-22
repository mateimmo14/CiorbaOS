#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""Checks for zram, its sysctls and the earlyoom options. Stdlib only; runs on macOS and Linux."""
import configparser
from pathlib import Path
import re
import shlex

ROOT = Path(__file__).resolve().parents[1]
ZRAM = "usr/lib/systemd/zram-generator.conf.d/50-ciorba.conf"
SYSCTL = "usr/lib/sysctl.d/60-ciorba-zram.conf"
OOM = "usr/lib/systemd/system/earlyoom.service.d/50-ciorba.conf"


def read(path):
    return (ROOT / "overlay" / path).read_text()


zram = configparser.ConfigParser()
zram.read_string(read(ZRAM))
assert zram.sections() == ["zram0"]
assert dict(zram["zram0"]) == {"zram-size": "min(ram, 4096)", "compression-algorithm": "zstd",
                               "swap-priority": "100"}

sysctl = dict(tuple(part.strip() for part in line.split("=", 1))
              for line in read(SYSCTL).splitlines() if line and not line.startswith("#"))
assert set(sysctl) == {"vm.swappiness", "vm.page-cluster"}
assert 100 < int(sysctl["vm.swappiness"]) <= 200 and sysctl["vm.page-cluster"] == "0"

lines = [line for line in read(OOM).splitlines() if line and not line.startswith("#")]
assert lines[:2] == ["[Service]", "ExecStart="] and len(lines) == 3
assert lines[2].startswith("ExecStart=")
argv = shlex.split(lines[2].removeprefix("ExecStart="))
assert argv[0] == "/usr/bin/earlyoom" and argv[-1] == "$EARLYOOM_ARGS"


def regex(option):
    value = argv[argv.index(option) + 1]
    # systemd turns "$$" into "$"; a lone "$", "%" or backslash would be rewritten by it.
    assert "$" not in value.replace("$$", "") and "%" not in value and "\\" not in value
    return re.compile(value.replace("$$", "$"))


prefer, avoid = regex("--prefer"), regex("--avoid")
heavy = """firefox firefox-bin Isolated_Web_Co Web_Content chrome chromium-browse epiphany
    epiphany-browser WebKitWebProcess soffice.bin steamwebhelper code blender""".split()
protected = """gnome-shell gnome-session-binary gnome-session-ctl Xwayland Xorg gdm3 gdm-session-worker
    gdm-wayland-session systemd systemd-journald systemd-logind dbus-daemon sshd calamares apt apt-get
    dpkg dpkg-deb unsquashfs rsync xfce4-session xfwm4 sddm sddm-helper lightdm xfce4-panel xfsettingsd
    xfdesktop polkit-gnome-authentication-agent-1""".split()
for name in heavy:
    comm = name.replace("_", " ")[:15]
    assert prefer.search(comm) and not avoid.search(comm), comm
for name in protected:
    comm = name[:15]
    assert avoid.search(comm) and not prefer.search(comm), comm
for comm in ("nautilus", "kitty", "bash", "python3", "aptd", "codium-helper", "xfce4-terminal"):
    assert not avoid.search(comm) and not prefer.search(comm), comm

# Every file reaches upgraded systems, and the packages reach both the ISO and upgrades.
packages = (ROOT / "build/updates/packages.py").read_text()
release = re.search(r'"release": """(.*?)"""', packages, re.S)[1].split()
for path in (ZRAM, SYSCTL, OOM):
    assert path in release, path
assert "usr/lib/ciorba/ciorba_lowend.py" in re.search(r'"tools": """(.*?)"""', packages, re.S)[1].split()
depends = re.search(r'"release": "(ciorba-desktop[^"]*)"', packages)[1].split(", ")
listed = (ROOT / "build/packages.list").read_text().splitlines()
for name in ("systemd-zram-generator", "earlyoom"):
    assert name in depends and name in listed, name

# Never ship a path the Ubuntu packages own.
for path in ("etc/default/earlyoom", "etc/systemd/zram-generator.conf",
             "etc/modules-load.d/20-zram-generator.conf"):
    assert not (ROOT / "overlay" / path).exists(), path

print("memory-test: OK")
