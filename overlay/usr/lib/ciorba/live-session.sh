#!/bin/sh
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Autostarted in the live session only: puts an "Install CiorbaOS" icon on the desktop.
# (The installed system removes this autostart entry during installation.)
grep -qw 'boot=casper' /proc/cmdline 2>/dev/null || exit 0

case "${DESKTOP_SESSION:-}:${XDG_CURRENT_DESKTOP:-}" in
  polonic:*|*:XFCE) polonic=1 ;;
  *) polonic=0 ;;
esac

# Keep existing partitions available for the installer in the live session.
if [ "$polonic" = 1 ]; then
  # thunar-volman opens sticks and discs by default on Polonic; the live user also has no password,
  # so a locked screen could not be unlocked.
  for prop in /automount-drives/enabled /automount-media/enabled /autobrowse/enabled; do
    xfconf-query -c thunar-volman -p "$prop" -n -t bool -s false || true
  done
  xfconf-query -c xfce4-screensaver -p /lock/enabled -n -t bool -s false || true
  # The screen stays on: nothing may cover the installer.
  xfconf-query -c xfce4-screensaver -p /saver/enabled -n -t bool -s false || true
  xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/dpms-enabled -n -t bool -s false || true
  xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/lock-screen-suspend-hibernate -n -t bool -s false || true
else
  gsettings set org.gnome.desktop.media-handling automount false || true
  gsettings set org.gnome.desktop.media-handling automount-open false || true
fi

DESK="$(xdg-user-dir DESKTOP 2>/dev/null)"
[ -n "$DESK" ] || DESK="$HOME/Desktop"
mkdir -p "$DESK"
LAUNCHER="$DESK/ciorba-installer.desktop"
cp /usr/share/applications/ciorba-installer.desktop "$LAUNCHER"
chmod +x "$LAUNCHER"
# Mark it as trusted so the desktop launches it instead of asking first.
if [ "$polonic" = 1 ]; then
  # xfdesktop trusts a launcher that carries the checksum of its current content
  sum="$(sha256sum "$LAUNCHER" | cut -d ' ' -f 1)"
  gio set -t string "$LAUNCHER" metadata::xfce-exe-checksum "$sum" 2>/dev/null || true
else
  gio set "$LAUNCHER" metadata::trusted true 2>/dev/null || true
  gio set "$LAUNCHER" metadata::caja-trusted true 2>/dev/null || true
fi
exit 0
