#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# Real upgrade of a published CiorbaOS release to freshly built packages, maintainer scripts included.
# Needs root (GitHub Actions only: it mounts and chroots). Usage: upgrade-test.sh ISO_DIR DEBS_DIR OUT_DIR
# ISO_DIR holds the release's amd64 ISO (whole or .partNN), DEBS_DIR the `ciorba-debs` artifact.
set -uo pipefail
[[ $(id -u) == 0 ]] || { echo "run as root" >&2; exit 2; }
repo=$(cd "$(dirname "$0")/../.." && pwd)
isodir=$(realpath "$1") debs=$(realpath "$2")
mkdir -p "$3"
out=$(realpath "$3")
report=$out/report.txt
: > "$report"
work=$(mktemp -d /var/tmp/upgrade.XXXXXX)
root=$work/root
fails=0

say() { echo "$*" | tee -a "$report"; }
ok() { say "OK   $*"; }
fail() { say "FAIL $*"; fails=$((fails + 1)); }
check() {  # description, command...
    local what=$1
    shift
    if "$@" >> "$out/checks.log" 2>&1; then ok "$what"; else fail "$what"; fi
}
die() { fail "$*"; exit 1; }
inroot() {
    chroot "$root" /usr/bin/env -i HOME=/root TERM=xterm LANG=C.UTF-8 LC_ALL=C.UTF-8 \
        PATH=/usr/sbin:/usr/bin:/sbin:/bin DEBIAN_FRONTEND=noninteractive "$@"
}
cleanup() {
    umount -R "$root/proc" "$root/sys" "$root/dev" "$root/run/lock" 2>/dev/null
    umount "$root/etc/resolv.conf" "$work/iso" 2>/dev/null
}
trap cleanup EXIT

