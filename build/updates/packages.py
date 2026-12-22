#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""Build Piper's Architecture: all packages from a full checkout and rendered art."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]

# Only CiorbaOS-owned paths. Leave Ubuntu files, live boot setup and Calamares to the ISO.
# This is also the only place that says which file belongs to which desktop edition (see EDITIONS).
# When a path moves to another component, add the old owner to BREAKS and REPLACES (tests/packages-test.py).
FILES = {
    "screensavers": "",
    "desktop": """
        usr/share/gnome-shell usr/share/gnome-session usr/share/wayland-sessions/bors.desktop
        usr/share/xsessions/bors-xorg.desktop usr/share/desktop-directories
        usr/lib/systemd/user/gnome-session@bors.target.d/bors.session.conf
        usr/bin/ciorba-settings usr/lib/ciorba/settings
        usr/share/applications/os.ciorba.Connect.desktop
        usr/share/nautilus-python/extensions/ciorba-oala.py
        usr/share/glib-2.0/schemas/90_ciorba.gschema.override""",
    "desktop-polonic": """
        usr/share/xsessions/polonic.desktop etc/xdg/xdg-polonic etc/X11/Xsession.d/96ciorba-polonic
        usr/share/X11/xorg.conf.d/60-ciorba-polonic-touchpad.conf usr/lib/ciorba/polonic
        usr/share/lightdm/lightdm.conf.d/60-ciorba-polonic.conf
        usr/share/lightdm/lightdm-gtk-greeter.conf.d/50-ciorba.conf
        usr/share/glib-2.0/schemas/91_ciorba-polonic.gschema.override""",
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
        usr/bin/ciorba-gusturi usr/lib/ciorba/ciorba_look.py usr/lib/ciorba/ciorba_session.py
        usr/lib/ciorba/ciorba_theme.py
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
        usr/share/applications/os.ciorba.Welcome.desktop
        etc/xdg/autostart/os.ciorba.Welcome-autostart.desktop""",
    "release": """
        usr/lib/ciorba/rebrand.sh usr/lib/ciorba/update-check usr/lib/ciorba/ciorba-snapshot
        usr/lib/ciorba/rename-apps.py usr/lib/ciorba/langpatch.py usr/lib/ciorba/set-display-manager
        etc/apt/apt.conf.d/99ciorba etc/apt/apt.conf.d/80ciorba-snapshot
        etc/grub.d/42_ciorba_snapshots
        usr/lib/systemd/zram-generator.conf.d/50-ciorba.conf usr/lib/sysctl.d/60-ciorba-zram.conf
        usr/lib/systemd/system/earlyoom.service.d/50-ciorba.conf
        usr/lib/systemd/system/mnt-hgfs.mount""",
}
ART = {
    "desktop": "gnome-shell",
    "themes": "backgrounds ciorba ciorba-welcome gnome-background-properties icons sounds",
}
# Components that only one desktop edition needs. Everything else is common to all editions.
EDITIONS = {
    "bors": ["desktop", "screensavers"],
    "polonic": ["desktop-polonic"],
}
DEPS = {
    "screensavers": "mpv",
    "desktop": "gnome-shell, gnome-control-center, libglib2.0-bin, gir1.2-soup-3.0, ciorba-store, tesseract-ocr, tesseract-ocr-ron, ciorba-default-wallpapers, gnome-shell-extension-gsconnect",
    "desktop-polonic": "xfce4-session, xfce4-panel, xfwm4, xfdesktop4, xfce4-settings, xfconf, xfce4-appfinder, "
                       "xfce4-notifyd, xfce4-power-manager, xfce4-power-manager-plugins, xfce4-pulseaudio-plugin, "
                       "xfce4-whiskermenu-plugin, xfce4-xkb-plugin, xfce4-screensaver, xfce4-screenshooter, "
                       "xfce4-terminal, thunar, thunar-volman, xcape, xinput, policykit-1-gnome, libnotify-bin, "
                       "libglib2.0-bin, python3, ciorba-store, ciorba-themes (>= 2~)",
    "store": "python3, python3-gi, gir1.2-adw-1, pkexec, ciorba-gusturi (>= 2~)",
    "gusturi": "python3, python3-gi, gir1.2-adw-1",
    "tools": "ciorba-gusturi (>= 2~), python3, xdg-utils, mpv",
    "themes": "python3, python3-gi, yaru-theme-gtk, gnome-session-canberra",
    "release": "ciorba-desktop | ciorba-desktop-environment, ciorba-themes, ciorba-store, ciorba-gusturi, ciorba-tools, ca-certificates, systemd-zram-generator, earlyoom",
}
RECOMMENDS = {
    "desktop": "ciorba-screensavers",
}
# Virtual packages: ciorba-desktop needs the default wallpapers that ciorba-themes ships. An old themes package
# does not provide the name, so apt must upgrade it together with the desktop.
PROVIDES = {
    "themes": "ciorba-default-wallpapers",
    "desktop": "ciorba-desktop-environment",
    "desktop-polonic": "ciorba-desktop-environment",
}
# Files that changed owner in v2. Every v1 component was 1.<n>, so (<< 2~) covers them all and stays valid.
BREAKS = REPLACES = {
    "desktop": "ciorba-tools (<< 2~)",
    "release": "ciorba-desktop (<< 2~)",
}
POST = {
    "desktop": """glib-compile-schemas --strict /usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas
glib-compile-schemas /usr/share/glib-2.0/schemas
""",
    "desktop-polonic": "glib-compile-schemas /usr/share/glib-2.0/schemas\n",
    # The theme script copies Yaru-red's index.theme, so write ours again (same text as chroot/setup.sh).
    "themes": """if [ -n "${2:-}" ]; then
    python3 /usr/lib/ciorba/ciorba-theme-build.py || [ "$?" = 2 ]
    for variant in "" -dark; do
        cat > "/usr/share/themes/Ciorba$variant/index.theme" <<EOF
[Desktop Entry]
Type=X-GNOME-Metatheme
Name=Ciorba$variant
Comment=The CiorbaOS theme (Yaru-red, simmered)

[X-GNOME-Metatheme]
GtkTheme=Ciorba$variant
MetacityTheme=Yaru
IconTheme=Ciorba
CursorTheme=DMZ-White
CursorSize=24
EOF
    done
    gtk-update-icon-cache -f -t /usr/share/icons/Ciorba || true
fi
""",
    # Upgraded systems get zram and the earlyoom options without a reboot; never fatal.
    "release": """/usr/lib/ciorba/rebrand.sh
if [ -d /run/systemd/system ]; then
    systemctl daemon-reload || true
    systemctl try-restart earlyoom.service || true
    /usr/lib/systemd/systemd-sysctl 60-ciorba-zram.conf || true
    systemctl start --no-block dev-zram0.swap || true
fi
""",
}


def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={ROOT}", *args], cwd=ROOT, text=True).strip()


def put(root, name, text, mode=0o644):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(mode)


def release(root, args):
    put(root, "usr/lib/ciorba/release.env", f'OS_VERSION="{args.version}"\nOS_CODENAME="{args.codename}"\n')
    if not args.key:
        return  # PR builds have no publishing credentials or repository.
    key = args.key.read_text().strip()
    if not key.startswith("-----BEGIN PGP PUBLIC KEY BLOCK-----") or "PRIVATE KEY" in key:
        raise ValueError("Expected an ASCII-armored public key")
    put(root, "usr/share/keyrings/ciorba.asc", key + "\n")
    put(root, "etc/apt/sources.list.d/ciorba.sources", """Types: deb
URIs: https://os.ciorba.me/apt/
Suites: stable
Components: main
Architectures: amd64 arm64
Signed-By: /usr/share/keyrings/ciorba.asc
""")
    put(root, "etc/apt/preferences.d/ciorba.pref", """Package: ciorba-*
Pin: origin os.ciorba.me
Pin-Priority: 600

Package: *
Pin: origin os.ciorba.me
Pin-Priority: -1
""")


def components(desktop=None):
    """Every component, or only those one edition needs."""
    other = {c for d, names in EDITIONS.items() if desktop and d != desktop for c in names}
    return [name for name in FILES if name not in other]


def exclude_list(desktop):
    """rsync patterns for overlay/ and the rendered art: what only other editions use, and Python caches."""
    paths = []
    for name in FILES:
        if name not in components(desktop):
            paths += FILES[name].split() + ["usr/share/" + d for d in ART.get(name, "").split()]
    return ["__pycache__/", "*.pyc"] + ["/" + p for p in dict.fromkeys(paths)]


def control(name, version):
    fields = [f"Package: ciorba-{name}", f"Version: {version}", "Architecture: all",
              "Maintainer: CiorbaOS <maintainers@ciorba.me>", "Section: misc", "Priority: optional",
              f"Depends: {DEPS[name]}"]
    for field, table in (("Recommends", RECOMMENDS), ("Provides", PROVIDES), ("Breaks", BREAKS),
                         ("Replaces", REPLACES)):
        if name in table:
            fields.append(f"{field}: {table[name]}")
    return "\n".join(fields + [f"Description: CiorbaOS {name} component"]) + "\n"


def stage(name, root, args):
    """Fill root with the component's files. Returns the inputs that decide its revision."""
    paths = ["overlay/" + p for p in FILES[name].split()]
    inputs = paths + ["build/updates/packages.py"]
    if name == "screensavers":
        inputs.append("assets/screensavers")
        destination = root / "usr/share/ciorba-screensavers"
        destination.mkdir(parents=True)
        for video in ("maramures.mp4", "carpati.mp4"):
            shutil.copyfile(ROOT / "assets/screensavers" / video, destination / video)
    if name in ART:
        inputs += ["artwork", "assets"]
        for directory in ART[name].split():
            rel = Path("usr/share") / directory
            shutil.copytree(args.art / rel, root / rel, symlinks=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for path in paths:
        # Tracked files only, so __pycache__ and other leftovers cannot get in.
        files = git("ls-files", "--", path).splitlines()
        if not files:
            raise ValueError(path)
        for file in files:
            dst = root / Path(file).relative_to("overlay")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / file, dst, follow_symlinks=False)
    if name == "desktop":
        # Match the Ubuntu-session overrides made by chroot/setup.sh.
        override = root / "usr/share/glib-2.0/schemas/90_ciorba.gschema.override"
        extra = []
        keep = False
        for line in override.read_text().splitlines():
            if line.startswith("["):
                keep = ":" not in line
                line = line.rstrip("]") + ":ubuntu]"
            if keep:
                extra.append(line)
        with override.open("a") as out:
            out.write("\n" + "\n".join(extra) + "\n")
    if name == "release":
        inputs.append("build/config.env")
        release(root, args)
    return inputs


def build(name, root, args):
    inputs = stage(name, root, args)
    # A full, fast-forward release history keeps untouched components on their previous version.
    revision = git("rev-list", "--count", "HEAD", "--", *inputs)
    version = (args.version + "+" if name == "release" else "2.") + revision
    put(root, "DEBIAN/control", control(name, version))
    if name in POST:
        put(root, "DEBIAN/postinst", "#!/bin/sh\nset -e\n" + POST[name], 0o755)
    conf = sorted("/" + str(p.relative_to(root)) for p in (root / "etc").rglob("*") if p.is_file())
    if conf:
        put(root, "DEBIAN/conffiles", "\n".join(conf) + "\n")
    os.chmod(root, 0o755)
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", root, args.out], check=True,
                   env={**os.environ, "SOURCE_DATE_EPOCH": git("log", "-1", "--format=%ct", "--", *inputs)})


