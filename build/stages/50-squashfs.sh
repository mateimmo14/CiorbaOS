#!/usr/bin/env bash
# Compress the root filesystem. xz keeps the ISO small enough that a GitHub
# release asset (hard limit: 2 GiB per file) is usually possible.
set -euo pipefail

mkdir -p "$WORK/casper"
rm -f "$WORK/casper/filesystem.squashfs"

# What we leave out: caches (rebuilt on demand) and anything that must be unique per machine.
mksquashfs "$CHROOT" "$WORK/casper/filesystem.squashfs" \
  -comp xz -Xbcj x86 -b 1M -noappend -no-progress \
  -e boot/grub/grubenv \
  -wildcards -e 'var/cache/apt/archives/*.deb' -e 'var/lib/apt/lists/*' -e 'tmp/*'

du -sb "$CHROOT" | cut -f1 > "$WORK/filesystem.size"
ls -lh "$WORK/casper/filesystem.squashfs"
