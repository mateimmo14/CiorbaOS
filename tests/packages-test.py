#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""Checks which CiorbaOS package owns which file (build/updates/packages.py), without dpkg.

Every overlay file has exactly one owner or is on the ISO-only list below, a Bors system keeps every file it
had in v1, moved files have Breaks and Replaces, dependencies stay inside each edition, and the exclude lists
remove exactly the other edition's files. tests/apt-smoke.sh does the parts that need dpkg and apt (CI).

Run: python3 -I tests/packages-test.py   (exit 0 = all checks passed)
"""
import argparse
import fnmatch
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
SCRIPT = ROOT / "build/updates/packages.py"
spec = importlib.util.spec_from_file_location("packages", SCRIPT)
pk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pk)

# Overlay files that no package owns: live session, installer, first boot, or edited once by the image build.
ISO_ONLY = """
    etc/apt/apt.conf.d/52ciorba-unattended etc/apt/preferences.d/ciorba-no-snap.pref
    etc/calamares/* etc/dconf/* etc/default/grub.d/ciorba.cfg etc/initramfs-tools/*
    etc/netplan/01-network-manager-all.yaml etc/polkit-1/rules.d/49-ciorba-live.rules etc/skel/*
    etc/xdg/autostart/ciorba-live-session.desktop
    usr/bin/ciorba-installer usr/share/applications/ciorba-installer.desktop
    usr/lib/ciorba/boot-status usr/lib/ciorba/calamares-modules/* usr/lib/ciorba/live-session.sh
    usr/lib/ciorba/set-default-avatar
    usr/lib/systemd/system/apt-daily*.d/* usr/lib/systemd/system/unattended-upgrades.service.d/*
    usr/lib/systemd/system/ciorba-boot-status.service usr/lib/systemd/system/*/20-ciorba-boot-status.conf
    usr/lib/systemd/system/ciorba-update-check.*
    usr/share/calamares/*
    usr/share/pixmaps/faces/ciorba-bowl.png usr/share/plymouth/themes/ciorba/*""".split()

# The table of the last v1 (1.1.0 plus the performance work). Never edit it: installed systems have these owners.
V1 = {
    "desktop": """
        usr/share/gnome-shell usr/share/gnome-session usr/share/wayland-sessions/bors.desktop
        usr/share/xsessions/bors-xorg.desktop usr/share/desktop-directories usr/lib/ciorba/rename-apps.py
        usr/lib/ciorba/langpatch.py usr/bin/ciorba-settings usr/lib/ciorba/settings
        usr/share/glib-2.0/schemas/90_ciorba.gschema.override""",
    "themes": """
        usr/share/ciorba usr/share/icons/Ciorba usr/lib/ciorba/ciorba-theme-build.py
        etc/xdg/autostart/libcanberra-login-sound.desktop""",
    "store": """
        usr/bin/ciorba-store usr/bin/ciorba-pkg-install usr/lib/ciorba/store-helper
        usr/lib/ciorba/ciorba_pkg.py usr/share/ciorba-store
        usr/share/polkit-1/actions/os.ciorba.store.policy usr/share/applications/os.ciorba.Store.desktop
        usr/share/applications/os.ciorba.PkgInstall.desktop
        usr/lib/systemd/user/ciorba-flatpak-update.service
        usr/lib/systemd/user/ciorba-flatpak-update.timer""",
    "gusturi": """
        usr/bin/ciorba-gusturi usr/lib/ciorba/ciorba_look.py usr/lib/ciorba/ciorba_theme.py
        usr/lib/ciorba/ciorba_profile.py usr/lib/ciorba/look-sync
        usr/share/applications/os.ciorba.Gusturi.desktop
        etc/xdg/autostart/ciorba-look-sync.desktop""",
    "tools": """
        etc/xdg/kitty usr/bin/ciorba usr/bin/ciorbafetch usr/bin/ciorba-info usr/bin/ciorba-clean usr/bin/ciorba-welcome
        usr/bin/ciorba-radio usr/bin/ciorba-zilei usr/bin/ciorba-cheatsheet usr/bin/ciorba-pipeta
        usr/bin/ciorba-dex usr/bin/ciorba-startup usr/bin/ciorba-upgrade
        usr/lib/ciorba/ciorba_convert.py usr/lib/ciorba/ciorba_bnr.py usr/lib/ciorba/ciorba_calendar.py
        usr/lib/ciorba/ciorba-converter-provider
        usr/lib/ciorba/ciorba_radio_data.py usr/lib/ciorba/ciorba_dex.py
        usr/lib/ciorba/ciorba_diag.py usr/lib/ciorba/ciorba_upgrade.py usr/lib/ciorba/ciorba_lowend.py
        usr/lib/ciorba/ciorba-battery-limit
        usr/share/polkit-1/actions/os.ciorba.battery.policy
        usr/share/dbus-1/services/os.ciorba.Converter.service
        usr/share/applications/os.ciorba.Radio.desktop usr/share/applications/os.ciorba.CiorbaZilei.desktop
        usr/share/applications/os.ciorba.Cheatsheet.desktop usr/share/applications/os.ciorba.Pipeta.desktop
        usr/share/applications/os.ciorba.Dex.desktop usr/share/applications/os.ciorba.Startup.desktop
        usr/share/applications/os.ciorba.Upgrade.desktop
        usr/share/icons/hicolor/48x48/apps/os.ciorba.Radio.png
        usr/share/icons/hicolor/128x128/apps/os.ciorba.Radio.png
        usr/share/icons/hicolor/256x256/apps/os.ciorba.Radio.png
        usr/share/applications/os.ciorba.About.desktop usr/share/applications/os.ciorba.Clean.desktop
        usr/share/applications/os.ciorba.Connect.desktop usr/share/applications/os.ciorba.Welcome.desktop
        etc/xdg/autostart/os.ciorba.Welcome-autostart.desktop""",
    "release": """
        usr/lib/ciorba/rebrand.sh usr/lib/ciorba/update-check usr/lib/ciorba/ciorba-snapshot
        etc/apt/apt.conf.d/99ciorba etc/apt/apt.conf.d/80ciorba-snapshot
        etc/grub.d/42_ciorba_snapshots
        usr/lib/systemd/zram-generator.conf.d/50-ciorba.conf usr/lib/sysctl.d/60-ciorba-zram.conf
        usr/lib/systemd/system/earlyoom.service.d/50-ciorba.conf
        usr/lib/systemd/system/mnt-hgfs.mount""",
}
MOVED = {  # path: (v1 owner, v2 owner)
    "usr/lib/ciorba/rename-apps.py": ("desktop", "release"),
    "usr/lib/ciorba/langpatch.py": ("desktop", "release"),
    "usr/share/applications/os.ciorba.Connect.desktop": ("tools", "desktop"),
}
ADDED = {  # files a Bors system gets from a package for the first time in v2
    "usr/lib/systemd/user/gnome-session@bors.target.d/bors.session.conf": "desktop",
    "usr/share/nautilus-python/extensions/ciorba-oala.py": "desktop",
    "usr/lib/ciorba/ciorba_session.py": "gusturi",
    "usr/lib/ciorba/set-display-manager": "release",
}
POLONIC = {
    "etc/X11/Xsession.d/96ciorba-polonic", "etc/xdg/xdg-polonic/autostart/ciorba-polonic-touchpad.desktop",
    "usr/lib/ciorba/polonic/touchpad-setup", "usr/lib/ciorba/polonic/update-notify",
    "usr/share/X11/xorg.conf.d/60-ciorba-polonic-touchpad.conf", "usr/share/xsessions/polonic.desktop",
    "usr/share/glib-2.0/schemas/91_ciorba-polonic.gschema.override",
    "usr/share/lightdm/lightdm.conf.d/60-ciorba-polonic.conf",
    "usr/share/lightdm/lightdm-gtk-greeter.conf.d/50-ciorba.conf",
}


def under(path, prefix):
    return path == prefix or path.startswith(prefix + "/")


def owners(table, path):
    return [name for name, paths in table.items() if any(under(path, p) for p in paths.split())]


def alternatives(name):
    """Depends of a component: a list of [(package, version bound), ...] alternatives."""
    return [[tuple(re.fullmatch(r"(\S+)(?: \((.+)\))?", alt.strip()).groups()) for alt in dep.split("|")]
            for dep in pk.DEPS[name].split(",")]


def closure(name, seen=None):
    """Components pulled in through the first alternative of each dependency."""
    seen = set() if seen is None else seen
    if name not in seen:
        seen.add(name)
        for (dep, _), *_ in alternatives(name):
            if dep.removeprefix("ciorba-") in pk.FILES and dep.startswith("ciorba-"):
                closure(dep.removeprefix("ciorba-"), seen)
    return seen


# Untracked files count too, so a new overlay file without an owner fails before it is committed.
overlay = [f.removeprefix("overlay/") for f in subprocess.check_output(
    ["git", "-c", f"safe.directory={ROOT}", "ls-files", "-co", "--exclude-standard", "overlay"],
    cwd=ROOT, text=True).splitlines() if os.path.lexists(ROOT / f)]

# --- one owner each ---------------------------------------------------------------------------------
owner = {}
for path in overlay:
    found, iso = owners(pk.FILES, path), any(fnmatch.fnmatchcase(path, p) for p in ISO_ONLY)
    assert len(found) + iso == 1, f"{path}: owners {found}, ISO-only list: {iso}"
    if found:
        owner[path] = found[0]
for pattern in ISO_ONLY:
    assert any(fnmatch.fnmatchcase(path, pattern) for path in overlay), f"stale ISO-only entry: {pattern}"
for name, paths in pk.FILES.items():
    for prefix in paths.split():
        assert any(under(path, prefix) for path in overlay), f"{name}: {prefix} does not exist"

# --- v1 -> v2 on a Bors system ----------------------------------------------------------------------
before = {path: owners(V1, path)[0] for path in overlay if owners(V1, path)}
for paths in V1.values():
    for prefix in paths.split():
        assert any(under(path, prefix) for path in overlay), f"v1 file is gone: {prefix}"
after = {path: name for path, name in owner.items() if name in pk.components("bors")}
assert before.keys() <= after.keys(), before.keys() - after.keys()
assert {p: after[p] for p in after.keys() - before.keys()} == ADDED, after.keys() - before.keys()
assert {p: (before[p], after[p]) for p in before if before[p] != after[p]} == MOVED
assert pk.ART == {"desktop": "gnome-shell",
                  "themes": "backgrounds ciorba ciorba-welcome gnome-background-properties icons sounds"}
for path, (old, new) in MOVED.items():
    for table in (pk.BREAKS, pk.REPLACES):
        assert f"ciorba-{old} (<< 2~)" in table[new].split(", "), (path, new)

# --- what belongs to Polonic ------------------------------------------------------------------------
polonic = {path for path, name in owner.items() if name == "desktop-polonic"}
assert POLONIC <= polonic, POLONIC - polonic
assert polonic == {p for p in overlay if "polonic" in p.lower()
                   and not any(fnmatch.fnmatchcase(p, i) for i in ISO_ONLY)} | POLONIC

# --- editions and exclude lists ---------------------------------------------------------------------
common = ["themes", "store", "gusturi", "tools", "release"]
assert pk.components("bors") == ["screensavers", "desktop"] + common
assert pk.components("polonic") == ["desktop-polonic"] + common
assert len(pk.components()) == 8


def excluded(patterns, path):
    return any(under("/" + path, p) for p in patterns)


for desktop in pk.EDITIONS:
    patterns = pk.exclude_list(desktop)
    assert patterns[:2] == ["__pycache__/", "*.pyc"]
    assert all(p.startswith("/") and not re.search(r"[*?\[]", p) for p in patterns[2:]), patterns
    dropped = {path for path in overlay if excluded(patterns, path)}
    assert dropped == {path for path, name in owner.items() if name not in pk.components(desktop)}, desktop
assert not excluded(pk.exclude_list("bors"), "usr/share/gnome-shell/extensions/x")
assert excluded(pk.exclude_list("polonic"), "usr/share/gnome-shell/extensions/bors-shell@ciorba.os/icons/x.svg")


def cli(*args):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True, cwd="/")


assert cli("--components").stdout.split() == pk.components()
assert cli("--components", "polonic").stdout.split() == pk.components("polonic")
assert cli("--exclude-list", "polonic").stdout.splitlines() == pk.exclude_list("polonic")
assert cli("--exclude-list", "plasma").returncode == 2
# "--component X" (refresh-component.sh) must reach the build, not be read as "--components".
wrong = cli("/nonexistent", "/nonexistent", "x", "", "--component", "tools")
assert wrong.returncode == 2 and "components" not in wrong.stdout and not wrong.stdout, wrong

# --- dependencies -----------------------------------------------------------------------------------
gnome = re.compile(r"gnome-shell|gnome-control-center|gdm3|mutter|nautilus")
xfce = re.compile(r"xfce|xfwm4|xfdesktop4|xfconf|thunar")
for name in pk.components():
    ours = [d for alts in alternatives(name) for d, _ in alts if d.startswith("ciorba-")]
    virtual = {v for text in pk.PROVIDES.values() for v in text.split(", ")}
    assert all(d.removeprefix("ciorba-") in pk.FILES or d in virtual for d in ours), (name, ours)
    text = pk.control(name, "2.1")
    assert text.startswith(f"Package: ciorba-{name}\nVersion: 2.1\n") and text.endswith("component\n")
    assert all(re.match(r"[A-Z][A-Za-z-]*: \S", line) for line in text.splitlines()), text
for name in ("ciorba-desktop", "ciorba-desktop-polonic"):
    assert pk.PROVIDES[name.removeprefix("ciorba-")] == "ciorba-desktop-environment"
# apt takes the first alternative, so plain "ciorba-release" keeps meaning Bors.
assert alternatives("release")[0] == [("ciorba-desktop", None), ("ciorba-desktop-environment", None)]
for name in common + ["desktop-polonic"]:
    assert not gnome.search(pk.DEPS[name]), name
for name in pk.components("bors"):
    assert not xfce.search(pk.DEPS[name]), name
assert "desktop" not in closure("desktop-polonic") and "desktop-polonic" not in closure("release")
assert "gnome-shell-extension-gsconnect" in pk.DEPS["desktop"]  # autoremove must not take it from old systems
assert "python3-gi" in pk.DEPS["themes"]

# The image installs our .debs with plain dpkg, so the lists must bring every dependency.
pulled_in = {"libglib2.0-bin"}  # by desktop packages
for desktop in pk.EDITIONS:
    listed = {line for part in ("", "-" + desktop) for line in
              (ROOT / f"build/packages{part}.list").read_text().split("\n") if line and line[0] != "#"}
    for name in pk.components(desktop):
        for (dep, _), *_ in alternatives(name):
            assert dep.startswith("ciorba-") or dep in listed | pulled_in, (desktop, name, dep)

# --- the staged packages ----------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    art = tmp / "art"
    for folder in {d for dirs in pk.ART.values() for d in dirs.split()}:
        pk.put(art, f"usr/share/{folder}/drawn.txt", "x")
        pk.put(art, f"usr/share/{folder}/__pycache__/x.pyc", "x")
    args = argparse.Namespace(art=art, version="2.0.0", codename="Perișoare", key=None)
    tracked = set(subprocess.check_output(["git", "-c", f"safe.directory={ROOT}", "ls-files", "overlay"],
                                          cwd=ROOT, text=True).splitlines())
    seen, homes = {}, {}
    for name in pk.components():
        root = tmp / name
        root.mkdir()
        pk.stage(name, root, args)
        for file in (p for p in root.rglob("*") if p.is_symlink() or p.is_file()):
            path = str(file.relative_to(root))
            assert path not in seen, f"{path}: in {seen.get(path)} and {name}"
            seen[path] = name
            assert "__pycache__" not in path and not path.endswith(".pyc"), path
            if path.startswith("usr/lib/ciorba/ciorba_") and path.endswith(".py"):
                homes[file.stem] = name
            if path.startswith("usr/bin/"):
                assert os.access(file, os.X_OK), f"not executable: {path}"
    assert {p for p in owner if "overlay/" + p in tracked} <= seen.keys()
    for path in ("usr/lib/ciorba/set-display-manager", "usr/lib/ciorba/rename-apps.py",
                 "usr/lib/ciorba/langpatch.py", "usr/lib/ciorba/rebrand.sh",
                 "usr/lib/ciorba/polonic/touchpad-setup", "usr/lib/ciorba/polonic/update-notify"):
        assert os.access(tmp / seen[path] / path, os.X_OK), f"not executable: {path}"
    # A program that imports one of our modules needs the package that ships it.
    for path, name in seen.items():
        file = tmp / name / path
        if not path.startswith(("usr/bin/", "usr/lib/ciorba/")) or file.is_symlink():
            continue
        for module in re.findall(r"^\s*(?:import|from) (ciorba_\w+)", file.read_text(errors="replace"), re.M):
            assert homes[module] in closure(name), f"{path} ({name}) imports {module} ({homes[module]})"
    schemas = "usr/share/glib-2.0/schemas/"
    assert ":ubuntu]" in (tmp / "desktop" / schemas / "90_ciorba.gschema.override").read_text()
    override = schemas + "91_ciorba-polonic.gschema.override"  # its sections already name the desktop
    assert (tmp / "desktop-polonic" / override).read_bytes() == (ROOT / "overlay" / override).read_bytes()

    # --- maintainer scripts -------------------------------------------------------------------------
    for name, text in pk.POST.items():
        subprocess.run(["sh", "-n"], input=text, text=True, check=True)
    # An upgrade must put our index.theme back after the theme script copied Yaru's.
    themes = tmp / "installed"
    for variant in ("", "-dark"):
        pk.put(themes, f"Ciorba{variant}/index.theme", "[Desktop Entry]\nName=Yaru-red\n")
    script = pk.POST["themes"].replace("/usr/share/themes", str(themes))
    script = "python3() { return 2; }\ncache() { :; }\n" + script.replace("gtk-update-icon-cache", "cache")
    setup = (ROOT / "build/chroot/setup.sh").read_text()
    wanted = re.search(r'index\.theme" <<EOF\n(.*?)\nEOF\n', setup, re.S)
    subprocess.run(["sh", "-ec", script, "postinst", "configure"], check=True)
    assert "Yaru-red\n" in (themes / "Ciorba/index.theme").read_text()  # first install: the image did it
    subprocess.run(["sh", "-ec", script, "postinst", "configure", "1.40"], check=True)
    for variant in ("", "-dark"):
        text = (themes / f"Ciorba{variant}/index.theme").read_text()
        assert f"\nName=Ciorba{variant}\n" in text and f"\nGtkTheme=Ciorba{variant}\n" in text, text
        if wanted:  # setup.sh writes the same file in the image
            assert text == wanted[1].replace("$variant", variant) + "\n", "setup.sh and the postinst differ"

# The scripts read the component names from packages.py instead of keeping their own copy.
for script in ("build/updates/repository.sh", "build/updates/refresh-component.sh", "tests/apt-smoke.sh"):
    text = (ROOT / script).read_text()
    assert "packages.py" in text and "--components" in text, script
    subprocess.run(["bash", "-n", str(ROOT / script)], check=True)

print("packages-test: OK")
