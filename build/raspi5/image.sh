#!/bin/bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
set -euo pipefail
source "$ROOT/build/config.env"

stage=$(mktemp -d "$WORK/raspi5.XXXXXX")
trap 'rm -rf "$stage"' EXIT
version=$(find "$CHROOT/boot" -maxdepth 1 -name 'vmlinuz-*-raspi' -printf '%f\n' | sort -V | tail -1)
version=${version#vmlinuz-}
live_uuid=$(cat /proc/sys/kernel/random/uuid)
CIORBA_RASPI_ROOT="$CHROOT" bash "$CHROOT/usr/lib/ciorba/raspi5-boot" stage "$version" "$stage/firmware" \
  "boot=casper live-media=/dev/disk/by-uuid/$live_uuid nopersistent locale=ro_RO.UTF-8 console=tty1 quiet splash"
mkfs.fat -C -F 32 -n CIORBABOOT "$stage/boot.fat" "$((512 * 1024))"
mcopy -i "$stage/boot.fat" -s "$stage"/firmware/* ::

# The squashfs can exceed FAT's file-size limit, so Casper reads it from ext4.
mkdir -p "$stage/live"
cp -al "$WORK/casper" "$stage/live/casper"
cp "$WORK"/filesystem.{manifest,size} "$stage/live/casper/"
squash_bytes=$(stat -c %s "$stage/live/casper/filesystem.squashfs")
live_mib=$(( (squash_bytes + 1048575) / 1048576 + 128 ))
boot_start=2048
boot_sectors=$((512 * 2048))
live_start=$((boot_start + boot_sectors))
live_sectors=$((live_mib * 2048))
disk="$stage/ciorbaos.img"
truncate -s "$(( (live_start + live_sectors) * 512 ))" "$disk"
sfdisk --quiet "$disk" <<PARTITIONS
label: dos
unit: sectors

start=$boot_start, size=$boot_sectors, type=c, bootable
start=$live_start, size=$live_sectors, type=83
PARTITIONS

dd if="$stage/boot.fat" of="$disk" bs=1M seek=1 conv=notrunc,sparse status=none
mkfs.ext4 -q -F -b 4096 -m 0 -U "$live_uuid" -L CIORBALIVE \
  -E "offset=$((live_start * 512))" -d "$stage/live" "$disk" "$((live_mib * 256))"
sfdisk --verify "$disk"
mtype -i "$disk@@$((boot_start * 512))" ::cmdline.txt | grep -Fq "live-media=/dev/disk/by-uuid/$live_uuid"

mkdir -p "$OUT"
name="ciorbaos-$OS_VERSION-raspi5-usb.img.xz"
xz -3 -T2 --stdout "$disk" > "$OUT/$name"
(cd "$OUT" && sha256sum "$name" > "$name.sha256")
cp "$WORK/filesystem.manifest" "$OUT/$name.manifest"
