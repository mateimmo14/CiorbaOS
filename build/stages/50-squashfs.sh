#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Compress the root filesystem.
#   Bors: xz keeps the ISO small enough that a GitHub release asset (hard limit: 2 GiB per file)
#   is usually possible.
#   Polonic: the ISO is smaller anyway, so zstd in small blocks: old CPUs unpack it much faster and
#   small reads waste less RAM. The Noble kernel reads both.
set -euo pipefail
source "$ROOT/build/config.env"

# BCJ filter = better xz ratio for machine code. Only the x86 one is used: it is the long-proven setting
# for amd64; for arm64 we leave the filter out (squashfs-tools/kernel support for the arm64 BCJ filter
# is newer and a wrong guess would make the live image unmountable; the size cost is small).
COMP=(-comp xz)
[ "$ARCH" = "amd64" ] && COMP+=(-Xbcj x86)
COMP+=(-b 1M)
if [ "$DESKTOP" = "polonic" ]; then
  COMP=(-comp zstd -Xcompression-level 19 -b 256K)
fi

mkdir -p "$WORK/casper"
rm -f "$WORK/casper/filesystem.squashfs"

# What we leave out: caches (rebuilt on demand) and anything that must be unique per machine.
mksquashfs "$CHROOT" "$WORK/casper/filesystem.squashfs" \
  "${COMP[@]}" -noappend -no-progress \
  -e boot/grub/grubenv \
  -wildcards -e 'var/cache/apt/archives/*.deb' -e 'var/lib/apt/lists/*' -e 'tmp/*'

du -sb "$CHROOT" | cut -f1 > "$WORK/filesystem.size"
ls -lh "$WORK/casper/filesystem.squashfs"
