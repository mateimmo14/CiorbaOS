#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# CiorbaOS Calamares job: install the extra desktop, the app preset and the extra apps picked in the installer,
# then set the login session and automatic login.
#
# Why our own job instead of Calamares' stock `packages` module? The stock module treats a
# failed install as fatal, and this step runs AFTER the disk was partitioned and copied. A
# flaky Wi-Fi must never leave someone with a half-installed system just because they ticked
# VLC. So here every failure is logged and skipped; the apps that did not make it are listed
# in /var/lib/ciorba/apps-not-installed and "Bun venit" offers to retry them in Ciorba Store.
#
# An extra desktop is added by store-helper, which works completely or puts the packages back, so the ISO's own
# desktop is always there to log in to. A failed one is noted as "desktop:<id>"; Bun venit retries it the same way.
#
# Inputs (Calamares global storage, written by the packagechooser instances and the users page):
#   packagechooser_presets  one preset id            e.g. "birou"
#   packagechooser_apps     comma-separated app ids  e.g. "vlc,gimp,drivers"
#   packagechooser_desktops comma-separated ids      e.g. "polonic"
#   autoLoginUser           login name, only when automatic login is ticked
# The id -> apt packages tables live in /etc/calamares/modules/ciorbaapps.conf. An id can also carry a
# `command` (the "drivers" choice runs `ubuntu-drivers install` in the target, after the packages).
import os
import platform
import shutil
import subprocess
import time

import libcalamares
from libcalamares.utils import debug, target_env_call, warning

FALLBACK_DNS = ("1.1.1.1", "9.9.9.9")
# Small files over plain http, tried in order; the first is on the server the packages come from.
MIRROR = "archive.ubuntu.com/ubuntu" if platform.machine() == "x86_64" else "ports.ubuntu.com/ubuntu-ports"
ONLINE_URLS = (f"http://{MIRROR}/dists/noble/Release.gpg", "http://detectportal.firefox.com/success.txt",
               "http://example.com")
# In the target. Adds a desktop completely or not at all, and keeps the ISO's own session as the default one.
DESKTOP_INSTALL = ["/usr/lib/ciorba/store-helper", "desktop-install"]
DESKTOP_DONE = (0, 4)  # 4: installed, but the login settings could not be updated
SET_LOGIN = "/usr/lib/ciorba/set-display-manager"
status = "Se adaugă aplicațiile alese…"


def pretty_name():
    return "Se adaugă aplicațiile alese"


def pretty_status_message():
    return status


def _expand(table, ident, seen=()):
    """Packages for one id; entries may be a list or {include: [ids...], packages: [...]}."""
    entry = table.get(ident)
    if entry is None or ident in seen:
        return []
    if isinstance(entry, list):
        return list(entry)
    pkgs = list(entry.get("packages", []))
    for sub in entry.get("include", []):
        pkgs += _expand(table, sub, seen + (ident,))
    return pkgs


def chosen_packages(gs, cfg):
    pkgs = []
    for key, table_name in (("packagechooser_presets", "presets"), ("packagechooser_apps", "apps")):
        value = gs.value(key) or ""
        for ident in (i.strip() for i in str(value).split(",")):
            if ident:
                pkgs += _expand(cfg.get(table_name, {}), ident)
    seen, out = set(), []
    for p in pkgs:  # unique, keep order
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def chosen_commands(gs, cfg):
    """[(id, argv, marker)] for the chosen ids whose table entry has a `command` (e.g. the drivers option)."""
    out = []
    for key, table_name in (("packagechooser_presets", "presets"), ("packagechooser_apps", "apps")):
        table = cfg.get(table_name, {})
        for ident in (i.strip() for i in str(gs.value(key) or "").split(",")):
            entry = table.get(ident)
            if isinstance(entry, dict) and entry.get("command"):
                out.append((ident, [str(a) for a in entry["command"]], str(entry.get("marker") or ident)))
    return out


