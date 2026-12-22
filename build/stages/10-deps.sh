#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Host tools needed to build the image.
set -euo pipefail
source "$ROOT/build/config.env"
export DEBIAN_FRONTEND=noninteractive

# The ISO's bootloader files are taken from the host's packages, so the host must be of the target
# architecture (amd64 builds need an x86 runner, arm64 builds need a native arm64 runner).
HOST_ARCH="$(dpkg --print-architecture)"
[ "$HOST_ARCH" = "$ARCH" ] || { echo "Building ARCH=$ARCH needs a $ARCH host (this one is $HOST_ARCH)." >&2; exit 1; }

case "$ARCH" in
  amd64) BOOT_PKGS="grub-pc-bin grub-efi-amd64-bin grub-efi-amd64-signed shim-signed" ;;
  arm64) BOOT_PKGS="grub-efi-arm64-bin grub-efi-arm64-signed shim-signed" ;;   # UEFI only: no BIOS on arm64
esac
if [[ ${BUILD_TARGET:-} == raspi5 ]]; then
  BOOT_PKGS="e2fsprogs fdisk xz-utils"
fi

apt-get update -qq
# shellcheck disable=SC2086  # BOOT_PKGS is a word list on purpose
apt-get install -y -qq --no-install-recommends \
  debootstrap ubuntu-keyring squashfs-tools xorriso \
  $BOOT_PKGS \
  mtools dosfstools rsync librsvg2-bin python3 python3-pil fonts-dejavu-core \
  gnupg ca-certificates curl git qttools5-dev-tools
