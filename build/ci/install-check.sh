#!/bin/bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Runs as root in an INSTALLED CiorbaOS, started by build/ci/install-test.py over the serial console.
#
#   install-check.sh boot EDITION "DESKTOPS" AUTOLOGIN "PACKAGES"   before anybody types a password
#   install-check.sh session EDITION                                once somebody is logged in
#   install-check.sh restart AUTOLOGIN                              after one more restart, before anybody logs in
#   install-check.sh journal                                        units that failed at any time since the start
#
# One line per check: "OK name", "FAIL name: why" or "INFO name: value". install-test.py counts the FAIL lines.
export LC_ALL=C.UTF-8
USER_NAME=ana
ok()   { echo "OK $*"; }
fail() { echo "FAIL $*"; }
info() { echo "INFO $*"; }
# name, what was found, what is right
same() { if [ "$2" = "$3" ]; then ok "$1: $2"; else fail "$1: '$2', expected '$3'"; fi; }

graphical() {  # the user's graphical login session, or nothing
  loginctl list-sessions --no-legend | while read -r id _ name _; do
    if [ "$name" = "$USER_NAME" ] && loginctl show-session "$id" -p Type --value | grep -qE 'x11|wayland'; then
      echo "$id"; break
    fi
  done
}

started() {  # wait for the end of the start, then look for units that are failed now
  local text
  info "system state: $(timeout 240 systemctl is-system-running --wait)"
  text=$(systemctl --failed --no-legend --plain | awk '{print $1}' | xargs)
  if [ -z "$text" ]; then ok "no failed systemd units"; else fail "failed systemd units: $text"; fi
}

automatic_login() {  # yes|no: what the installer was told
  local text=no
  for _ in $(seq 40); do [ -n "$(graphical)" ] && break; [ "$1" = yes ] || break; sleep 3; done
  if [ -n "$(graphical)" ]; then text=yes; fi
  same "automatic login" "$text" "$1"
}

# A unit that failed and was started again is not in `systemctl --failed`, but the user saw the failure on the
# boot screen. When units wait for each other in a circle, systemd drops one of them, not always the same one.
# Only messages of the system's own systemd (PID 1) count; the earliest ones come through the kernel's log.
journal() {
  local log unit units why
  log=$(journalctl -b -o cat --no-pager _PID=1 + _TRANSPORT=kernel SYSLOG_IDENTIFIER=systemd)
  if [ -z "$log" ]; then fail "the journal of this start is empty"; return; fi
  why=$(grep -E 'ordering cycle on|deleted to break|Unable to break cycle' <<<"$log" | sort -u | paste -sd ';' -)
  if [ -z "$why" ]; then ok "no ordering cycle"; else fail "ordering cycle: $why"; fi
  units=$(sed -nE -e 's/^([^ ]+): Failed with result .*/\1/p' -e '/^Failed to start /{s///;s/ - .*//;s/\.$//;p;}' <<<"$log" | sort -u)
  if [ -z "$units" ]; then ok "no unit failed since the start"; return; fi
  while read -r unit; do
    why=$(journalctl -b -u "$unit" -o short-monotonic --no-pager | grep -m1 -iE 'fail|error|cannot|denied')
    fail "$unit failed since the start (now $(systemctl is-active "$unit")): $why"
  done <<<"$units"
}

