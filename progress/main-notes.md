# Notes from the main session (review results for later tasks)

**Owner instruction (2026-12-22): get real UI screenshots, then finish the website, then deploy v2.** Order to follow:
1. screenshots tool (branch `ci/ui-shots`, commits with [skip ci]); 2. tasks 14 and 15, push `feature/polonic`, both
editions must build and boot in CI; 3. take final screenshots from those ISOs and put them on the site; 4. website to
`main`; 5. merge to `main` (keep `.github/pages/`, `static.yml`), then `deploy`. Do not deploy anything that fails CI.

First v2 ISOs (branch `feature/v2` at c8f85fc, Bors only, before Polonic): both arches built, every boot test passed.
The amd64 one is about 1843 MiB; the split limit is 1900 MiB.

Reviewed and committed on local branch `feature/polonic` (pushed): wallpapers, tasks 1-15.
First CI run of both editions (51070729946 amd64, 51070729749 arm64, commit c9c7f69): all four ISOs built. Sizes:
Bors 1845 MiB, Polonic 1602 MiB (amd64). amd64: all 7 boot tests pass, Polonic also with 2 GB. arm64: Polonic passed on
the second try, Bors failed twice (black screen 146 s after the login manager, probably just slow emulation).

**Now (2026-12-22, 18:15 local):** release candidate aba5616. arm64 run 51090105270 all green, Bors included. amd64 run
51090105559: all green except Bors Secure Boot, whose runner hung while installing QEMU; that job was restarted.
**All five install scenarios pass** on its unpatched ISOs (runs 51099113001 bors, 51099121394 bors-polonic, 51099849955 polonic with
2 GB, 51099858497 polonic-bors, 51099866026 polonic-autologin): login, automatic login, DNS, apt, no failed units.
Memory at the empty desktop: Polonic 627 MB, Bors 985 MB.
Running: real 1.0.0 -> 2.0.0 package upgrade (agent upgrade-test, branch `ci/upgrade-test`), final screenshots (agent ui-shots),
empty installer slides + black boot background (visuals agent, uncommitted in the main tree).
Next: commit those, push `feature/polonic` for one last build, pictures on the website, refresh README/AGENTS section 1, merge to
`main`, then `deploy` with a release-style message (the owner asked for the deploy).

## For task 8 (package split)
- `ciorba_session.py` ships in `ciorba-gusturi`, beside `ciorba_look.py`; `set-display-manager` ships in `ciorba-release`.
- `ciorba-theme-build.py` imports `gi`, but `ciorba-themes` does not declare `python3-gi`: add it to its dependencies.
- On a package upgrade the theme script replaces `Ciorba[-dark]/index.theme` (written by `build/chroot/setup.sh`) with
  Yaru-red's, and the postinst does not write ours back: fix it.
- Make sure `__pycache__` folders under `overlay/` never reach a package or the image.
- `ciorba-store` must depend on `ciorba-gusturi` (it needs `ciorba_session.py`), or the Store acts like Bors on Polonic.
## For task 14 (image build)
- `build/chroot/setup.sh:27` and `build/stages/40-customize.sh:57` read only the common and per-arch lists. They must also
  read `packages-$DESKTOP.list` and `packages-$DESKTOP-$ARCH.list`, or Bors loses 59 packages including GNOME Shell.
- The installer needs, in the image: `/usr/share/ciorba/desktops/<other id>/packages.list` (copy of
  `build/packages-<id>.list`, no arch list) and only that desktop's session .deb beside it; `/etc/ciorba/edition` with
  `DESKTOP=<id>`; on Polonic, `var current = "bors"` in the branding's `Desktops.js` rewritten to `"polonic"` (fail the
  build if it did not change); no session file of the other edition.
## For task 15 (workflows)
- The Polonic BIOS boot test must pass `--memory 2048`.
- ISO artifact names expected by install-test.yml: `ciorbaos-iso-<desktop>` and `ciorbaos-iso-arm64-<desktop>`.
## For task 16 (docs)
- List the new tests in `tests/README.md`.
- CI must run `tests/gusturi-test.py` and `tests/calamares-apps-test.py`: neither can run fully on the Mac.
