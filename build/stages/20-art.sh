#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Render all artwork (wallpapers, logos, plymouth frames, Calamares slides).
set -euo pipefail
rm -rf "$ART"
mkdir -p "$ART"
python3 -I "$ROOT/artwork/generate.py" "$ART"
