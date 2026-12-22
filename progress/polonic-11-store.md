# polonic-11-store (task 11: Store)
Status: DONE, waiting for review.
Done: Polonic ordering (apt first), catalog "alt" (kdenlive, lutris, gnome-builder), Murături entry for Polonic only, shared-runtime line, PROTECTED_APT additions in Store + helper, tests (new tests/store-session-test.py).
Half-done / next: nothing in this task. Task 8: ciorba-store has no dependency on ciorba-gusturi, which should own ciorba_session.py (the Store falls back to Bors behaviour without it). Task 10: ciorba-welcome still treats a desktop:<id> line as an app name.
Files: overlay/usr/bin/ciorba-store, overlay/usr/lib/ciorba/store-helper, overlay/usr/share/ciorba-store/catalog.json, tests/store-protected-test.py, tests/store-session-test.py
Facts (noble Packages indexes, amd64 + arm64, https://archive.ubuntu.com/ubuntu/dists/noble/ and https://ports.ubuntu.com/ubuntu-ports/dists/noble/): kdenlive, gnome-builder, lutris, deja-dup are real debs; telegram-desktop and flatseal are absent; firefox, thunderbird, chromium-browser are snap transitional debs. The Store never reads /var/lib/ciorba/apps-not-installed.
Untested: GUI (no GTK here; tests ran with a stub gi), real apt-cache/flatpak output, root helper on a system.
