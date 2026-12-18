#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Compress the root filesystem. xz keeps the ISO small enough that a GitHub
# release asset (hard limit: 2 GiB per file) is usually possible.
set -euo pipefail
source "$ROOT/build/config.env"

# BCJ filter = better xz ratio for machine code. Only the x86 one is used: it is the long-proven setting
# for amd64; for arm64 we leave the filter out (squashfs-tools/kernel support for the arm64 BCJ filter
# is newer and a wrong guess would make the live image unmountable; the size cost is small).
BCJ=()
[ "$ARCH" = "amd64" ] && BCJ=(-Xbcj x86)

mkdir -p "$WORK/casper"
rm -f "$WORK/casper/filesystem.squashfs"

# What we leave out: caches (rebuilt on demand) and anything that must be unique per machine.
mksquashfs "$CHROOT" "$WORK/casper/filesystem.squashfs" \
  -comp xz "${BCJ[@]}" -b 1M -noappend -no-progress \
  -e boot/grub/grubenv \
  -wildcards -e 'var/cache/apt/archives/*.deb' -e 'var/lib/apt/lists/*' -e 'tmp/*'

du -sb "$CHROOT" | cut -f1 > "$WORK/filesystem.size"
ls -lh "$WORK/casper/filesystem.squashfs"
