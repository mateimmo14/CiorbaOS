#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""Checks the package lists and the edition switch in build/config.env.

The Bors ISO must not change by accident when the lists are split, so the full Bors package set
is hard-coded here (taken from build/packages.list before the split) and common + bors must equal it.

Run: python3 -I tests/package-lists-test.py   (exit 0 = all checks passed)
"""
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BUILD = os.path.join(ROOT, "build")

# The full Bors package set as it was in build/packages.list before the split (204 names).
ORIGINAL_BORS_SET = frozenset({
    'alsa-ucm-conf', 'alsa-utils', 'avahi-daemon', 'bash-completion', 'bluez', 'bluez-obexd',
    'btrfs-progs', 'bzip2', 'ca-certificates', 'calamares', 'casper', 'chafa', 'command-not-found',
    'console-setup', 'cryptsetup', 'cryptsetup-initramfs', 'cups', 'cups-filters', 'cups-pk-helper',
    'curl', 'dbus-user-session', 'dconf-cli', 'deja-dup', 'dmz-cursor-theme', 'dosfstools',
    'e2fsprogs', 'earlyoom', 'efibootmgr', 'eog', 'epiphany-browser', 'evince', 'exfatprogs',
    'ffmpegthumbnailer', 'file-roller', 'flatpak', 'fonts-cantarell', 'fonts-dejavu-core',
    'fonts-liberation', 'fonts-noto-color-emoji', 'fonts-noto-core', 'fonts-ubuntu', 'fprintd',
    'fwupd', 'gdm3', 'gir1.2-adw-1', 'gir1.2-gnomedesktop-4.0', 'gir1.2-gsound-1.0',
    'gir1.2-gtk-4.0', 'gir1.2-soup-3.0', 'gir1.2-upowerglib-1.0', 'git', 'gnome-backgrounds',
    'gnome-bluetooth-3-common', 'gnome-bluetooth-sendto', 'gnome-calculator', 'gnome-characters',
    'gnome-control-center', 'gnome-disk-utility', 'gnome-font-viewer', 'gnome-keyring',
    'gnome-logs', 'gnome-session-canberra', 'gnome-settings-daemon', 'gnome-shell',
    'gnome-shell-extension-appindicator', 'gnome-shell-extension-desktop-icons-ng',
    'gnome-shell-extension-gsconnect', 'gnome-shell-extension-prefs',
    'gnome-shell-extension-ubuntu-dock', 'gnome-shell-extension-ubuntu-tiling-assistant',
    'gnome-system-monitor', 'gnome-text-editor', 'gnome-tweaks', 'gnome-user-docs-ro', 'gnupg',
    'grub-common', 'grub2-common', 'gstreamer1.0-libav', 'gstreamer1.0-pipewire',
    'gstreamer1.0-plugins-bad', 'gstreamer1.0-plugins-base', 'gstreamer1.0-plugins-good',
    'gstreamer1.0-plugins-ugly', 'gvfs-backends', 'gvfs-fuse', 'hplip', 'htop', 'hunspell-ro',
    'hyphen-ro', 'ibus', 'ibus-gtk3', 'ibus-gtk4', 'im-config', 'initramfs-tools', 'iproute2',
    'iputils-ping', 'kbd', 'keyboard-configuration', 'kitty', 'language-pack-en',
    'language-pack-gnome-en', 'language-pack-gnome-ro', 'language-pack-ro', 'laptop-detect', 'less',
    'libgl1-mesa-dri', 'libnss-mdns', 'libpam-fprintd', 'libpam-gnome-keyring',
    'libspa-0.2-bluetooth', 'libxcb-cursor0', 'linux-firmware', 'linux-image-generic', 'locales',
    'lsb-release', 'man-db', 'mesa-vulkan-drivers', 'modemmanager', 'mpv', 'mtools', 'mythes-ro',
    'nano', 'nautilus', 'net-tools', 'netbase', 'network-manager', 'network-manager-gnome',
    'network-manager-openvpn-gnome', 'ntfs-3g', 'open-vm-tools', 'open-vm-tools-desktop',
    'openssh-client', 'openssl', 'os-prober', 'p7zip-full', 'parted', 'pciutils', 'pipewire-alsa',
    'pipewire-pulse', 'pkexec', 'plymouth', 'plymouth-theme-spinner', 'polkitd',
    'power-profiles-daemon', 'printer-driver-brlaser', 'printer-driver-cups-pdf',
    'printer-driver-gutenprint', 'python3', 'python3-apt', 'python3-gi', 'python3-nautilus',
    'qemu-guest-agent', 'qml-module-qtquick-controls2', 'qml-module-qtquick-layouts',
    'qml-module-qtquick2', 'qml-module-qtquick-window2', 'qt5-style-plugins', 'rfkill', 'rsync', 'sane-airscan',
    'software-properties-gtk', 'spice-vdagent', 'squashfs-tools', 'sshfs', 'sudo',
    'system-config-printer-common', 'system-config-printer-udev', 'systemd-resolved',
    'systemd-sysv', 'systemd-timesyncd', 'systemd-zram-generator', 'tesseract-ocr',
    'tesseract-ocr-eng', 'tesseract-ocr-ron', 'totem', 'tzdata', 'ubuntu-drivers-common',
    'ubuntu-session', 'ubuntu-wallpapers', 'udev', 'unattended-upgrades', 'unzip', 'upower',
    'usbutils', 'wget', 'wine', 'wine64', 'wireplumber', 'wpasupplicant', 'xcursor-themes',
    'xdg-desktop-portal-gnome', 'xdg-desktop-portal-gtk', 'xdg-user-dirs-gtk', 'xdg-utils',
    'xfsprogs', 'xorg', 'xserver-xorg-input-all', 'xz-utils', 'yaru-theme-gnome-shell',
    'yaru-theme-gtk', 'yaru-theme-icon', 'yaru-theme-sound', 'yelp', 'zenity', 'zip',
})

RASPI_COMMON_LINES = ["linux-image-generic", "grub2-common", "grub-common", "efibootmgr"]
FORBIDDEN_NOT_IN_POLONIC = ["gnome-shell", "gdm3", "nautilus", "snapd"]
ISO_ONLY_MARKER = "# --- iso only ---"
EXPECTED_BORS_ISO_ONLY = {"wine", "wine64", "tesseract-ocr-eng", "gnome-tweaks",
                          "printer-driver-gutenprint", "printer-driver-brlaser", "hplip"}
EXPECTED_POLONIC_ISO_ONLY = {"lightdm", "lightdm-gtk-greeter"}
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9+.\-]+$")

failures = []


def check(cond, message):
    if cond:
        print("ok   " + message)
    else:
        print("FAIL " + message)
        failures.append(message)


def read_lines(name):
    with open(os.path.join(BUILD, name), encoding="utf-8") as fh:
        return fh.read().splitlines()


def names(name):
    """Package names of one list file, in order (duplicates kept)."""
    return [l.strip() for l in read_lines(name) if l.strip() and not l.lstrip().startswith("#")]


def installed_together(desktop, arch):
    return ["packages.list", f"packages-{arch}.list", f"packages-{desktop}.list",
            f"packages-{desktop}-{arch}.list"] if desktop != "bors" else \
        ["packages.list", f"packages-{arch}.list", "packages-bors.list"]


def config_run(env_desktop=None, arch="amd64"):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "ARCH": arch}
    if env_desktop is not None:
        env["DESKTOP"] = env_desktop
    script = ('set -e; . "$1"; printf "%s|%s|%s|%s|%s\\n" "$DESKTOP" "$DESKTOP_NAME" '
              '"$ISO_NAME" "$ISO_LABEL" "$OS_VERSION"')
    proc = subprocess.run(["bash", "-c", script, "bash", os.path.join(BUILD, "config.env")],
                          env=env, capture_output=True, text=True)
    return proc


def main():
    # 1. The Bors split keeps the Bors ISO identical.
    common = names("packages.list")
    bors = names("packages-bors.list")
    check(sorted(common + bors) == sorted(ORIGINAL_BORS_SET),
          "common + bors equals the original Bors package set exactly (%d names)" % len(ORIGINAL_BORS_SET))
    check(len(common + bors) == len(set(common + bors)),
          "no name appears twice across packages.list and packages-bors.list")
    check(set(common + bors) == set(ORIGINAL_BORS_SET) and len(bors) == len(set(bors)),
          "packages-bors.list has no duplicates and adds nothing outside the original set")

    # 2. No duplicates in any list combination that is installed together.
    for desktop in ("bors", "polonic"):
        for arch in ("amd64", "arm64"):
            files = installed_together(desktop, arch)
            seen = {}
            for f in files:
                if not os.path.exists(os.path.join(BUILD, f)):
                    continue
                for n in names(f):
                    seen.setdefault(n, []).append(f)
            dups = {n: fs for n, fs in seen.items() if len(fs) > 1}
            check(not dups, f"no duplicates across {desktop}/{arch} lists {files}: {dups or 'none'}")
            for f in files:
                if os.path.exists(os.path.join(BUILD, f)):
                    ln = names(f)
                    check(len(ln) == len(set(ln)), f"no duplicates within {f}")

    # 3. Every name is a valid Debian package name.
    all_files = ["packages.list", "packages-bors.list", "packages-polonic.list",
                 "packages-polonic-amd64.list", "packages-polonic-arm64.list",
                 "packages-amd64.list", "packages-arm64.list"]
    bad = [(f, n) for f in all_files for n in names(f) if not NAME_RE.match(n)]
    check(not bad, f"all package names are valid Debian names: {bad or 'ok'}")

    # 4. The raspi5 customize script edits these four lines in packages.list.
    check(all(l in names("packages.list") for l in RASPI_COMMON_LINES),
          "the four raspi5 lines (%s) are in packages.list" % ", ".join(RASPI_COMMON_LINES))

    # 5. Forbidden packages stay out of common and Polonic.
    for f in ["packages.list", "packages-polonic.list", "packages-polonic-amd64.list",
              "packages-polonic-arm64.list"]:
        hits = [n for n in FORBIDDEN_NOT_IN_POLONIC if n in names(f)]
        check(not hits, f"no {', '.join(FORBIDDEN_NOT_IN_POLONIC)} in {f}: {hits or 'none'}")

    # 6. The iso-only sections are where they should be.
    for f, expected in (("packages-bors.list", EXPECTED_BORS_ISO_ONLY),
                        ("packages-polonic.list", EXPECTED_POLONIC_ISO_ONLY)):
        lines = read_lines(f)
        marker = [i for i, l in enumerate(lines) if l.strip().startswith(ISO_ONLY_MARKER)]
        check(len(marker) == 1, f"{f} has exactly one '{ISO_ONLY_MARKER}' line")
        if len(marker) == 1:
            after = [l.strip() for l in lines[marker[0] + 1:] if l.strip() and not l.lstrip().startswith("#")]
            check(set(after) == expected and len(after) == len(expected),
                  f"{f} iso-only names are {sorted(expected)}")

    # 7. config.env gives the right names for all four combinations, and fails on unknown DESKTOP.
    expect = {
        ("bors", "amd64"): ("bors", "Bors Desktop", "ciorbaos-2.0.0-amd64.iso", "CIORBAOS_2_0"),
        ("bors", "arm64"): ("bors", "Bors Desktop", "ciorbaos-2.0.0-arm64.iso", "CIORBAOS_2_0"),
        ("polonic", "amd64"): ("polonic", "Polonic Desktop", "ciorbaos-polonic-2.0.0-amd64.iso", "CIORBAOS_2_0_POLONIC"),
        ("polonic", "arm64"): ("polonic", "Polonic Desktop", "ciorbaos-polonic-2.0.0-arm64.iso", "CIORBAOS_2_0_POLONIC"),
    }
    for (desktop, arch), (d, dname, iso, label) in expect.items():
        proc = config_run(desktop, arch)
        got = proc.stdout.strip().split("|")
        check(proc.returncode == 0 and got == [d, dname, iso, label, "2.0.0"],
              f"config.env DESKTOP={desktop} ARCH={arch} -> {iso}, {label}" +
              ("" if proc.returncode == 0 and got == [d, dname, iso, label, "2.0.0"] else f" (got {proc.stdout!r} {proc.stderr!r})"))
    proc = config_run(None, "amd64")
    check(proc.returncode == 0 and proc.stdout.startswith("bors|"),
          "config.env with no DESKTOP defaults to bors")
    proc = config_run("kde", "amd64")
    check(proc.returncode != 0 and "unsupported DESKTOP" in proc.stderr,
          "config.env rejects an unknown DESKTOP with a non-zero exit")
    proc = config_run("bors", "sparc")
    check(proc.returncode != 0, "config.env still rejects an unknown ARCH")

    print()
    if failures:
        print(f"{len(failures)} check(s) FAILED")
        return 1
    print("all package-list checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
