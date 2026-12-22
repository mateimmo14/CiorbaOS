#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# CiorbaOS ISO builder.  Run as root on Ubuntu 24.04 (the GitHub workflow does
# exactly this; see .github/workflows/build-iso.yml).
#
#   sudo ./build/build.sh            # full build -> out/ciorbaos-<version>-amd64.iso
#   sudo DESKTOP=polonic ./build/build.sh   # the light edition -> out/ciorbaos-polonic-<version>-amd64.iso
#   sudo STAGES="iso" ./build/build.sh   # re-run only some stages
#
# Stages (run in this order): deps art bootstrap customize squashfs iso
#
# Why a hand-rolled pipeline instead of live-build/Cubic?  The stages are tiny,
# readable, and behave identically on a laptop and on a CI runner.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=build/config.env
source "$ROOT/build/config.env"

export ROOT
export WORK="${WORK:-$ROOT/work}"
export OUT="${OUT:-$ROOT/out}"
export CHROOT="$WORK/rootfs"
export ISO_DIR="$WORK/iso"
export ART="$WORK/art"
STAGES="${STAGES:-deps art bootstrap customize squashfs iso}"

[ "$(id -u)" -eq 0 ] || { echo "Run me as root (sudo)." >&2; exit 1; }

log() { printf '\n\033[1;31m🍲 %s\033[0m\n' "$*"; }

for s in $STAGES; do
  case "$s" in
    deps)      log "Installing build dependencies";   bash "$ROOT/build/stages/10-deps.sh" ;;
    art)       log "Rendering artwork";               bash "$ROOT/build/stages/20-art.sh" ;;
    bootstrap) log "Bootstrapping Ubuntu $UBUNTU_SUITE"; bash "$ROOT/build/stages/30-bootstrap.sh" ;;
    customize) log "Cooking the root filesystem";     bash "$ROOT/build/stages/40-customize.sh" ;;
    squashfs)  log "Compressing filesystem.squashfs"; bash "$ROOT/build/stages/50-squashfs.sh" ;;
    iso)       log "Assembling the ISO";              bash "$ROOT/build/stages/60-iso.sh" ;;
    raspi5)    log "Assembling the Pi 5 USB installer"; bash "$ROOT/build/raspi5/image.sh" ;;
    *) echo "Unknown stage: $s" >&2; exit 2 ;;
  esac
done

log "Done. Output directory: $OUT"
