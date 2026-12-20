#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# CiorbaOS Calamares job: install the app preset and the extra apps picked in the installer.
#
# Why our own job instead of Calamares' stock `packages` module? The stock module treats a
# failed install as fatal, and this step runs AFTER the disk was partitioned and copied. A
# flaky Wi-Fi must never leave someone with a half-installed system just because they ticked
# VLC. So here every failure is logged and skipped; the apps that did not make it are listed
# in /var/lib/ciorba/apps-not-installed and "Bun venit" offers to retry them in Ciorba Store.
#
# Inputs (Calamares global storage, written by the two packagechooser instances):
#   packagechooser_presets  one preset id            e.g. "birou"
#   packagechooser_apps     comma-separated app ids  e.g. "vlc,gimp,drivers"
# The id -> apt packages tables live in /etc/calamares/modules/ciorbaapps.conf. An id can also carry a
# `command` (the "drivers" choice runs `ubuntu-drivers install` in the target, after the packages).
import os
import platform
import shutil

import libcalamares
from libcalamares.utils import debug, target_env_call, warning

FALLBACK_DNS = ("1.1.1.1", "9.9.9.9")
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
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("".join(f"nameserver {n}\n" for n in _host_nameservers()))
        return self

    def __exit__(self, *exc):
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


def run():
    gs = libcalamares.globalstorage
    cfg = libcalamares.job.configuration
    root = gs.value("rootMountPoint")
    pkgs = chosen_packages(gs, cfg) + ["ciorba-screensavers"]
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
    cmds = chosen_commands(gs, cfg)
    if not pkgs and not cmds:
        debug("ciorbaapps: nothing extra was chosen")
        return None
    if steam and target_env_call(["dpkg", "--add-architecture", "i386"]) != 0:
        warning("ciorbaapps: could not enable i386 for Steam")
    if not gs.value("hasInternet"):
        warning("ciorbaapps: no internet, skipping: " + " ".join(pkgs + [m for _i, _c, m in cmds]))
        _remember(root, pkgs + [m for _i, _c, m in cmds])
        return None

    failed = []
    with TargetDns(root):
        target_env_call(["apt-get", "-q", "update"])
        # one big transaction first (fast); if it fails, fall back to one package at a time
        libcalamares.job.setprogress(0.1)
        if pkgs and target_env_call(APT + pkgs) != 0:
            warning("ciorbaapps: bulk install failed, trying one by one")
            for n, pkg in enumerate(pkgs, 1):
                if target_env_call(APT + [pkg]) != 0:
                    failed.append(pkg)
                libcalamares.job.setprogress(0.1 + 0.8 * n / len(pkgs))
        libcalamares.job.setprogress(0.9)
        # commands (proprietary drivers): last, so a broken driver build can never block the apps above
        for ident, argv, marker in cmds:
            if target_env_call(["env", "DEBIAN_FRONTEND=noninteractive"] + argv) != 0:
                warning(f"ciorbaapps: '{ident}' ({' '.join(argv)}) failed")
                failed.append(marker)
        libcalamares.job.setprogress(1.0)
    if failed:
        warning("ciorbaapps: could not install: " + " ".join(failed))
        _remember(root, failed)
    return None


def _remember(root, pkgs):
    """Leave a note for Bun venit so the user can finish the job from Ciorba Store (or Drivere:
    the line "drivere" is not a package, it stands for the proprietary-drivers option)."""
    d = os.path.join(root, "var/lib/ciorba")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "apps-not-installed"), "w", encoding="utf-8") as f:
        f.write("\n".join(pkgs) + "\n")
