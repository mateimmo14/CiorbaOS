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
FILES = {
    "screensavers": "",
    "desktop": """
        usr/share/gnome-shell usr/share/gnome-session usr/share/wayland-sessions
        usr/share/xsessions usr/share/desktop-directories usr/lib/ciorba/rename-apps.py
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
        usr/lib/systemd/system/earlyoom.service.d/50-ciorba.conf""",
}
ART = {
    "desktop": "gnome-shell",
    "themes": "backgrounds ciorba ciorba-welcome gnome-background-properties icons sounds",
}
DEPS = {
    "screensavers": "mpv",
    "desktop": "gnome-shell, gnome-control-center, libglib2.0-bin, gir1.2-soup-3.0, ciorba-store, tesseract-ocr, tesseract-ocr-ron, ciorba-default-wallpapers",
    "store": "python3, python3-gi, gir1.2-adw-1, pkexec",
    "gusturi": "python3, python3-gi, gir1.2-adw-1",
    "tools": "ciorba-gusturi, python3, xdg-utils, gnome-shell-extension-gsconnect, mpv",
    "themes": "python3, yaru-theme-gtk, gnome-session-canberra",
    "release": "ciorba-desktop, ciorba-themes, ciorba-store, ciorba-gusturi, ciorba-tools, ca-certificates, systemd-zram-generator, earlyoom",
}
RECOMMENDS = {
    "desktop": "ciorba-screensavers",
}
# Virtual packages: ciorba-desktop needs the default wallpapers that ciorba-themes ships. An old themes package
# does not provide the name, so apt must upgrade it together with the desktop.
PROVIDES = {
    "themes": "ciorba-default-wallpapers",
}
POST = {
    "desktop": """glib-compile-schemas --strict /usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas
glib-compile-schemas /usr/share/glib-2.0/schemas
""",
    "themes": """if [ -n "${2:-}" ]; then
    python3 /usr/lib/ciorba/ciorba-theme-build.py || [ "$?" = 2 ]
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


def build(name, root, args):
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
            shutil.copytree(args.art / rel, root / rel, symlinks=True)
    for path in paths:
        files = git("ls-files", "--", path).splitlines()
        if not files:
            raise ValueError(path)
        for file in files:
            dst = root / Path(file).relative_to("overlay")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / file, dst, follow_symlinks=False)
    if name == "desktop":
        # Match the Ubuntu-session overrides made by chroot/setup.sh.
        override = next((root / "usr/share/glib-2.0/schemas").glob("*.override"))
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
    # A full, fast-forward release history keeps untouched components on their previous version.
    revision = git("rev-list", "--count", "HEAD", "--", *inputs)
    version = (args.version + "+" if name == "release" else "1.") + revision
    recommends = f"Recommends: {RECOMMENDS[name]}\n" if name in RECOMMENDS else ""
    provides = f"Provides: {PROVIDES[name]}\n" if name in PROVIDES else ""
    put(root, "DEBIAN/control", f"""Package: ciorba-{name}
Version: {version}
Architecture: all
Maintainer: CiorbaOS <maintainers@ciorba.me>
Section: misc
Priority: optional
Depends: {DEPS[name]}
{recommends}{provides}Description: CiorbaOS {name} component
""")
    if name in POST:
        put(root, "DEBIAN/postinst", "#!/bin/sh\nset -e\n" + POST[name], 0o755)
    conf = sorted("/" + str(p.relative_to(root)) for p in (root / "etc").rglob("*") if p.is_file())
    if conf:
        put(root, "DEBIAN/conffiles", "\n".join(conf) + "\n")
    os.chmod(root, 0o755)
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", root, args.out], check=True,
                   env={**os.environ, "SOURCE_DATE_EPOCH": git("log", "-1", "--format=%ct", "--", *inputs)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("art", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("version")
    parser.add_argument("codename")
    parser.add_argument("--key", type=Path)
    parser.add_argument("--component", choices=FILES)
    args = parser.parse_args()
    if git("rev-parse", "--is-shallow-repository") != "false":
        parser.error("Package revisions need a full checkout")
    if not re.fullmatch(r"\d+\.\d+\.\d+", args.version) or not re.fullmatch(r"[\w -]*", args.codename):
        parser.error("Invalid version or codename")
    os.umask(0o022)
    args.out.mkdir(parents=True, exist_ok=True)
    for name in ([args.component] if args.component else FILES):
        with tempfile.TemporaryDirectory() as tmp:
            build(name, Path(tmp), args)
