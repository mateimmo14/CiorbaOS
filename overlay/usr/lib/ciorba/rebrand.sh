#!/bin/sh
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Re-applies CiorbaOS identity. Idempotent and cheap.
#
# Why this exists: /usr/lib/os-release, /etc/lsb-release and the Ubuntu session
# files belong to Debian packages (base-files, ubuntu-session, ...). Every
# upgrade of those packages would silently put "Ubuntu" back. So we re-apply our
# identity from an apt/dpkg Post-Invoke hook (/etc/apt/apt.conf.d/99ciorba) and
# once while building the image.

# shellcheck source=/dev/null
. /usr/lib/ciorba/release.env   # OS_VERSION, OS_CODENAME

CODENAME_SUFFIX="${OS_CODENAME:+ ($OS_CODENAME)}"
PRETTY="CiorbaOS ${OS_VERSION%.*}${CODENAME_SUFFIX}"

# --- os-release ---------------------------------------------------------------
# ID_LIKE keeps Debian/Ubuntu-aware scripts (apt repos, installers) working.
# VERSION_CODENAME stays "noble" because third-party repo scripts use it to
# pick the right apt suite; the soup name lives in VERSION / PRETTY_NAME.
cat > /usr/lib/os-release.ciorba <<EOF
PRETTY_NAME="${PRETTY}"
NAME="CiorbaOS"
VERSION_ID="${OS_VERSION%.*}"
VERSION="${OS_VERSION}${CODENAME_SUFFIX}"
VERSION_CODENAME=noble
ID=ciorbaos
ID_LIKE="ubuntu debian"
HOME_URL="https://github.com/mateimmo14/CiorbaOS"
SUPPORT_URL="https://github.com/mateimmo14/CiorbaOS/issues"
BUG_REPORT_URL="https://github.com/mateimmo14/CiorbaOS/issues"
UBUNTU_CODENAME=noble
LOGO=ciorba-logo
EOF
if ! cmp -s /usr/lib/os-release.ciorba /usr/lib/os-release; then
  mv /usr/lib/os-release.ciorba /usr/lib/os-release
else
  rm -f /usr/lib/os-release.ciorba
fi
[ -e /etc/os-release ] || ln -s ../usr/lib/os-release /etc/os-release

# --- lsb-release: keep DISTRIB_ID=Ubuntu on purpose (software-properties,
# update tooling and PPAs check it), only the human-readable description changes.
cat > /etc/lsb-release <<EOF
DISTRIB_ID=Ubuntu
DISTRIB_RELEASE=24.04
DISTRIB_CODENAME=noble
DISTRIB_DESCRIPTION="${PRETTY}"
EOF

# --- login banners ------------------------------------------------------------
printf '%s \\n \\l\n\n' "${PRETTY}" > /etc/issue
printf '%s\n' "${PRETTY}" > /etc/issue.net

# --- only our own sessions (Bors, Polonic) are offered at the login screen ------
for f in /usr/share/wayland-sessions/ubuntu.desktop /usr/share/wayland-sessions/ubuntu-wayland.desktop \
         /usr/share/xsessions/ubuntu.desktop /usr/share/xsessions/ubuntu-xorg.desktop \
         /usr/share/wayland-sessions/gnome.desktop /usr/share/wayland-sessions/gnome-wayland.desktop \
         /usr/share/xsessions/gnome.desktop /usr/share/xsessions/gnome-xorg.desktop \
         /usr/share/xsessions/gnome-classic.desktop /usr/share/wayland-sessions/gnome-classic.desktop \
         /usr/share/xsessions/gnome-classic-xorg.desktop /usr/share/wayland-sessions/gnome-classic-wayland.desktop \
         /usr/share/xsessions/xfce.desktop; do
  if [ -f "$f" ] && ! grep -q '^NoDisplay=true' "$f"; then
    printf '\nNoDisplay=true\nHidden=true\n' >> "$f"
  fi
done

# --- renamed apps (Files -> Cămara, ...) ----------------------------------------
if [ -x /usr/lib/ciorba/rename-apps.py ]; then
  python3 /usr/lib/ciorba/rename-apps.py || true
fi
# --- missing Romanian translations (Ubuntu's own panels, dock prefs, ...) --------
# Merges /usr/share/ciorba/translations/<lang>/<domain>.json into the language
# pack catalogs; never overwrites a translation that already exists.
[ -x /usr/lib/ciorba/langpatch.py ] && /usr/lib/ciorba/langpatch.py || true
exit 0
