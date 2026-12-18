#!/usr/bin/env bash
# Host tools needed to build the image.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

apt-get update -qq
apt-get install -y -qq --no-install-recommends \
  debootstrap ubuntu-keyring squashfs-tools xorriso \
  grub-pc-bin grub-efi-amd64-bin grub-efi-amd64-signed shim-signed \
  mtools dosfstools rsync librsvg2-bin python3 python3-pil fonts-dejavu-core \
  gnupg ca-certificates
