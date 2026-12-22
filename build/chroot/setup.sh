#!/bin/bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Runs INSIDE the chroot (called by build/stages/40-customize.sh).
# At this point /overlay files and the rendered artwork are already in place.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C
# shellcheck source=/dev/null
source /build/config.env

say() { printf '\n\033[1;33m== %s\033[0m\n' "$*"; }

# Don't let package postinsts start services inside the build chroot.
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
chmod +x /usr/sbin/policy-rc.d
# Same idea for initramfs: we run it ourselves once, at the end.
export INITRD=No

say "apt: refresh + upgrade"
apt-get update
apt-get -y dist-upgrade

say "apt: installing packages"
# Pins are already in /etc/apt/preferences.d (from the overlay): snapd and the
# Firefox *snap stub* are blocked so nothing drags them back in.
# common list + the per-architecture one (microcode, GRUB/shim flavour) + this edition's desktop
LISTS=(/build/packages.list "/build/packages-$ARCH.list" "/build/packages-$DESKTOP.list")
if [ -f "/build/packages-$DESKTOP-$ARCH.list" ]; then LISTS+=("/build/packages-$DESKTOP-$ARCH.list"); fi
mapfile -t PKGS < <(grep -vhE '^\s*(#|$)' "${LISTS[@]}")
apt-get install -y --no-install-recommends "${PKGS[@]}"

say "patching Calamares bootloader for missing /dev/disk/by-id"
python3 -I /build/patch-calamares-bootloader.py

# ---------------------------------------------------------------- identity --
say "branding the system"
echo "$LIVE_HOST" > /etc/hostname
cat > /etc/hosts <<EOF
127.0.0.1 localhost
127.0.1.1 $LIVE_HOST

::1 ip6-localhost ip6-loopback
fe00::0 ip6-localnet
ff00::0 ip6-mcastprefix
ff02::1 ip6-allnodes
ff02::2 ip6-allrouters
EOF
# os-release & friends are (re)written by this script; it also runs after
# every apt/dpkg run so a base-files upgrade cannot undo the branding.
cat > /usr/lib/ciorba/release.env <<EOF
OS_VERSION="$OS_VERSION"
OS_CODENAME="$OS_CODENAME"
EOF
/usr/lib/ciorba/rebrand.sh
ls /usr/local/share/applications/   # renamed apps (Cămara, Oala, ...)

# ----------------------------------------------------------------- locale --
say "locales"
sed -i 's/^# *\(en_US.UTF-8 UTF-8\)/\1/; s/^# *\(ro_RO.UTF-8 UTF-8\)/\1/' /etc/locale.gen
locale-gen
# Romanian by default (the whole GUI is Romanian); en_US stays generated for people who switch.
update-locale LANG=ro_RO.UTF-8 LANGUAGE=ro:en
# The "ro" keyboard layout is the US one, with ă â î ș ț on AltGr. Read by Xorg, LightDM and localed. GNOME copies
# it into the settings of a user who has no layout yet, at the first login, so no gsettings default: that would
# win over the layout chosen in the installer, which rewrites this file.
sed -i 's/^XKBLAYOUT=.*/XKBLAYOUT="ro"/' /etc/default/keyboard
grep -qx 'XKBLAYOUT="ro"' /etc/default/keyboard || { echo "FATAL: cannot set the keyboard layout" >&2; exit 1; }
echo "Etc/UTC" > /etc/timezone
ln -sf /usr/share/zoneinfo/Etc/UTC /etc/localtime

# ------------------------------------------------------------ the desktop --
say "Ciorba GTK themes (re-cooked from Yaru-red)"
# Yaru keeps its CSS inside a gresource, so it cannot be @import-ed and patched from outside.
# ciorba-theme-build.py copies Yaru-red(-dark) to Ciorba(-dark), reads the real stylesheet out of the
# gresource, turns its greys into broth/cream and its crimson into tomato, and appends our extras
# (gtk-extra-<ver>-<light|dark>.css + gtk-extra-<ver>.css). A file it cannot re-cook keeps Yaru's
# @import plus the extras (exit code 2: logged, not fatal).
python3 /usr/lib/ciorba/ciorba-theme-build.py || echo "WARNING: ciorba-theme-build.py exited $? (see above)"
for variant in "" "-dark"; do
  dst="/usr/share/themes/Ciorba$variant"
  if [ ! -d "$dst/gtk-3.0" ]; then  # the script died before copying: old behaviour, never no theme
    rm -rf "$dst"
    cp -a "/usr/share/themes/Yaru-red$variant" "$dst"
    for gtk in gtk-3.0 gtk-4.0; do
      for f in gtk.css gtk-dark.css; do
        [ -f "$dst/$gtk/$f" ] && cat "/usr/share/ciorba/gtk-extra-${gtk#gtk-}.css" >> "$dst/$gtk/$f"
      done
    done
  fi
  cat > "$dst/index.theme" <<EOF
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

say "dconf system defaults"
dconf update

# What only this edition needs (login manager, session defaults); before the schemas are compiled.
# shellcheck source=/dev/null
source "/build/desktop-$DESKTOP.sh"

say "icon theme + schemas + caches"
gtk-update-icon-cache -f -t /usr/share/icons/hicolor || true
gtk-update-icon-cache -f -t /usr/share/icons/Ciorba || true
glib-compile-schemas /usr/share/glib-2.0/schemas

# ---------------------------------------------------------------- plymouth --
say "plymouth splash"
update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth \
  /usr/share/plymouth/themes/ciorba/ciorba.plymouth 200
update-alternatives --set default.plymouth /usr/share/plymouth/themes/ciorba/ciorba.plymouth

