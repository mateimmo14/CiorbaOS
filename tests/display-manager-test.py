#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""set-display-manager and set-default-avatar against fake roots. Stdlib only; macOS and Linux."""
import configparser
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

LIB = Path(__file__).resolve().parents[1] / "overlay/usr/lib/ciorba"
SCRIPT, AVATAR = LIB / "set-display-manager", LIB / "set-default-avatar"
DAEMONS = {"gdm3": "usr/sbin/gdm3", "sddm": "usr/bin/sddm", "lightdm": "usr/sbin/lightdm"}
DEFAULT = "etc/X11/default-display-manager"
LINK = "etc/systemd/system/display-manager.service"
CUSTOM = "etc/gdm3/custom.conf"
LIGHTDM_AUTO = "etc/lightdm/lightdm.conf.d/70-ciorba-autologin.conf"
USER = "var/lib/AccountsService/users/ana"


def put(root, name, text="", mode=None):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    if mode:
        path.chmod(mode)


def fake(tmp, managers, current=None, debconf_ok=True):
    """A target root with these login managers; `current` is the one already active."""
    root = Path(tempfile.mkdtemp(dir=tmp))
    for name in managers:
        put(root, DAEMONS[name])
        put(root, "usr/lib/systemd/system/%s.service" % name)
    put(root, "usr/bin/debconf-set-selections",
        '#!/bin/sh\ncat >> "$CIORBA_ROOT/debconf.log"\nexit %d\n' % (0 if debconf_ok else 1), 0o755)
    put(root, "etc/passwd", "root:x:0:0::/root:/bin/bash\n"
        "ana:x:1000:1000::/home/ana:/bin/bash\n"
        "svc:x:1001:1001::/var/svc:/usr/sbin/nologin\n"
        "nobody:x:65534:65534::/:/usr/sbin/nologin\n")
    put(root, "usr/share/wayland-sessions/bors.desktop")
    put(root, "usr/share/xsessions/polonic.desktop")
    put(root, "usr/share/pixmaps/faces/ciorba-bowl.png", "png")
    if current:
        daemon = "/" + DAEMONS[current]
        put(root, DEFAULT, daemon + "\n")
        (root / LINK).parent.mkdir(parents=True, exist_ok=True)
        os.symlink("/lib/systemd/system/%s.service" % current, root / LINK)
    return root


def run(root, *args, script=SCRIPT):
    command = [sys.executable, str(script)] if script == SCRIPT else ["sh", str(script)]
    return subprocess.run(command + list(args), capture_output=True, text=True,
                          env=dict(os.environ, CIORBA_ROOT=str(root)))


def ok(root, *args):
    result = run(root, *args)
    assert result.returncode == 0 and not result.stderr, (args, result.stderr)


def snapshot(root):
    return {str(p.relative_to(root)): (os.readlink(p) if p.is_symlink() else
                                       (p.read_bytes(), stat.S_IMODE(p.stat().st_mode),
                                        p.stat().st_mtime_ns))
            for p in root.rglob("*") if p.is_symlink() or p.is_file()}


def keyfile(root, name):
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    parser.read_string((root / name).read_text())
    return {section: dict(parser[section]) for section in parser.sections()}


def check_manager(root, name):
    assert (root / DEFAULT).read_text() == "/%s\n" % DAEMONS[name]
    assert os.readlink(root / LINK) == "/lib/systemd/system/%s.service" % name


