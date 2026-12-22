#!/bin/bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# The Polonic Desktop part of the image. Sourced by chroot/setup.sh (same shell: say, set -e), after the
# packages are installed and before the gsettings schemas are compiled.

say "Polonic is the light edition: no GNOME Shell"
for package in gnome-shell gdm3; do
  if [ "$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null)" = installed ]; then
    echo "FATAL: $package got into the Polonic image (try: apt-cache rdepends --installed $package)" >&2
    exit 1
  fi
done

say "login manager: LightDM"
# lightdm.service refuses to start unless /etc/X11/default-display-manager names it, and it has no
# [Install] section: display-manager.service must link to it. The script writes both and the debconf
# answer; casper then adds the live user's automatic login, and user-session=polonic picks the session.
/usr/lib/ciorba/set-display-manager
if [ "$(cat /etc/X11/default-display-manager)" != /usr/sbin/lightdm ] ||
   [ "$(basename "$(readlink /etc/systemd/system/display-manager.service)")" != lightdm.service ]; then
  echo "FATAL: LightDM is not the login manager" >&2
  exit 1
fi

say "default terminal: xfce4-terminal"
update-alternatives --set x-terminal-emulator /usr/bin/xfce4-terminal.wrapper
