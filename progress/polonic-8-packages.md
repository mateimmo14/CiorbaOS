# Task 8: package split (design 3, 11.8)

Status: DONE, uncommitted, waiting for review. packages-test and memory-test pass on macOS; dpkg/apt parts untested.
Files: build/updates/{packages.py,repository.sh,refresh-component.sh,README.md}, tests/apt-smoke.sh, tests/packages-test.py.

## Facts
- `translations/` has been in `ciorba-themes` in every published version, so it stays there (the design said "in no package").
- The feed holds v1.0.0 at most (1.1.0 was never published). Compared with the file lists of every published .deb:
  only rename-apps.py, langpatch.py (desktop -> release) and os.ciorba.Connect.desktop (tools -> desktop) change owner.
- v2 component versions are `2.<revision>`; Breaks/Replaces use `(<< 2~)`.

## Contract for the image build (task 14), must land in the same push
- Stage 40 copies every .deb except screensavers: it must copy only `packages.py --components "$DESKTOP"`, minus screensavers.
- `packages.py --exclude-list "$DESKTOP"` = rsync patterns for BOTH rsync calls (art and overlay), also drops __pycache__.
- /usr/share/ciorba/desktops/<other>/ gets ciorba-desktop-polonic_*_all.deb (Bors ISO) or ciorba-desktop_*_all.deb (Polonic ISO).

## For the workflows (task 15)
- No workflow runs tests/apt-smoke.sh. It needs dpkg-dev apt-utils gnupg fakeroot and the rendered art.

Untested: building the .debs, tests/apt-smoke.sh (never run), a real upgrade.

## CI fixes (in progress)
apt-smoke.sh stopped at its first simulated upgrade, tst_extras.qml needs the software renderer. Iterating on the throwaway
branch `ci/checks` (only checks.yml, push trigger). Real fixes go back uncommitted; the branch gets deleted afterwards.
