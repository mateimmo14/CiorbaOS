#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Copy our overlay + artwork into the rootfs and run chroot/setup.sh inside it.
set -euo pipefail
source "$ROOT/build/config.env"

mnt() {
  mount --bind /dev     "$CHROOT/dev"
  mount --bind /dev/pts "$CHROOT/dev/pts"
  mount -t proc proc    "$CHROOT/proc"
  mount -t sysfs sys    "$CHROOT/sys"
  mount -t tmpfs tmpfs  "$CHROOT/run"
}
umnt() {
  for m in run sys proc dev/pts dev; do umount -lf "$CHROOT/$m" 2>/dev/null || true; done
}
trap umnt EXIT
umnt

# --- apt sources for the build (mirror may differ from the final system) -----
cat > "$CHROOT/etc/apt/sources.list" <<EOF
deb $MIRROR $UBUNTU_SUITE main restricted universe multiverse
deb $MIRROR $UBUNTU_SUITE-updates main restricted universe multiverse
deb $MIRROR $UBUNTU_SUITE-security main restricted universe multiverse
EOF
rm -f "$CHROOT/etc/apt/sources.list.d/ubuntu.sources"

# --- DNS for the chroot ------------------------------------------------------
rm -f "$CHROOT/etc/resolv.conf"
if [ -s /run/systemd/resolve/resolv.conf ]; then
  cp /run/systemd/resolve/resolv.conf "$CHROOT/etc/resolv.conf"
else
  cp /etc/resolv.conf "$CHROOT/etc/resolv.conf"
fi

# --- artwork + overlay -------------------------------------------------------
# Generated artwork goes in FIRST, hand-placed overlay files SECOND, so anything
# committed under overlay/ (e.g. the ciorbafetch photo) can never be overwritten.
# build/updates/packages.py knows which files only the other editions use (and leaves out Python caches).
exclude="$WORK/exclude-$DESKTOP.txt"
python3 -I "$ROOT/build/updates/packages.py" --exclude-list "$DESKTOP" > "$exclude"
rsync -a --chown=0:0 --exclude='/grub-bg.png' --exclude-from="$exclude" "$ART/" "$CHROOT/"
rsync -a --chown=0:0 --exclude-from="$exclude" "$ROOT/overlay/" "$CHROOT/"
bash "$ROOT/build/ci/editor.sh" "$ARCH" "$CHROOT/usr/share/calamares/ciorba-editor"
# License + third-party notice travel with the system (the Store's About dialog points here).
install -D -m 0644 "$ROOT/LICENSE" "$CHROOT/usr/share/doc/ciorbaos/LICENSE"
install -D -m 0644 "$ROOT/NOTICE.md" "$CHROOT/usr/share/doc/ciorbaos/NOTICE.md"

# --- which edition this is ---------------------------------------------------
# No package owns this file; a system without it is a Bors one (every install before 2.0).
mkdir -p "$CHROOT/etc/ciorba"
echo "DESKTOP=$DESKTOP" > "$CHROOT/etc/ciorba/edition"
# The installer offers the other desktops and names this one.
branding="$CHROOT/usr/share/calamares/branding/ciorba"
sed -i "s/^var current = \"bors\"\$/var current = \"$DESKTOP\"/" "$branding/Desktops.js"
grep -qx "var current = \"$DESKTOP\"" "$branding/Desktops.js" || { echo "Desktops.js does not name $DESKTOP" >&2; exit 1; }
sed -i "s/^\( *versionedName: .*\)\$/\1 · $DESKTOP_NAME/" "$branding/branding.desc"
grep -q "^ *versionedName: .* · $DESKTOP_NAME\$" "$branding/branding.desc" || { echo "branding.desc does not name $DESKTOP_NAME" >&2; exit 1; }

# Our Romanian for the installer: Calamares loads these before its own, incomplete catalogue.
lang="$CHROOT/usr/share/calamares/lang"
install -d -m 0755 "$lang"
for name in calamares kb; do
  "${LRELEASE:-/usr/lib/qt5/bin/lrelease}" -silent "$ROOT/build/installer/${name}_ro.ts" -qm "$lang/${name}_ro.qm"
done

