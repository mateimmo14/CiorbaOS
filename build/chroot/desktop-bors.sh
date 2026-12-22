#!/bin/bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# The Bors Desktop part of the image. Sourced by chroot/setup.sh (same shell: say, set -e), after the
# packages are installed and before the gsettings schemas are compiled.

say "Bors gsettings overrides"
# Our gsettings overrides: duplicate each section for the ':ubuntu' desktop so they
# win over Ubuntu's own ':ubuntu' sections no matter which session is running.
OV=/usr/share/glib-2.0/schemas/90_ciorba.gschema.override
# (sections that already carry a ':desktop' suffix, like the greeter ones, are left alone)
{ cat "$OV"; echo
  awk '/^\[/ { keep = ($0 !~ /:/) } keep { if ($0 ~ /^\[.*\]$/) { sub(/\]$/, ":ubuntu]") } print }' "$OV"
} > "$OV.tmp" && mv "$OV.tmp" "$OV"

say "sessions: Bors Desktop becomes the default"
# GDM ignores sessions marked Hidden/NoDisplay. Hiding Ubuntu's and stock GNOME's
# session entries leaves Bors as the only (and therefore default) session.
# (/usr/lib/ciorba/rebrand.sh repeats this after every dpkg run.)

say "enabling Bors shell extension for new users + the greeter"
# (also listed in the gsettings override; this makes sure the files are readable)
chmod -R a+rX /usr/share/gnome-shell/extensions/bors-shell@ciorba.os
glib-compile-schemas /usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas 2>/dev/null || true

say "login manager"
systemctl enable gdm3.service 2>/dev/null || true