# --- the installed system --------------------------------------------------------------------------------
shopt -s nullglob
parts=("$isodir"/*.iso.part*)
if ((${#parts[@]})); then cat "${parts[@]}" > "$work/release.iso"; iso=$work/release.iso
else isos=("$isodir"/*.iso); iso=${isos[0]}; fi
mkdir "$work/iso"
mount -o loop,ro "$iso" "$work/iso" || die "mount $iso"
unsquashfs -q -n -d "$root" "$work/iso/casper/filesystem.squashfs" > "$out/unsquash.log" 2>&1 || die "unsquashfs"
umount "$work/iso"
ok "unpacked $(basename "$iso")"

mount -t proc proc "$root/proc"
mount --rbind /sys "$root/sys"; mount --make-rslave "$root/sys"
mount --rbind /dev "$root/dev"; mount --make-rslave "$root/dev"
mkdir -p "$root/run/lock"; mount -t tmpfs tmpfs "$root/run/lock"
# resolv.conf is a symlink into /run in the image: give it a real file for the test.
rm -f "$root/etc/resolv.conf"
cp /run/systemd/resolve/resolv.conf "$root/etc/resolv.conf" 2>/dev/null || cp /etc/resolv.conf "$root/etc/resolv.conf"
printf '#!/bin/sh\nexit 101\n' > "$root/usr/sbin/policy-rc.d"; chmod 755 "$root/usr/sbin/policy-rc.d"
# A chroot has no disk for GRUB to look at; the bootloader is not what is tested here.
inroot dpkg-divert --local --rename --add /usr/sbin/update-grub >> "$out/setup.log" 2>&1
ln -s /bin/true "$root/usr/sbin/update-grub"
# What Calamares' cleanup step does to a fresh install.
inroot apt-get purge -y calamares casper >> "$out/setup.log" 2>&1 || say "note: purge of calamares/casper failed (see setup.log)"
rm -rf "$root/etc/calamares" "$root/var/lib/ciorba/live" "$root/etc/xdg/autostart/ciorba-live-session.desktop"

# A user who has chosen their own wallpaper.
chosen=file:///usr/share/backgrounds/ciorba/sfecla-de-zi.jpg
inroot useradd -m -s /bin/bash ana >> "$out/setup.log" 2>&1
as_ana() { inroot runuser -u ana -- env HOME=/home/ana XDG_CURRENT_DESKTOP=ubuntu:GNOME dbus-run-session -- "$@"; }
as_ana gsettings set org.gnome.desktop.background picture-uri "$chosen" >> "$out/setup.log" 2>&1
test "$(as_ana gsettings get org.gnome.desktop.background picture-uri 2>>"$out/setup.log")" = "'$chosen'" ||
    die "could not set the user's wallpaper"

# --- the local archive -----------------------------------------------------------------------------------
pool=$root/srv/ciorba-ci
mkdir -p "$pool"
cp "$debs"/*.deb "$pool/"
(cd "$pool" && dpkg-scanpackages --hash sha256 . /dev/null > Packages &&
    apt-ftparchive -o APT::FTPArchive::Release::Origin=CiorbaCI -o APT::FTPArchive::Release::Label=CiorbaCI \
        release . > ../ciorba-ci.Release && mv ../ciorba-ci.Release Release)
chmod -R a+rX "$pool"
echo 'deb [trusted=yes] file:/srv/ciorba-ci ./' > "$root/etc/apt/sources.list.d/zz-ciorba-ci.list"
printf 'Package: ciorba-*\nPin: release o=CiorbaCI\nPin-Priority: 700\n' > "$root/etc/apt/preferences.d/zz-ciorba-ci.pref"

installed() { inroot dpkg-query -W -f '${db:Status-Abbrev} ${Package} ${Version}\n' | awk '$1 == "ii" {print $2, $3}' | sort; }
installed > "$out/packages-before.txt"
say "before: $(grep '^ciorba-' "$out/packages-before.txt" | tr '\n' ' ')"
leftovers() { find "$root/etc" \( -name '*.dpkg-dist' -o -name '*.dpkg-new' -o -name '*.ucf-dist' \) | sed "s|^$root||" | sort; }
leftovers > "$work/conf-before"

# --- the upgrade, as the installed (old) Ciorba Store does it ------------------------------------------------
started=$SECONDS
inroot /usr/lib/ciorba/store-helper apt-upgrade < /dev/null > "$out/upgrade.log" 2>&1
rc=$?
if ((rc == 0)); then ok "v1 'store-helper apt-upgrade' exit 0 ($((SECONDS - started)) s)"
else fail "v1 'store-helper apt-upgrade' exit $rc"; tail -60 "$out/upgrade.log"; fi

dpkg_checks() {  # label
    test -z "$(inroot dpkg --audit 2>&1 | tee -a "$out/checks.log")" && ok "$1: dpkg --audit is clean" || fail "$1: dpkg --audit"
    check "$1: apt-get check" inroot apt-get check
    local bad
    bad=$(inroot dpkg-query -W -f '${db:Status-Abbrev} ${Package}\n' | grep -v -e '^ii ' -e '^rc ' -e '^un ')
    [[ -z $bad ]] && ok "$1: no half-installed packages" || fail "$1: $bad"
}
dpkg_checks upgrade
installed > "$out/packages-after.txt"
say "after:  $(grep '^ciorba-' "$out/packages-after.txt" | tr '\n' ' ')"
removed=$(comm -23 <(cut -d' ' -f1 "$out/packages-before.txt") <(cut -d' ' -f1 "$out/packages-after.txt") | tr '\n' ' ')
[[ -z $removed ]] && ok "no package was removed" || fail "removed: $removed"
has() { grep -q "^$1 " "$out/packages-after.txt"; }

# every installed CiorbaOS package is now the freshly built one
for name in $(grep '^ciorba-' "$out/packages-after.txt" | cut -d' ' -f1); do
    new=("$debs/${name}"_*.deb)
    want=$( ((${#new[@]})) && dpkg-deb -f "${new[0]}" Version)
    got=$(awk -v n="$name" '$1 == n {print $2}' "$out/packages-after.txt")
    [[ $got == "$want" ]] && ok "$name $got" || fail "$name is $got, built ${want:-nothing}"
done
for name in systemd-zram-generator earlyoom; do
    policy=$(inroot apt-cache policy "$name")
    echo "$policy" >> "$out/checks.log"
    if has "$name" && grep -q 'ubuntu\.com' <<< "$policy"; then ok "$name installed, from Ubuntu"; else fail "$name"; fi
done
for name in ciorba-desktop-polonic lightdm xfce4-session xfwm4; do
    ! has "$name" && ok "not pulled in: $name" || fail "pulled in: $name"
done
check "gdm3 is the default display manager" grep -qx /usr/sbin/gdm3 "$root/etc/X11/default-display-manager"
dm=$(readlink "$root/etc/systemd/system/display-manager.service")
[[ $dm == */gdm*.service ]] && ok "display-manager.service -> $dm" || fail "display-manager.service -> '$dm'"
for f in usr/share/wayland-sessions/bors.desktop usr/share/xsessions/bors-xorg.desktop \
         usr/share/gnome-session/sessions/bors.session \
         usr/lib/systemd/user/gnome-session@bors.target.d/bors.session.conf \
         usr/share/gnome-shell/extensions/bors-shell@ciorba.os/extension.js; do
    check "Bors file $f" test -s "$root/$f"