with tempfile.TemporaryDirectory() as tmp:
    # Rows of design 8.3: (ISO's managers, after adding, expected, session)
    rows = [("gdm3", ["gdm3"], "gdm3", "bors"),
            ("gdm3", ["gdm3"], "gdm3", "bors"),           # Bors + Polonic (no lightdm added)
            ("gdm3", ["gdm3", "lightdm"], "gdm3", "bors"),
            ("lightdm", ["lightdm"], "lightdm", "polonic"),
            ("lightdm", ["lightdm", "gdm3"], "gdm3", "polonic"),
            ("lightdm", ["lightdm", "sddm"], "sddm", "polonic"),
            ("sddm", ["sddm", "gdm3", "lightdm"], "gdm3", "bors")]
    for before, managers, expected, session in rows:
        root = fake(tmp, managers, current=before)
        ok(root, "--session", session)
        check_manager(root, expected)
        assert keyfile(root, USER) == {"User": {"Session": session, "XSession": session,
                                                "SystemAccount": "false"}}
        assert stat.S_IMODE((root / USER).stat().st_mode) == 0o600
        assert not (root / "var/lib/AccountsService/users/svc").exists()
        assert not (root / CUSTOM).exists() and not (root / LIGHTDM_AUTO).exists()
        if len(managers) > 1:
            log = (root / "debconf.log").read_text().splitlines()
            assert log == ["%s shared/default-x-display-manager select %s" % (expected, expected)]
        state = snapshot(root)
        ok(root, "--session", session)
        after = snapshot(root)
        state.pop("debconf.log", None), after.pop("debconf.log", None)
        assert state == after, managers

    # A plain Bors install is left exactly as it is: nothing written, debconf not called.
    for unit in ("/lib/systemd/system/gdm3.service", "/usr/lib/systemd/system/gdm3.service"):
        root = fake(tmp, ["gdm3"], current="gdm3")
        (root / LINK).unlink()
        os.symlink(unit, root / LINK)
        state = snapshot(root)
        ok(root)
        assert snapshot(root) == state

    # Autologin: custom.conf keeps everything else, running twice adds nothing.
    original = ("# GDM configuration storage\n\n[daemon]\n#WaylandEnable=false\n"
                "#  AutomaticLogin = user1\nAutomaticLoginEnable = false\nAutomaticLogin = old\n"
                "\n[security]\nX=1\n\n[debug]\n#Enable=true\n")
    root = fake(tmp, ["gdm3", "lightdm"], current="lightdm")
    put(root, CUSTOM, original)
    ok(root, "--autologin", "ana")
    text = (root / CUSTOM).read_text()
    kept = [line for line in original.splitlines() if not line.startswith("AutomaticLogin")]
    added = ["AutomaticLoginEnable=true", "AutomaticLogin=ana"]
    assert sorted(text.splitlines()) == sorted(kept + added)
    assert keyfile(root, CUSTOM)["daemon"] == {"AutomaticLoginEnable": "true", "AutomaticLogin": "ana"}
    assert not (root / LIGHTDM_AUTO).exists() and not (root / USER).exists()
    ok(root, "--autologin", "ana")
    assert (root / CUSTOM).read_text() == text

    for existing in (None, "[security]\nX=1"):
        root = fake(tmp, ["gdm3"], current="gdm3")
        if existing:
            put(root, CUSTOM, existing)
        ok(root, "--autologin", "ana")
        assert keyfile(root, CUSTOM)["daemon"]["AutomaticLogin"] == "ana"
        assert not existing or keyfile(root, CUSTOM)["security"] == {"X": "1"}

    root = fake(tmp, ["lightdm"], current="lightdm")
    ok(root, "--session", "polonic", "--autologin", "ana")
    assert keyfile(root, LIGHTDM_AUTO) == {"Seat:*": {"autologin-user": "ana",
                                                      "autologin-user-timeout": "0"}}
    assert not (root / CUSTOM).exists()

    root = fake(tmp, ["sddm"], current="sddm")
    assert run(root, "--autologin", "ana").returncode == 1
    ok(root, "--session", "polonic", "--autologin", "ana")
    assert keyfile(root, "etc/sddm.conf.d/70-ciorba-autologin.conf") == {
        "Autologin": {"User": "ana", "Session": "polonic"}}

    # Both scripts, either order, keep each other's keys and any other group.
    other = "[User]\nLanguage=ro_RO.UTF-8\nSessionType=wayland\n\n[InputSource0]\nxkb=ro\n"
    for existing in (None, other):
        for order in (("avatar", "session"), ("session", "avatar")):
            root = fake(tmp, ["lightdm"], current="lightdm")
            if existing:
                put(root, USER, existing, 0o600)
            for step in order + order:
                if step == "avatar":
                    assert run(root, script=AVATAR).returncode == 0
                else:
                    ok(root, "--session", "polonic")
            data = keyfile(root, USER)
            user = data["User"]
            assert user["Session"] == user["XSession"] == "polonic" and "SessionType" not in user
            assert user["Icon"] == "/var/lib/AccountsService/icons/ana"
            assert (root / USER).read_text().count("Icon=") == 1
            if existing:
                assert user["Language"] == "ro_RO.UTF-8" and data["InputSource0"] == {"xkb": "ro"}
    root = fake(tmp, ["gdm3"])
    put(root, USER, "[InputSource0]\nxkb=ro\n")
    assert run(root, script=AVATAR).returncode == 0
    assert keyfile(root, USER)["User"]["Icon"].endswith("/ana")

    # No state yet, and a failing debconf: the manager is still switched, the error reported.
    root = fake(tmp, ["lightdm"])
    ok(root)
    check_manager(root, "lightdm")
    root = fake(tmp, ["gdm3", "lightdm"], current="lightdm", debconf_ok=False)
    result = run(root)
    assert result.returncode == 1 and "debconf" in result.stderr
    check_manager(root, "gdm3")

    # Refusals change nothing.
    root = fake(tmp, ["gdm3", "lightdm"], current="lightdm")
    state = snapshot(root)
    for args in (["--session", "xfce"], ["--session", "../polonic"], ["--autologin", ""],
                 ["--autologin", "root"], ["--autologin", "svc"], ["--autologin", "bob"],
                 ["--autologin", "ana\nAutomaticLogin=root"], ["--autologin", "../ana"]):
        result = run(root, *args)
        assert result.returncode != 0 and result.stderr, args
        assert snapshot(root) == state, args

    # A session that is not installed is not saved; the login manager is still set.
    (root / "usr/share/xsessions/polonic.desktop").unlink()
    result = run(root, "--session", "polonic")
    assert result.returncode == 1 and "not installed" in result.stderr
    check_manager(root, "gdm3")
    assert not (root / USER).exists()

    # Nothing installed (a leftover file without its unit does not count).
    root = fake(tmp, [], current="gdm3")
    put(root, DAEMONS["lightdm"])
    state = snapshot(root)
    result = run(root, "--session", "bors", "--autologin", "ana")
    assert result.returncode == 1 and "no login manager" in result.stderr
    assert snapshot(root) == state

    # Leftovers of a login manager that dpkg does not call installed are never chosen.
    status = "var/lib/dpkg/status"
    entry = "Package: %s\nStatus: install ok %s\nPriority: optional\nDescription: x\n more\n\n"
    for state in ("half-configured", "half-installed", "unpacked", "config-files", None):
        root = fake(tmp, ["lightdm", "gdm3"], current="gdm3")
        put(root, status, (entry % ("gdm3", state) if state else "") + entry % ("lightdm", "installed"))
        ok(root, "--session", "polonic")
        check_manager(root, "lightdm")
    put(root, status, entry % ("gdm3", "installed") + entry % ("lightdm", "installed"))
    ok(root)
    check_manager(root, "gdm3")
    for text in (None, ""):  # no usable database: decide by the files, as before
        root = fake(tmp, ["lightdm", "gdm3"], current="lightdm")
        if text is not None:
            put(root, status, text)
        ok(root)
        check_manager(root, "gdm3")

    # A masked display manager stays masked.
    root = fake(tmp, ["gdm3"])
    (root / LINK).parent.mkdir(parents=True)
    os.symlink("/dev/null", root / LINK)
    assert run(root).returncode == 1 and os.readlink(root / LINK) == "/dev/null"

    assert not list(Path(tmp).rglob("*.ciorba-new"))

assert os.access(SCRIPT, os.X_OK) and os.access(AVATAR, os.X_OK)
print("display-manager-test: OK")
