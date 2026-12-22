# Task 8: package split (design 3, 11.8)

Status: DONE. The package split is committed; the CI fixes below are uncommitted, waiting for review.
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

## CI fixes: both jobs green
Run: https://github.com/mateimmo14/CiorbaOS/actions/runs/51071978332 (throwaway branch ci/checks, deleted afterwards).
- tests/apt-smoke.sh: the fixture's gsconnect had other Depends in the fake archive than in the installed system, so apt planned
  an extra upgrade. A test fault, not a packaging one. Failures now print the plan, the line and the command.
- .github/workflows/checks.yml: QT_QUICK_BACKEND=software for tst_extras.qml (7 of 7 pass).
- Four deliberately broken package tables (no Replaces, no Breaks, tools with gsconnect, release needing Bors) were all caught.

Untested: a real upgrade of an installed system, with maintainer scripts (needs a VM).