def main():
    # These two only print a table: no artwork, dpkg or git history needed.
    query = argparse.ArgumentParser(add_help=False, allow_abbrev=False)  # --component is not --components
    query.add_argument("--components", nargs="?", const="", choices=["", *EDITIONS], metavar="DESKTOP",
                       help="print the component names, all or those of one desktop edition")
    query.add_argument("--exclude-list", choices=EDITIONS, metavar="DESKTOP",
                       help="print rsync exclude patterns: paths that only other editions use")
    asked, rest = query.parse_known_args()
    if asked.components is not None:
        print("\n".join(components(asked.components)))
        return
    if asked.exclude_list:
        print("\n".join(exclude_list(asked.exclude_list)))
        return
    parser = argparse.ArgumentParser(parents=[query])
    parser.add_argument("art", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("version")
    parser.add_argument("codename")
    parser.add_argument("--key", type=Path)
    parser.add_argument("--component", choices=FILES)
    args = parser.parse_args(rest)
    if git("rev-parse", "--is-shallow-repository") != "false":
        parser.error("Package revisions need a full checkout")
    if not re.fullmatch(r"\d+\.\d+\.\d+", args.version) or not re.fullmatch(r"[\w -]*", args.codename):
        parser.error("Invalid version or codename")
    os.umask(0o022)
    args.out.mkdir(parents=True, exist_ok=True)
    for name in ([args.component] if args.component else FILES):
        with tempfile.TemporaryDirectory() as tmp:
            build(name, Path(tmp), args)


if __name__ == "__main__":
    main()
