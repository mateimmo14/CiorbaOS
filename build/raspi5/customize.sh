#!/bin/bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# Adapt the live installer and packages for the Pi 5's native firmware.
set -euo pipefail

rsync -a --chown=0:0 "$ROOT/build/raspi5/rootfs/" "$CHROOT/"
sed -i 's/^linux-image-generic$/linux-image-raspi/; /^grub2-common$/d; /^grub-common$/d; /^efibootmgr$/d' "$CHROOT/build/packages.list"
: > "$CHROOT/build/packages-arm64.list"

calamares="$CHROOT/etc/calamares"
sed -i '/^instances:$/a - id:       raspi5\n  module:   shellprocess\n  config:   shellprocess_raspi5.conf' "$calamares/settings.conf"
sed -i 's/^  - grubcfg$/  - shellprocess@raspi5/; /^  - bootloader$/d' "$calamares/settings.conf"
# The firmware reads the first FAT partition directly on a stock Pi.
sed -i '/^partitionLayout:$/a\    - name: "PIBOOT"\n      filesystem: "fat32"\n      onlyPresentWithEncryption: false\n      mountPoint: "/boot/firmware"\n      size: "512M"' "$calamares/modules/partition.conf"
sed -i '/^defaultFileSystemType:/i defaultPartitionTableType: msdos' "$calamares/modules/partition.conf"
sed -i 's/^availableFileSystemTypes:.*/availableFileSystemTypes: [ "ext4" ]/' "$calamares/modules/partition.conf"
