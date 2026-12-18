#!/usr/bin/env bash
# Render all artwork (wallpapers, logos, plymouth frames, Calamares slides).
set -euo pipefail
rm -rf "$ART"
mkdir -p "$ART"
python3 -I "$ROOT/artwork/generate.py" "$ART"
