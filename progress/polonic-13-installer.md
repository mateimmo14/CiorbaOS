# Task 13: installer, extra desktops (design 8, 11.13)

Status: DONE. Main part committed; the follow-ups below are uncommitted, waiting for review.

## Follow-ups done
- set-display-manager picks only login managers whose dpkg state is "installed"; without a readable database it decides by files as before.
- `store-helper desktop-install <bors|polonic>` (existing polkit action) adds the other desktop completely or puts the packages back.
  The Calamares job calls the same command in the target, and Bun venit calls it for the retry of both desktops.
  Exit 0 done, 4 done but login settings failed, anything else not installed. It never restarts the login manager.
- Bun venit asks for a restart when /etc/X11/default-display-manager changed.
- "Ciorbă simplă" preset text is true on both ISOs.
- New tests/store-desktop-test.py. Also passing on macOS: display-manager-test, tools-session-test, store-protected-test, calamares-apps-test (stand-ins).

## Contract for tasks 8 and 14
- /usr/share/ciorba/desktops/<id>/packages.list = build/packages-<id>.list (the "iso only" part may stay) plus the session .deb
  (ciorba-desktop-polonic in polonic/, ciorba-desktop in bors/). Only the OTHER edition's folder. It stays on the installed system for the retry.
- /etc/ciorba/edition with DESKTOP=<id>.
- The build rewrites `var current = "bors"` in /usr/share/calamares/branding/ciorba/Desktops.js.
- store-helper and set-display-manager must come from the same release.

## Facts
- Calamares 3.3.5 (https://github.com/calamares/calamares/tree/v3.3.5): a Python exception in a job fails the installation.
- gdm3 46.2 postinst does not start GDM; it only relinks files and asks for a reload.

## Untested
QML page, slideshow, real GTK banner, pkexec, real apt/dpkg (including the clean-up after a failure), any real installation.
