# Task 13: installer, extra desktops (design 8, 11.13)

Status: main part committed; follow-ups in progress (login manager check against dpkg, retry helper for both desktops, preset text, screensaver report).

## Done
- New page packagechooserq@desktops (branding/ciorba/Desktops.qml + Desktops.js, modules/packagechooser_desktops.conf), between presets and apps.
- ciorbaapps: desktops first, one transaction with --no-remove, download first with a time limit, packages taken out again on failure,
  `desktop:<id>` noted in /var/lib/ciorba/apps-not-installed. Exceptions are contained. Login settings run last, also offline.
- Per edition: ciorba-screensavers on the Bors ISO only, libreoffice-gtk3 on Polonic, wine + wine64 in the games preset (skipped if installed).
- shellprocess_cleanup.conf uses set-display-manager instead of the gdm3 name. The slideshow names the ISO's own desktop.
- tests/calamares-apps-test.py passes on macOS (with a YAML and an apt-cache stand-in). tests/tst_extras.qml has a Desktops case, NOT run.

## Contract for tasks 8 and 14
- /usr/share/ciorba/desktops/<id>/packages.list = build/packages-<id>.list (the "iso only" part may stay, the job cuts it), plus exactly
  the session .deb: ciorba-desktop-polonic_*_all.deb in polonic/, ciorba-desktop_*_all.deb in bors/. Only the OTHER edition's folder.
- /etc/ciorba/edition with DESKTOP=<id>.
- The build rewrites the line `var current = "bors"` in /usr/share/calamares/branding/ciorba/Desktops.js.

## Facts
- Calamares 3.3.5 (https://github.com/calamares/calamares/tree/v3.3.5): a Python exception in a job fails the installation (src/libcalamares/PythonJob.cpp).
- Recomputed from the noble indexes: Polonic on Bors 12 MiB / 68-71 MB, Bors on Polonic 207 MiB / 734-767 MB.

## Untested
QML page and slideshow, real apt/dpkg (including the clean-up after a failure), any real installation.

Follow-ups: login manager check done; store-helper desktop-install written and shared by the installer job. Next: Bun venit, tests, preset text.
