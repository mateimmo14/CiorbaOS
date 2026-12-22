# Polonic task 1: package lists and edition switch

Status: DONE (files written, tests pass). Nothing committed, pushed or staged in the project repo. Only this progress file was pushed to the handoff branch.

Done:
- build/packages.list: Bors names removed (145 names left, same header and comments kept).
- build/packages-bors.list: 59 names, including `# --- iso only ---` (7 names: wine wine64 tesseract-ocr-eng gnome-tweaks printer-driver-gutenprint printer-driver-brlaser hplip).
- build/packages-polonic.list: 41 names, including `# --- iso only ---` (lightdm lightdm-gtk-greeter).
- build/packages-polonic-amd64.list (4 names), build/packages-polonic-arm64.list (1 name).
- build/config.env: DESKTOP switch (bors default, polonic), DESKTOP_NAME, ISO_EDITION, ISO_LABEL, ISO_NAME. Unknown DESKTOP exits 1 like ARCH. OS_VERSION, OS_CODENAME, default label and ISO name unchanged.
- tests/package-lists-test.py: 204-name Bors set hard-coded; PASSES (`python3 -I tests/package-lists-test.py`, exit 0).
- noble index check (archive.ubuntu.com amd64, ports.ubuntu.com arm64, noble + noble-updates, 4 components): every polonic name found. No name is virtual-only.
- Depends closure of common+polonic lists (approximate resolver): no gnome-shell/gdm3/nautilus/snapd. First attempt showed gnome-shell via network-manager-gnome's alternative `gnome-shell | policykit-1-gnome`; apt prefers the already-selected policykit-1-gnome, so it is not pulled.

Key facts / problems:
- build/chroot/setup.sh:27 and build/stages/40-customize.sh:57 still read only packages.list (+ packages-$ARCH.list). Until the later package-split task changes them, a Bors ISO built from this tree would LOSE the 59 bors packages (incl. gdm3, gnome-shell). Do not build or release before that task lands.
- tests/hardware-test.py:177 asserts fprintd is in packages.list; it now lives in packages-bors.list, so the test FAILS (rc=1). Not my file; needs updating.
- tests/services-test.py and tests/memory-test.py still pass.
- Design section 1 says polonic closure is 1204 packages; my approximate resolver gives 1266 (amd64), 1228 (arm64). Only apt-get -s can settle it.

Untested: apt simulation (apt-get -s) on amd64/arm64 not run (no dpkg on this Mac). No build.

Follow-up (done):
- tests/hardware-test.py: fprintd and libpam-fprintd are looked up in packages.list + packages-bors.list (the check is not weakened). PASS.
- tests/services-test.py: cups-browsed must be absent from every build/packages*.list (was: packages.list only). PASS.
- tests/memory-test.py: zram and earlyoom are still in the common list. PASS, no change.
- Other tests that name the lists: none read them (app-grid, calamares-apps, piper, store-protected only mention "packages" in other senses). tests/apt-smoke.sh needs dpkg (Linux, not run here).
- Results on macOS: package-lists-test PASS, hardware-test PASS, services-test PASS, memory-test PASS.
- Still open: build/chroot/setup.sh:27 and build/stages/40-customize.sh:57 read only packages.list until the package-split task lands.