done
owner() {  # package, path
    local got
    got=$(inroot dpkg-query -S "$2" 2>&1)
    [[ $got == "$1: $2" && -s $root$2 ]] && ok "$2 owned by $1" || fail "$2: $got"
}
owner ciorba-release /usr/lib/ciorba/rename-apps.py
owner ciorba-release /usr/lib/ciorba/langpatch.py
owner ciorba-desktop /usr/share/applications/os.ciorba.Connect.desktop
check "schemas compile strictly" inroot glib-compile-schemas --strict --dry-run /usr/share/glib-2.0/schemas
check "extension schemas compile strictly" inroot glib-compile-schemas --strict --dry-run \
    /usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas
for variant in "" -dark; do
    f=$root/usr/share/themes/Ciorba$variant/index.theme
    check "themes/Ciorba$variant/index.theme" grep -qx "GtkTheme=Ciorba$variant" "$f"
    check "themes/Ciorba$variant/index.theme name and icons" sh -c "grep -qx 'Name=Ciorba$variant' '$f' && grep -qx 'IconTheme=Ciorba' '$f'"
    check "themes/Ciorba$variant has GTK CSS" test -s "$root/usr/share/themes/Ciorba$variant/gtk-3.0/gtk.css"
done
for name in perisoare-de-seara perisoare-de-zi default-dark default-light ciorba-de-seara smantana sfecla-de-zi; do
    check "wallpaper $name.jpg" inroot test -s "/usr/share/backgrounds/ciorba/$name.jpg"
done
say "default wallpapers: dark -> $(readlink "$root/usr/share/backgrounds/ciorba/default-dark.jpg"), light -> $(readlink "$root/usr/share/backgrounds/ciorba/default-light.jpg")"
got=$(as_ana gsettings get org.gnome.desktop.background picture-uri 2>>"$out/checks.log")
[[ $got == "'$chosen'" ]] && ok "the user's wallpaper is kept" || fail "user's wallpaper is now $got"
check "release.env says 2.0.0" grep -qx 'OS_VERSION="2.0.0"' "$root/usr/lib/ciorba/release.env"
say "os-release: $(grep '^PRETTY_NAME=' "$root/usr/lib/os-release")"
check "os-release is CiorbaOS 2.0" grep -q '^VERSION="2.0.0' "$root/usr/lib/os-release"

cat > "$root/tmp/compile.py" <<'PY'
import subprocess, sys
names = subprocess.check_output(["dpkg-query", "-W", "-f", "${Package}\n", "ciorba-*"], text=True).split()
count = bad = 0
for name in names:
    listed = subprocess.run(["dpkg", "-L", name], capture_output=True, text=True).stdout.splitlines()
    for path in listed:
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            continue
        if not (path.endswith(".py") or (data.startswith(b"#!") and b"python" in data.split(b"\n")[0])):
            continue
        count += 1
        try:
            compile(data, path, "exec")
        except (SyntaxError, ValueError) as error:
            bad += 1
            print(path, error)
