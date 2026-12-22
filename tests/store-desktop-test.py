#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""`store-helper desktop-install` against a fake system: no root, no apt, nothing is installed.

    python3 -I tests/store-desktop-test.py
"""
import contextlib
import importlib.machinery
import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
import types
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "overlay/usr/lib/ciorba/store-helper"
loader = importlib.machinery.SourceFileLoader("store_helper", str(PATH))
helper = importlib.util.module_from_spec(importlib.util.spec_from_loader("store_helper", loader))
loader.exec_module(helper)

OLD = {"dpkg": "installed", "bash": "installed"}


class System:
    """Answers the commands. `fail` names the step that goes wrong."""

    def __init__(self, tmp, edition="polonic", fail=None, candidate="(none)", free=50 * 1024**3):
        self.tmp, self.fail, self.version, self.free = Path(tmp), fail, candidate, free
        self.calls = []
        self.status(OLD)
        (self.tmp / "edition").write_text(f"DESKTOP={edition}\n")
        (self.tmp / "note").write_text("vlc\ndesktop:bors\ndesktop:polonic\n")
        for ident, names in (("bors", "gdm3\n\ngnome-shell\n# --- iso only ---   (note)\nwine\n"),
                             ("polonic", "thunar\n# --- iso only ---\nlightdm\n")):
            folder = self.tmp / "desktops" / ident
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "packages.list").write_text("# comment\n" + names)
            (folder / "session.deb").touch()

    def status(self, states):
        (self.tmp / "status").write_text("\n".join(
            f"Package: {n}\nPriority: optional\nStatus: install ok {s}\nVersion: 1\n" for n, s in states.items()))

    def call(self, cmd, **_kwargs):
        self.calls.append(cmd)
        if cmd[:2] == ["dpkg", "--compare-versions"]:
            return 0 if float(cmd[2]) > float(cmd[4]) else 1
        if "--download-only" in cmd:
            return 100 if self.fail == "download" else 0
        if cmd[0] == "apt-get" and "install" in cmd and "--fix-broken" not in cmd and self.fail == "install":
            # "other" comes from another apt that ran meanwhile
            self.status({**OLD, "gdm3": "half-configured", "gnome-shell": "unpacked", "other": "installed"})
            return 100
        if cmd[0] == helper.SET_LOGIN and self.fail == "login":
            return 1
        return 0

    def run(self, cmd, **_kwargs):
        code, out = 0, ""
        if cmd[0] == "dpkg-deb":
            out = {"bors": "ciorba-desktop", "polonic": "ciorba-desktop-polonic"}[Path(cmd[-1]).parent.name] + " 2.5"
            if self.fail == "wrong deb":
                out = "evil 9"
        elif cmd[0] == "apt-cache":
            out = f"x:\n  Installed: (none)\n  Candidate: {self.version}\n"
        elif "--simulate" in cmd:
            code = 100 if self.fail == "plan" else 0
            out = "Inst gdm3 (46 Ubuntu [amd64])\nInst gnome-shell (46 Ubuntu [amd64])\nConf gdm3 (46)\n"
        return subprocess.CompletedProcess(cmd, code, out, "")

    def install(self, *args):
        space = types.SimpleNamespace(f_bavail=self.free // 4096, f_frsize=4096)
        with patch.multiple(helper, DESKTOPS_DIR=str(self.tmp / "desktops"), EDITION_FILE=str(self.tmp / "edition"),
                            NOTE=str(self.tmp / "note"), DPKG_STATUS=str(self.tmp / "status")), \
                patch.object(helper.subprocess, "call", side_effect=self.call), \
                patch.object(helper.subprocess, "run", side_effect=self.run), \
                patch.object(helper.os, "geteuid", return_value=0), \
                patch.object(helper.os, "statvfs", return_value=space), \
                contextlib.redirect_stdout(io.StringIO()):
            return helper.main(["desktop-install", *args])

    def installs(self):
        return [c for c in self.calls if "install" in c and "--fix-broken" not in c]

    def note(self):
        return (self.tmp / "note").read_text().split()


with tempfile.TemporaryDirectory() as tmp:
    # Only the two ids, exactly one, and never the system's own desktop.
    for args in ((), ("kde",), ("../bors",), ("bors", "polonic"), ("--help",), ("",), ("polonic",)):
        system = System(tmp)
        assert system.install(*args) == 2 and not system.calls, args

    # Success in both directions: download, one transaction, note, then the login settings.
    for edition, other, package, iso_only in (("polonic", "bors", "ciorba-desktop", "wine"),
                                              ("bors", "polonic", "ciorba-desktop-polonic", "lightdm")):
        system = System(tmp, edition)
        assert system.install(other) == 0
        download, real = system.installs()
        assert download[0] == "timeout" and "--download-only" in download and "--no-remove" in real
        assert real[-1] == str(Path(tmp) / "desktops" / other / "session.deb") and iso_only not in real
        assert system.calls[-1] == [helper.SET_LOGIN, "--session", edition]
        assert system.note() == ["vlc", f"desktop:{edition}"]
        assert not any("systemctl" in c or "--purge" in c for c in system.calls)
        # Our APT repo wins only with a newer version.
        for version, last in (("2.6", package), ("1.9", real[-1])):
            system = System(tmp, edition, candidate=version)
            assert system.install(other) == 0 and system.installs()[1][-1] == last

    # The note file goes away with its last line; other people's lines stay.
    system = System(tmp)
    (system.tmp / "note").write_text("desktop:bors\n")
    assert system.install("bors") == 0 and not (system.tmp / "note").exists()
    assert system.install("bors") == 0, "no note file at all is fine"

    # Installed, but the login settings failed: told apart, and not offered again.
    system = System(tmp, fail="login")
    assert system.install("bors") == helper.LOGIN_FAILED == 4 and "desktop:bors" not in system.note()

    # Refusals before dpkg starts: nothing to undo, the note stays.
    for options in ({"fail": "plan"}, {"fail": "download"}, {"fail": "wrong deb"}, {"free": 2 * 10**9}):
        system = System(tmp, **options)
        assert system.install("bors") == 1, options
        assert not any("--purge" in c or c[0] == helper.SET_LOGIN for c in system.calls), options
        assert "desktop:bors" in system.note() and len(system.installs()) == (options.get("fail") == "download")
    for bad in ("thunar-\n", "-o\nthunar\n", "thunar evil\n", "../x.deb\n", "# only a comment\n"):
        system = System(tmp)
        (system.tmp / "desktops/bors/packages.list").write_text(bad)
        assert system.install("bors") == 1 and not system.installs(), bad

    # A broken transaction: exactly the planned new packages go, then the login manager is checked again.
    system = System(tmp, fail="install")
    assert system.install("bors") == 1
    purge = [c for c in system.calls if "--purge" in c]
    assert purge == [["dpkg", "--purge", "--force-remove-reinstreq", "gdm3", "gnome-shell"]], purge
    assert system.calls[-1] == [helper.SET_LOGIN] and "desktop:bors" in system.note()

    # Without a readable package database nothing is installed, so nothing can be purged by mistake.
    system = System(tmp)
    system.status({})
    assert system.install("bors") == 1 and not system.installs()

print("store-desktop-test: OK")