# Fail early if something we depend on is missing.
for f in usr/share/ciorba/ciorbafetch.png etc/skel/.face usr/share/backgrounds/ciorba/ciorba-de-seara.jpg \
         usr/share/backgrounds/ciorba/smantana.jpg usr/share/backgrounds/ciorba/default-dark.jpg \
         usr/share/backgrounds/ciorba/default-light.jpg usr/share/icons/hicolor/scalable/apps/ciorba-logo.svg \
         usr/lib/ciorba/rebrand.sh usr/share/plymouth/themes/ciorba/logo.png \
         usr/share/calamares/lang/calamares_ro.qm usr/share/calamares/lang/kb_ro.qm; do
  [ -e "$CHROOT/$f" ] || { echo "MISSING in image: /$f" >&2; exit 1; }
done

# Files the chroot script needs
mkdir -p "$CHROOT/build"
cp "$ROOT/build/config.env" "$ROOT/build/packages.list" "$ROOT/build/packages-$ARCH.list" \
   "$ROOT/build/packages-$DESKTOP.list" "$ROOT/build/chroot/setup.sh" "$ROOT/build/chroot/desktop-$DESKTOP.sh" \
   "$ROOT/build/chroot/patch-calamares-bootloader.py" "$CHROOT/build/"
if [ -f "$ROOT/build/packages-$DESKTOP-$ARCH.list" ]; then
  cp "$ROOT/build/packages-$DESKTOP-$ARCH.list" "$CHROOT/build/"
fi
chmod +x "$CHROOT/build/setup.sh"
if [[ ${BUILD_TARGET:-} == raspi5 ]]; then
    bash "$ROOT/build/raspi5/customize.sh"
fi

# Install our own packages into the image so dpkg can upgrade the same paths later.
key=()
if [[ -s "$ROOT/build/updates/archive.asc" ]]; then
    key=(--key "$ROOT/build/updates/archive.asc")
fi
debs=$(mktemp -d "$WORK/packages.XXXXXX")
python3 -I "$ROOT/build/updates/packages.py" "$ART" "$debs" "$OS_VERSION" "$OS_CODENAME" ${key[@]+"${key[@]}"}
mkdir -p "$CHROOT/build/debs" "$ROOT/apt-debs"
components=$(python3 -I "$ROOT/build/updates/packages.py" --components "$DESKTOP")
for component in $components; do
    [[ $component == screensavers ]] || cp "$debs/ciorba-$component"_*_all.deb "$CHROOT/build/debs/"
done
cp "$debs"/*.deb "$ROOT/apt-debs/"

# What the installer and `store-helper desktop-install` need to add another edition's desktop:
# its package list and its session package (our APT source may not have this version yet).
for id in bors polonic; do
    [[ $id != "$DESKTOP" ]] || continue
    package=ciorba-desktop
    [[ $id == bors ]] || package=ciorba-desktop-$id
    install -d -m 0755 "$CHROOT/usr/share/ciorba/desktops/$id"
    install -m 0644 "$ROOT/build/packages-$id.list" "$CHROOT/usr/share/ciorba/desktops/$id/packages.list"
    install -m 0644 "$debs/$package"_*_all.deb "$CHROOT/usr/share/ciorba/desktops/$id/"
done

# --- run it ------------------------------------------------------------------
mnt
chroot "$CHROOT" /usr/bin/env -i \
  HOME=/root TERM=xterm PATH=/usr/sbin:/usr/bin:/sbin:/bin \
  DEBIAN_FRONTEND=noninteractive MIRROR="$MIRROR" ARCH="$ARCH" DESKTOP="$DESKTOP" \
  /bin/bash /build/setup.sh
umnt
trap - EXIT

# Nothing from the build tree may leak into the image.
rm -rf "$CHROOT/build"

# --- copy kernel + initrd out for the ISO -------------------------------------
KERNEL="$(ls -1 "$CHROOT"/boot/vmlinuz-* | sort -V | tail -1)"
VER="${KERNEL##*/vmlinuz-}"
echo "Kernel: $VER"
mkdir -p "$WORK/boot"
cp "$KERNEL" "$WORK/boot/vmlinuz"
cp "$CHROOT/boot/initrd.img-$VER" "$WORK/boot/initrd"
chmod 644 "$WORK/boot/vmlinuz" "$WORK/boot/initrd"

# package manifest (shown on the release page)
chroot "$CHROOT" dpkg-query -W --showformat='${Package}\t${Version}\n' > "$WORK/filesystem.manifest"
