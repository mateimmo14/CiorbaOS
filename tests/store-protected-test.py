#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""The Store must not remove system packages. Checks (no root, nothing installed or removed):
  * the pattern in ciorba-store (UI lock) and store-helper (root-side enforcement) is identical,
  * the helper refuses a simulated removal that drags in gdm3 / Essential / Required packages / dozens of packages,
  * the helper lets a harmless app through,
  * the Store's own check agrees on real dpkg data (dpkg is Essential).
Run:  /usr/bin/python3.12 -I tests/store-protected-test.py
"""
import importlib.machinery
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HELPER = os.path.join(ROOT, "overlay/usr/lib/ciorba/store-helper")
STORE = os.path.join(ROOT, "overlay/usr/bin/ciorba-store")
fails = 0


def check(ok, what):
    global fails
    print(("ok   " if ok else "FAIL ") + what)
    fails += 0 if ok else 1


def pattern_text(path):
    src = open(path, encoding="utf-8").read()
    m = re.search(r"PROTECTED_APT = re\.compile\(\s*(r\"[^\n]*\")\s*\)", src)
    return m.group(1) if m else None


a, b = pattern_text(STORE), pattern_text(HELPER)
check(a is not None and a == b, "PROTECTED_APT is identical in ciorba-store and store-helper")

# -- helper, with apt-get / dpkg-query faked
loader = importlib.machinery.SourceFileLoader("store_helper", HELPER)
helper = types.ModuleType("store_helper")
helper.__file__ = HELPER
loader.exec_module(helper)

DPKG = {"gdm3": "|optional", "libfoo": "|optional", "coreutils": "yes|required", "libbar": "|important",
        "vlc": "|optional", "vlc-plugin": "|optional", "libxfconf": "|optional", "xfconf": "|optional",
        "mousepad": "|optional", "greeter-lib": "|optional"}
SIM = {"gdm3": ["gdm3"], "libfoo": ["libfoo", "gdm3"], "vlc": ["vlc", "vlc-plugin"], "libbar": ["libbar"],
       "bigapp": [f"bigapp-{i}" for i in range(60)], "ghost": None,
       # Polonic Desktop
       "libxfconf": ["libxfconf", "xfconf"], "mousepad": ["mousepad"],
       "greeter-lib": ["greeter-lib", "lightdm-gtk-greeter"]}


def fake_run(cmd, **kw):
    if cmd[0] == "apt-get":
        gone = SIM.get(cmd[-1])
        if gone is None:
            return subprocess.CompletedProcess(cmd, 100, "", "E: Unable to locate package")
        return subprocess.CompletedProcess(cmd, 0, "".join(f"Remv {g} [1.0]\n" for g in gone), "")
    if cmd[0] == "dpkg-query":
        name = cmd[-1]
        return subprocess.CompletedProcess(cmd, 0, DPKG.get(name, "|optional"), "")
    raise AssertionError(cmd)


helper.subprocess = types.SimpleNamespace(run=fake_run, DEVNULL=subprocess.DEVNULL)
check(helper.protected_reason("gdm3") == "gdm3", "helper refuses gdm3")
check("gdm3" in (helper.protected_reason("libfoo") or ""), "helper refuses a library that would take gdm3 with it")
check(helper.protected_reason("libbar") is not None, "helper refuses a Priority: important package")
check(helper.protected_reason("bigapp") is not None, "helper refuses a removal that drags 60 packages along")
check(helper.protected_reason("vlc") is None, "helper allows an ordinary app (vlc + its plugin)")
check(helper.protected_reason("ghost") is None, "helper leaves unknown packages to apt-get itself")
check("xfconf" in (helper.protected_reason("libxfconf") or ""), "Polonic: refuses a library that would take xfconf")
check("lightdm" in (helper.protected_reason("greeter-lib") or ""), "Polonic: refuses taking the login screen along")
check(helper.protected_reason("mousepad") is None, "Polonic: helper allows an ordinary app (mousepad)")

# -- the Store's own (cheap) check on the real dpkg database
src = open(STORE, encoding="utf-8").read()
start = src.index("PROTECTED_APT = re.compile(")
end = src.index("class GetButton")
ns = {"re": re, "subprocess": subprocess, "functools": __import__("functools")}
exec(src[start:end], ns)
if shutil.which("dpkg-query") and subprocess.run(["dpkg-query", "-W", "dpkg"], capture_output=True).returncode == 0:
    check(ns["apt_protected"]("dpkg"), "Store locks dpkg (Essential)")
for name in ("gdm3", "gnome-shell", "ubuntu-session", "linux-image-generic", "network-manager"):
    check(ns["apt_protected"](name), f"Store locks {name}")
for name in ("lightdm", "lightdm-gtk-greeter", "sddm", "xfce4-session", "xfce4-panel", "xfce4-settings",
             "xfce4-terminal", "xfce4-power-manager", "xfce4-notifyd", "xfwm4", "xfdesktop4", "xfconf", "thunar",
             "policykit-1-gnome", "plasma-desktop", "plasma-workspace", "ciorba-desktop-polonic"):
    check(ns["apt_protected"](name), f"Store locks {name}")
for name in ("mousepad", "ristretto", "galculator", "xfce4-screenshooter", "xfce4-panel-profiles",
             "xfce4-power-manager-plugins", "xfce4-taskmanager", "thunar-archive-plugin", "xfburn", "deja-dup"):
    check(not ns["apt_protected"](name), f"Store leaves {name} removable")
for name in ("vlc", "gimp", "htop", "libreoffice-writer", "transmission-gtk"):
    check(not ns["apt_protected"](name), f"Store leaves {name} removable")

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