print(count, "programs,", bad, "broken")
sys.exit(bool(bad) or not count)
PY
check "our Python programs compile" inroot python3 -I /tmp/compile.py
say "$(grep 'programs,' "$out/checks.log" | tail -1)"

prompts=$(grep -E "Configuration file '|\*\*\* .* \(Y/I/N/O/D/Z\)|end of file on stdin at conffile" "$out/upgrade.log")
leftovers > "$work/conf-after"
kept=$(comm -13 "$work/conf-before" "$work/conf-after" | tr '\n' ' ')
[[ -z $prompts && -z $kept ]] && ok "no conffile prompt, no conffile set aside" || fail "conffiles: $prompts $kept"
warnings=$(grep -E "^(dpkg: (error|warning)|E:|Traceback|W: )|post-installation script|maintainer script|returned error" "$out/upgrade.log")
[[ -z $warnings ]] && ok "no dpkg/apt errors or warnings in the log" || say "note: log lines to read:"$'\n'"$warnings"

# --- nothing left ----------------------------------------------------------------------------------------
plan=$(inroot apt-get -s dist-upgrade)
echo "$plan" > "$out/second-plan.log"
grep -q '^0 upgraded, 0 newly installed, 0 to remove and 0 not upgraded' <<< "$plan" &&
    ok "second dist-upgrade has nothing to do" || fail "second dist-upgrade: $(grep -E 'upgraded|^Inst|^Remv|kept back' <<< "$plan")"
check "v2 'store-helper system-upgrade' exit 0" inroot /usr/lib/ciorba/store-helper system-upgrade
inroot unattended-upgrade --dry-run -v > "$out/unattended.log" 2>&1
rc=$?
((rc == 0)) && ! grep -E 'Packages that will be upgraded:.*ciorba' "$out/unattended.log" &&
    ok "unattended-upgrade --dry-run exit 0, touches no CiorbaOS package" || fail "unattended-upgrade dry run (exit $rc)"

# --- the second desktop, from the upgraded system ---------------------------------------------------------
# An upgraded v1 has no /usr/share/ciorba/desktops (the v2 image build puts it there): lay it down the same way.
dir=$root/usr/share/ciorba/desktops/polonic
if [[ -e $dir ]]; then say "note: desktops/polonic already present"; else say "note: upgraded system has no desktops/polonic; added by the test as the image build does"; fi
install -d -m 0755 "$dir"
install -m 0644 "$repo/build/packages-polonic.list" "$dir/packages.list"
install -m 0644 "$debs"/ciorba-desktop-polonic_*_all.deb "$dir/"
inroot /usr/lib/ciorba/store-helper desktop-install polonic < /dev/null > "$out/polonic.log" 2>&1
rc=$?
((rc == 0)) && ok "desktop-install polonic exit 0" || { fail "desktop-install polonic exit $rc"; tail -40 "$out/polonic.log"; }
dpkg_checks polonic
installed > "$out/packages-polonic.txt"
removed=$(comm -23 <(cut -d' ' -f1 "$out/packages-after.txt") <(cut -d' ' -f1 "$out/packages-polonic.txt") | tr '\n' ' ')
[[ -z $removed ]] && ok "polonic: no package was removed" || fail "polonic removed: $removed"
check "polonic: package installed" grep -q '^ciorba-desktop-polonic ' "$out/packages-polonic.txt"
check "polonic: session file" test -s "$root/usr/share/xsessions/polonic.desktop"
check "polonic: gdm3 still the default display manager" grep -qx /usr/sbin/gdm3 "$root/etc/X11/default-display-manager"
dm=$(readlink "$root/etc/systemd/system/display-manager.service")
[[ $dm == */gdm*.service ]] && ok "polonic: display-manager.service -> $dm" || fail "polonic: display-manager.service -> '$dm'"
check "polonic: schemas compile strictly" inroot glib-compile-schemas --strict --dry-run /usr/share/glib-2.0/schemas

say ""
say "$fails failure(s)"
exit $((fails > 0))
