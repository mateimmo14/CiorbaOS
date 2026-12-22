# fix-installer
Status: causes found, writing the fixes (uncommitted in the main tree).
- "No internet": welcome.conf checks http://archive.ubuntu.com, which now answers 403 (checked with curl 2026-12-22). Calamares 3.3.5 treats an HTTP error as offline, checks once at start, no retry when the entry is not required. Fix: list of plain-http URLs that answer 200 with a body; ciorbaapps tests the network itself and ignores hasInternet.
- "Alt desktop" missing in the sidebar: that ISO was c8f85fc, before the page existed. Not a bug.
- English text: upstream calamares_ro.ts has 437 empty strings, plus a few wrong ones ("%Ok", "Sistem de criptare"). Plan: our own calamares_ro.ts, compiled with lrelease on the build host to /usr/share/calamares/lang/calamares_ro.qm (Calamares looks there before its built-in one), with a dependency on ":/lang/calamares_ro" for the rest. Python steps: translations/ro/calamares-python.json through langpatch.
Next: write, test with PyQt5 (real Qt 5.15), extend calamares-apps-test.