boot() {
  local edition=$1 desktops=$2 autologin=$3 packages=$4 dm=lightdm d f p text
  case " $desktops " in *" bors "*) dm=gdm3 ;; esac
  started

  same "login manager chosen" "$(xargs basename < /etc/X11/default-display-manager)" "$dm"
  same "login manager link" "$(basename "$(readlink -f /etc/systemd/system/display-manager.service)" .service | sed 's/^gdm$/gdm3/')" "$dm"
  if systemctl is-active -q display-manager; then ok "login manager runs"; else fail "login manager does not run"; fi
  text=""
  for p in gdm3 lightdm sddm; do
    if [ $p != $dm ] && pgrep -x $p >/dev/null; then text+=" $p"; fi
  done
  if [ -z "$text" ]; then ok "only one login manager runs"; else fail "other login managers run:$text"; fi

  same "edition" "$(cat /etc/ciorba/edition)" "DESKTOP=$edition"
  for d in $desktops; do
    f=$(ls /usr/share/{x,wayland-}sessions/"$d".desktop 2>/dev/null | xargs)
    if [ -n "$f" ]; then ok "session files of $d: $f"; else fail "no session file of $d"; fi
  done
  text=$(find /usr/share/xsessions /usr/share/wayland-sessions -name '*.desktop' 2>/dev/null | sort | xargs)
  info "all sessions: $text"
  if [ -e /var/lib/ciorba/apps-not-installed ]; then
    fail "apps-not-installed: $(xargs < /var/lib/ciorba/apps-not-installed)"
  else ok "apps-not-installed is absent"; fi
  for p in $packages; do
    if [ "$(dpkg-query -W -f '${db:Status-Status}' "$p" 2>/dev/null)" = installed ]; then ok "package $p"; else fail "package $p is not installed"; fi
  done

  automatic_login "$autologin"
  info "gdm: $(grep -hiE '^ *(Automatic|DefaultSession)' /etc/gdm3/custom.conf 2>/dev/null | xargs)"
  info "lightdm: $(grep -rhE '^ *(autologin|user-session)' /etc/lightdm 2>/dev/null | xargs)"
  info "accounts: $(xargs < /var/lib/AccountsService/users/$USER_NAME 2>/dev/null)"

  same "resolv.conf" "$(readlink /etc/resolv.conf)" "../run/systemd/resolve/stub-resolv.conf"
  if [ -e /etc/resolv.conf.ciorba-bak ]; then fail "resolv.conf backup left behind"; fi
  if timeout 20 getent ahosts archive.ubuntu.com >/dev/null; then ok "DNS"; else fail "DNS does not resolve"; fi
  if timeout 200 apt-get -q update >/tmp/apt.log 2>&1 && ! grep -qE '^(W|E|Err)' /tmp/apt.log; then ok "apt-get update"
  else fail "apt-get update: $(grep -E '^(W|E|Err)' /tmp/apt.log | head -3 | xargs -0 | tr '\n' ' ')"; fi

  text=$(dpkg-query -W -f '${Package} ${db:Status-Abbrev}\n' 'calamares*' 'casper*' 2>/dev/null | awk '$2 != "un"' | xargs)
  for f in /etc/calamares /usr/share/calamares /usr/lib/ciorba/calamares-modules /usr/bin/ciorba-installer \
           /usr/share/applications/ciorba-installer.desktop /etc/xdg/autostart/ciorba-live-session.desktop \
           /etc/casper.conf /var/lib/ciorba/live /etc/sudoers.d/casper; do
    if [ -e $f ]; then text+=" $f"; fi
  done
  if [ -z "$text" ]; then ok "nothing of calamares or casper left"; else fail "left from the live system: $text"; fi
  if getent passwd ciorba >/dev/null; then fail "the live user still exists"; else ok "no live user"; fi
  text=$(dpkg --audit | head -5 | xargs)
  if [ -z "$text" ]; then ok "dpkg database is clean"; else fail "dpkg --audit: $text"; fi
  if timeout 60 apt-get -qq check >/tmp/apt.log 2>&1; then ok "apt dependencies"; else fail "apt-get check: $(head -c 300 /tmp/apt.log)"; fi

  same "time zone" "$(readlink -f /etc/localtime)" /usr/share/zoneinfo/Europe/Bucharest
  same "language" "$(sed -n 's/^LANG=//p' /etc/default/locale | tr -d '"')" ro_RO.UTF-8
  same "keyboard" "$(sed -n 's/^XKBLAYOUT=//p' /etc/default/keyboard | tr -d '"')" ro
  same "host name" "$(hostname)" ciorba
  same "machine id" "$(tr -d '\n' < /etc/machine-id | wc -c | tr -d ' ')" 32
  case " $(id -nG $USER_NAME) " in *" sudo "*) ok "the user can use sudo" ;; *) fail "the user is not in sudo: $(id -nG $USER_NAME)" ;; esac
  info "root: $(findmnt -no SOURCE,FSTYPE,SIZE,USED /)"
  info "firmware: $([ -d /sys/firmware/efi ] && echo UEFI || echo BIOS)"
  info "swap: $(swapon --noheadings --show=NAME,SIZE | xargs)"
  text=$(findmnt --verify 2>&1 | grep -E '\[E\]' | xargs)
  if [ -z "$text" ]; then ok "fstab"; else fail "fstab: $text"; fi
  if grep -qE 'ttyS0|console=' /proc/cmdline; then fail "live kernel options kept: $(cat /proc/cmdline)"; else ok "kernel options: $(cat /proc/cmdline)"; fi
}

session() {
  local edition=$1 id shell memory
  id=$(graphical)
  if [ -z "$id" ]; then fail "nobody is logged in"; return; fi
  info "login session: $(loginctl show-session "$id" -p Type -p Desktop -p Active -p State | xargs)"
  shell=none
  if pgrep -u $USER_NAME -x gnome-shell >/dev/null; then shell=bors; fi
  if pgrep -u $USER_NAME -x xfwm4 >/dev/null; then shell=polonic; fi
  same "desktop after login" "$shell" "$edition"
  if [ "$shell" = bors ]; then
    info "extensions: $(sudo -u $USER_NAME DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u $USER_NAME)/bus" \
      gnome-extensions list --enabled --details 2>/dev/null | grep -E '^[a-z]|State' | xargs)"
  fi
  if pgrep -u $USER_NAME -f /usr/bin/ciorba-welcome >/dev/null; then ok "Bun venit opened"; else fail "Bun venit did not open"; fi
  local units
  units=$(sudo -u $USER_NAME XDG_RUNTIME_DIR="/run/user/$(id -u $USER_NAME)" systemctl --user --failed --no-legend --plain | awk '{print $1}' | xargs)
  if [ -z "$units" ]; then ok "no failed user units"; else fail "failed user units: $units"; fi
  units=$(systemctl --failed --no-legend --plain | awk '{print $1}' | xargs)
  if [ -z "$units" ]; then ok "still no failed systemd units"; else fail "failed systemd units after login: $units"; fi
  units=$(find /var/crash -name '*.crash' 2>/dev/null | xargs)
  if [ -z "$units" ]; then ok "no crash reports"; else fail "crash reports: $units"; fi
  memory() { free -m | awk '/^Mem/ {print "used " $2-$7 " MB of " $2 " MB (available " $7 ")"} /^Swap/ {print "swap " $3 " MB"}' | xargs; }
  info "memory with Bun venit open: $(memory)"
  pkill -u $USER_NAME -f /usr/bin/ciorba-welcome
  sleep 20
  info "memory at the empty desktop: $(memory)"
  info "largest: $(ps -eo rss=,comm= --sort=-rss | head -12 | awk '{printf "%s %d MB, ", $2, $1/1024}')"
}

case "$1" in
  boot) shift; boot "$@" ;;
  session) shift; session "$@" ;;
  restart)
    started
    if systemctl is-active -q display-manager; then ok "login manager runs"; else fail "login manager does not run"; fi
    automatic_login "$2"
    journal ;;
  journal) journal ;;
  *) echo "usage: install-check.sh boot|session|restart|journal ..." >&2; exit 2 ;;
esac
