# fix-installer
Status: DONE, uncommitted in the main tree, waiting for review. Nothing ran on a booted image.
- "No internet": welcome.conf checked http://archive.ubuntu.com, which answers 403; Calamares 3.3.5 counts an HTTP error as offline and checks once, at start (https://github.com/calamares/calamares/blob/v3.3.5/src/libcalamares/network/Manager.cpp). Now three plain-http URLs that answer 200 with a body. ciorbaapps tests the network itself (curl, about a minute at most) and no longer reads hasInternet.
- English text: build/installer/{calamares,kb}_ro.ts, compiled by lrelease on the build host (stage 40, qttools5-dev-tools in stage 10) to /usr/share/calamares/lang/. calamares_ro depends on the built-in ":/lang/calamares_ro" for all other texts. Python steps: translations/ro/calamares-python.json.
- Shown with real Qt 5.15 and the Romanian catalogue extracted from noble's 3.3.5-0ubuntu4 amd64 binary: ours win, none of the 855 texts is lost.
- Hidden: "Known issues" button (same page as Support), "require strong passwords" box (no rules exist).
- "Alt desktop" missing in the screenshots: ISO c8f85fc is older than that page.
Files: build/installer/, build/stages/10-deps.sh, 40-customize.sh, welcome.conf, users.conf, ciorbaapps/main.py, calamares-python.json, tests/calamares-apps-test.py.
Untested: noble's lrelease, the built image, a real installation. Next CI screenshots must show no internet warning, Romanian texts, and "Alt desktop" in the sidebar.

## Follow-up (2026-12-22, afternoon)
Status: 1. stand-in for lrelease in tests/image-build-test.py. 2. Real install test (branch ci/install-test, own worktree): today install-test.py only boots the ISO with an empty disk beside it and then boots that empty disk; it never starts Calamares. Rewriting it to drive the real installer.
First real run dispatched (branch ci/install-test, ISOs of run 51070729946, installer files patched live): five scenarios, UEFI and BIOS. The lrelease stand-in is done in the main tree (uncommitted).
Found by the second run: Calamares runs all 31 jobs on a real disk for Bors and Polonic, BIOS and UEFI. Faults fixed on ci/install-test: white slideshow (qml-module-qtquick-window2 missing), screensaver over the installer, English casper message, RAM limit too tight for 2 GB PCs. Third run started; the installed system itself is not checked yet.
Third run stopped on a test bug (fixed). Two rehearsal runs on the old ISOs to try the checks of the installed system; the deciding run uses the ISOs of build 51090105559, unpatched.

## Install test, evening of 2026-12-22
All five scenarios passed on build 51090105559 without patches (runs 51099113001, 51099121394, 51099849955, 51099858497, 51099866026). They missed accounts-daemon.service failing once at boot and recovering (seen in 51099866026).
Now install-test.py fails on any system unit that failed since the start (journal of PID 1), saves the full journal of every start, and restarts the installed disk 5 times in the scenarios bors and polonic-autologin. In the main tree uncommitted and on ci/install-test. Not run yet: waits for the final build number. Dispatch: install-test.yml, --ref ci/install-test, scenario=all, run_id=<build>.
Install test now also fails on systemd ordering cycles (all five earlier runs had one from mnt-hgfs.mount). Waiting for the ISOs of build 51107404420, then scenario=all runs on them from ci/install-test.
Build 51107404420 was cancelled (no ISOs). The release candidate is build 51119807345; scenario=all starts from ci/install-test (5b3ba4e) when its two ISOs exist.
Early run 51120167502 (polonic-autologin, ISO of 51107404420) passed: six starts without ordering cycle or failed unit. Deciding run: 51125222797 (all five scenarios, build 51119807345). Open: a picture of the boot splash background (20-boot was black).
Deciding run 51125222797 (build 51119807345, unpatched): all five scenarios passed, 15 checked starts without ordering cycle or failed unit, every picture looked at. 2 GB Polonic: 633-639 MB at the empty desktop. Left, cosmetic: the boot splash is brown on UEFI but still black behind the logo on BIOS (polonic-bors, 20-boot).