# ------------------------------------------------------------------ casper --
say "live-session configuration"
cat > /etc/casper.conf <<EOF
# Live user created by casper at boot
export USERNAME="$LIVE_USER"
export USERFULLNAME="Ciorba Live"
export HOST="$LIVE_HOST"
export BUILD_SYSTEM="Ubuntu"
export FLAVOUR="CiorbaOS"
EOF
# The last thing people see after installing: casper asks in English to take out the USB stick.
sed -i -e 's/^\( *MSG=\).*/\1"Scoate stickul sau discul de instalare, apoi apasă ENTER."/' -e 's/^\( *MSG_FALLBACK=\).*/\1"Scoate stickul sau discul de instalare, apoi repornește."/' /sbin/casper-stop

# ---------------------------------------------------------------- services --
say "systemd units"
systemctl enable systemd-resolved.service NetworkManager.service bluetooth.service power-profiles-daemon.service 2>/dev/null || true
systemctl set-default graphical.target
# Automatic security updates (unattended-upgrades via apt-daily*.timer) belong to the INSTALLED system.
# The timers used to be masked here for the live ISO, which would have carried over to every install;
# instead overlay drop-ins (/usr/lib/systemd/system/apt-daily*.d) skip them when booted with boot=casper.
systemctl enable apt-daily.timer apt-daily-upgrade.timer unattended-upgrades.service 2>/dev/null || true
# pending-updates counter for the Bors notification (also skipped on the live ISO)
systemctl enable ciorba-update-check.timer
systemctl enable ciorba-boot-status.service
# printing: CUPS starts on demand. cups.service has "Also=cups.socket cups.path" in its [Install]
# section, so disabling it also disables those two. Disable it first, then enable the socket and path,
# otherwise the last command would undo the on-demand setup. The first print or lpstat call activates
# cupsd through the socket.
systemctl disable cups.service 2>/dev/null || true
systemctl enable cups.socket cups.path 2>/dev/null || true
# network printer discovery and .local names (Condimente > Printers) need avahi, so it stays on
systemctl enable avahi-daemon.service 2>/dev/null || true
# earlyoom kills the biggest process before the system freezes when RAM runs out (package added separately)
systemctl enable earlyoom.service || true
# VMware shared folders (only inside VMware)
systemctl enable mnt-hgfs.mount 2>/dev/null || true
mkdir -p /mnt/hgfs

# netplan: let NetworkManager run everything on desktops
chmod 600 /etc/netplan/*.yaml 2>/dev/null || true

# Flathub: Ciorba Store adds the remote the first time someone installs a Flatpak app.

# Friendly shell greeting (skel files belong to base-files, so append after install).
cat >> /etc/skel/.bashrc <<'EOF'

# --- CiorbaOS ---------------------------------------------------------------
if [ -t 1 ]; then export LANGUAGE=en LC_MESSAGES=C.UTF-8; fi
if [ -t 1 ] && command -v ciorbafetch >/dev/null 2>&1; then ciorbafetch --short; fi
EOF

# -------------------------------------------------------------- initramfs --
say "initramfs (with Ciorba plymouth + casper)"
unset INITRD
update-initramfs -c -k all

# ---------------------------------------------------------- final sources --
say "pointing apt at the official archive for the installed system"
# arm64 (and other non-x86 ports) are served by ports.ubuntu.com, which also carries -security.
if [ "$ARCH" = "arm64" ]; then
  FINAL_MAIN=http://ports.ubuntu.com/ubuntu-ports/
  FINAL_SEC=http://ports.ubuntu.com/ubuntu-ports/
else
  FINAL_MAIN=http://archive.ubuntu.com/ubuntu/
  FINAL_SEC=http://security.ubuntu.com/ubuntu/
fi
cat > /etc/apt/sources.list.d/ubuntu.sources <<EOF
Types: deb
URIs: $FINAL_MAIN
Suites: $UBUNTU_SUITE $UBUNTU_SUITE-updates $UBUNTU_SUITE-backports
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg

Types: deb
URIs: $FINAL_SEC
Suites: $UBUNTU_SUITE-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF
: > /etc/apt/sources.list

# ----------------------------------------------------------------- cleanup --
say "cleaning up"
apt-get -y autoremove --purge || true
# Only now enable our APT source. No network request to a yet-unpublished release during bootstrap.
dpkg --force-confnew --force-confdef -i /build/debs/*.deb
apt-get clean
rm -rf /var/lib/apt/lists/* /var/cache/apt/*.bin /var/cache/debconf/*-old /var/lib/dpkg/*-old
rm -rf /tmp/* /var/tmp/* /root/.cache /root/.bash_history
find /var/log -type f -exec truncate -s 0 {} + 2>/dev/null || true
# unique machine-id is generated at first boot (and by Calamares on install)
: > /etc/machine-id
rm -f /var/lib/dbus/machine-id
ln -sf /etc/machine-id /var/lib/dbus/machine-id
# our own scripts just ran as root: no Python caches next to them (no package would ever remove those)
find /usr/lib/ciorba /usr/share/ciorba /usr/share/nautilus-python -depth -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
rm -f /etc/ssh/ssh_host_* 2>/dev/null || true
# no stale update count from the build machine
rm -f /var/lib/ciorba/updates-count
rm -f /usr/sbin/policy-rc.d
rm -f /etc/resolv.conf
ln -s ../run/systemd/resolve/stub-resolv.conf /etc/resolv.conf
# the symlink above is only useful if the resolver that fills it is really installed (0.4 shipped without)
[ -x /usr/lib/systemd/systemd-resolved ] || { echo "FATAL: systemd-resolved missing, the image would have no DNS" >&2; exit 1; }

say "chroot done 🍲"
