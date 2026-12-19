#!/bin/sh
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Autostarted in the live session only: puts an "Install CiorbaOS" icon on the desktop.
# (The installed system removes this autostart entry during installation.)
grep -qw 'boot=casper' /proc/cmdline 2>/dev/null || exit 0

# Keep existing partitions available for the installer in the live session.
gsettings set org.gnome.desktop.media-handling automount false || true
gsettings set org.gnome.desktop.media-handling automount-open false || true

DESK="$(xdg-user-dir DESKTOP 2>/dev/null)"
[ -n "$DESK" ] || DESK="$HOME/Desktop"
mkdir -p "$DESK"
LAUNCHER="$DESK/ciorba-installer.desktop"
cp /usr/share/applications/ciorba-installer.desktop "$LAUNCHER"
chmod +x "$LAUNCHER"
# Mark it as trusted so GNOME/DING launches it instead of asking "Allow Launching?"
gio set "$LAUNCHER" metadata::trusted true 2>/dev/null || true
gio set "$LAUNCHER" metadata::caja-trusted true 2>/dev/null || true
exit 0
