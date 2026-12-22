# Task 15: workflows and release
Status: finished, waiting for review by the main session. Nothing committed on the feature branch by this task.
Done: release.sh publishes every ISO; both workflows build a bors/polonic matrix with one release job each; new reusable .github/workflows/checks.yml (apt-smoke + all local tests) that both release jobs need; tests/release-test.sh with a fake gh.
Key fact: the arm64 QEMU boot test hung in 2 of the last 9 finished runs (no KVM on GitHub's arm runners; good boots take 145 to 265 s). It now blocks the release, so it gets two attempts of 20 minutes.
Next: first CI run; read the Checks jobs first, they have never run.
Files: .github/workflows/{build-iso,build-iso-arm64,checks}.yml, build/ci/release.sh, tests/release-test.sh
Untested: everything that needs GitHub's runners (matrix, checks.yml with real GTK/dpkg, the real gh).

## Error hunt before the next build (2026-12-22, about 16:55; nothing in the code was changed)
No ISO build was running, only throwaway test runs. The look fix, boot-test.py and lrelease changes are still uncommitted.
1. Commit with `git add` of BOTH new paths: overlay/etc/X11/Xsession.d/96ciorba-polonic (packages.py stops the build without it) and overlay/etc/xdg/xdg-polonic/xdg-desktop-portal/ (left out silently). In a clean clone with everything added, image-build, packages, polonic-config and boot-test tests pass.
2. Real bug: the installer slideshow is a blank white box, on both editions. qml-module-qtquick-window2 is missing from build/packages.list. Already added in the ci/install-test worktree (uncommitted), not in the main tree.
3. "Toggle log" on the install page is English and is not in build/installer/calamares_ro.ts.
4. Install run 51082715555: all five installations finished. The two failures on the ISO with Bors: "bors" was covered by our screensaver (seen); "bors-polonic" has the same message (not looked at). The three Polonic ones "did not restart": in "polonic" casper waited on the SERIAL console for ENTER, but install-test.py presses it on the keyboard (g.key("ret")); send "\n" on the serial socket. The other two were not looked at. No installed system has been booted yet.
5. stock_look() was right on 4 real stock-look frames and on all "after" probe frames that had a picture.