def _host_nameservers():
    for src in ("/run/systemd/resolve/resolv.conf", "/etc/resolv.conf"):
        try:
            with open(src, encoding="utf-8") as f:
                ns = [ln.split()[1] for ln in f if ln.startswith("nameserver") and len(ln.split()) > 1]
        except OSError:
            continue
        ns = [n for n in ns if not n.startswith("127.")]
        if ns:
            return ns
    return list(FALLBACK_DNS)


class TargetDns:
    """The unpacked system's /etc/resolv.conf points at systemd-resolved's stub, which does not exist
    inside the chroot. Swap in a plain file with the live session's real DNS servers, then put it back."""

    def __init__(self, root):
        self.path = os.path.join(root, "etc/resolv.conf")
        self.saved = None

    def __enter__(self):
        if os.path.islink(self.path):
            self.saved = ("link", os.readlink(self.path))
            os.remove(self.path)
        elif os.path.exists(self.path):
            self.saved = ("file", self.path + ".ciorba-bak")
            shutil.move(self.path, self.saved[1])
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                f.write("".join(f"nameserver {n}\n" for n in _host_nameservers()))
        except OSError:
            self.__exit__()  # never leave the installed system without its own resolv.conf
            raise
        return self

    def __exit__(self, *_exc):
        try:
            os.remove(self.path)
        except OSError:
            pass
        if self.saved and self.saved[0] == "link":
            os.symlink(self.saved[1], self.path)
        elif self.saved:
            shutil.move(self.saved[1], self.path)
        return False


APT = ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "-q", "-y", "--no-install-recommends",
       "-o", "Dpkg::Options::=--force-confdef", "-o", "Dpkg::Options::=--force-confold", "install"]


def _edition(root, cfg):
    """The desktop this ISO was built with."""
    try:
        with open(os.path.join(root, "etc/ciorba/edition"), encoding="utf-8") as f:
            for line in f:
                key, _, value = line.strip().partition("=")
                if key == "DESKTOP" and value.strip("\"'") in cfg.get("desktops", {}):
                    return value.strip("\"'")
    except OSError:
        pass
    return "bors"


def chosen_desktops(gs, cfg, edition):
    ids = [i.strip() for i in str(gs.value("packagechooser_desktops") or "").split(",")]
    return [i for i in dict.fromkeys(ids) if i in cfg.get("desktops", {}) and i != edition]


