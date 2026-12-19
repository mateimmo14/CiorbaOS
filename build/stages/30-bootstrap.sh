#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Create a minimal Ubuntu root filesystem.
set -euo pipefail
source "$ROOT/build/config.env"

umount_all() { # safe to call when nothing is mounted
  for m in dev/pts dev proc sys run; do umount -lf "$CHROOT/$m" 2>/dev/null || true; done
}
umount_all
rm -rf "$CHROOT"
mkdir -p "$CHROOT"

debootstrap --arch="$ARCH" --variant=minbase \
  --components=main,restricted,universe,multiverse \
  --include=ca-certificates,gnupg \
  "$UBUNTU_SUITE" "$CHROOT" "$MIRROR"