def _installed(root):
    """Names of the packages that are completely installed in the target."""
    names, name = set(), None
    try:
        with open(os.path.join(root, "var/lib/dpkg/status"), encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("Package: "):
                    name = line[9:].strip()
                elif line.startswith("Status: ") and line.split()[-1] == "installed":
                    names.add(name)
    except OSError:
        pass
    return names


def _say(text, progress):
    global status
    status = text
    libcalamares.job.setprogress(progress)


def _online():
    """Is there internet right now? Calamares' own `hasInternet` is from when the installer was opened, so it is
    not used. Gives up after about a minute; without a network it takes a few seconds."""
    for attempt in range(2):
        if attempt:
            time.sleep(5)
        for url in ONLINE_URLS:
            try:
                if subprocess.run(["curl", "-fsS", "-m", "8", "-o", "/dev/null", url],
                                  stdin=subprocess.DEVNULL, timeout=10).returncode == 0:
                    return True
            except subprocess.TimeoutExpired:
                pass
            except OSError as error:
                warning(f"ciorbaapps: cannot test the network, trying anyway: {error}")
                return True
    return False


def _install(gs, cfg, root, desktops, pkgs, cmds, steam, missing):
    """Install everything chosen. `missing` starts full and loses each thing that made it."""
    if steam and target_env_call(["dpkg", "--add-architecture", "i386"]) != 0:
        warning("ciorbaapps: could not enable i386 for Steam")
    _say("Se verifică internetul…", 0.02)
    if not _online():
        warning("ciorbaapps: no internet, skipping: " + " ".join(missing))
        return

    with TargetDns(root):
        for n, ident in enumerate(desktops):
            _say(f"Se instalează {cfg['desktops'][ident]}…", 0.05 + 0.35 * n / len(desktops))
            result = target_env_call(DESKTOP_INSTALL + [ident])
            if result in DESKTOP_DONE:
                missing.remove("desktop:" + ident)
            if result != 0:
                warning(f"ciorbaapps: desktop '{ident}': store-helper returned {result}")
        target_env_call(["apt-get", "-q", "update"])
        # one big transaction first (fast); if it fails, fall back to one package at a time
        start = 0.4 if desktops else 0.1
        _say("Se adaugă aplicațiile alese…", start)
        if pkgs and target_env_call(APT + pkgs) == 0:
            for pkg in pkgs:
                missing.remove(pkg)
        elif pkgs:
            warning("ciorbaapps: bulk install failed, trying one by one")
            for n, pkg in enumerate(pkgs, 1):
                if target_env_call(APT + [pkg]) == 0:
                    missing.remove(pkg)
                libcalamares.job.setprogress(start + (0.9 - start) * n / len(pkgs))
        libcalamares.job.setprogress(0.9)
        # commands (proprietary drivers): last, so a broken driver build can never block the apps above
        for ident, argv, marker in cmds:
            if target_env_call(["env", "DEBIAN_FRONTEND=noninteractive"] + argv) == 0:
                missing.remove(marker)
            else:
                warning(f"ciorbaapps: '{ident}' ({' '.join(argv)}) failed")
        libcalamares.job.setprogress(1.0)


def run():
    gs = libcalamares.globalstorage
    cfg = libcalamares.job.configuration
    root = gs.value("rootMountPoint")
    edition = _edition(root, cfg)
    special = cfg.get("editions", {}).get(edition, {})
    replace = special.get("replace", {})
    pkgs = [replace.get(p, p) for p in chosen_packages(gs, cfg)] + special.get("always", [])
    presets = set((gs.value("packagechooser_presets") or "").split(","))
    if presets & {"dezvoltator", "complet"}:
        # The verified editor is on the ISO, even if the network is down.
        for command in (["mkdir", "-p", "/opt"], ["mv", "-T", "/usr/share/calamares/ciorba-editor", "/opt/ciorba-editor"],
                        ["install", "-Dm755", "/usr/share/calamares/ciorba-nvim", "/usr/local/bin/nvim"]):
            if target_env_call(command) != 0:
                return ("Instalarea Neovim a eșuat", "Verifică spațiul liber și integritatea imaginii de instalare.")
    steam = bool(presets & {"jocuri", "complet"}) and platform.machine() == "x86_64"
    if steam:
        pkgs += ["steam-installer", "wine32:i386"]
    present = _installed(root)
    pkgs = [p for p in pkgs if p not in present]
    cmds = chosen_commands(gs, cfg)
    desktops = chosen_desktops(gs, cfg, edition)
    missing = ["desktop:" + d for d in desktops] + pkgs + [marker for _i, _c, marker in cmds]
    # Calamares treats an exception here as a failed installation, so nothing below may escape.
    try:
        if missing:
            _install(gs, cfg, root, desktops, pkgs, cmds, steam, missing)
        else:
            debug("ciorbaapps: nothing extra was chosen")
    except Exception as error:
        warning(f"ciorbaapps: stopped early: {error!r}")
    # Outside every early return above: automatic login must work offline and without extra apps.
    user = gs.value("autoLoginUser")
    try:
        if user and target_env_call([SET_LOGIN, "--autologin", str(user)]) != 0:
            warning("ciorbaapps: could not set automatic login")
    except Exception as error:
        warning(f"ciorbaapps: login settings failed: {error!r}")
    if missing:
        warning("ciorbaapps: could not install: " + " ".join(missing))
        try:
            _remember(root, missing)
        except OSError as error:
            warning(f"ciorbaapps: could not write the note for Bun venit: {error}")
    return None


def _remember(root, pkgs):
    """Leave a note for Bun venit so the user can finish the job from Ciorba Store (or Drivere:
    the line "drivere" is not a package, it stands for the proprietary-drivers option; "desktop:<id>" is an
    extra desktop)."""
    d = os.path.join(root, "var/lib/ciorba")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "apps-not-installed"), "w", encoding="utf-8") as f:
        f.write("\n".join(pkgs) + "\n")
