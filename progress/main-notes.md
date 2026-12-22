# Notes from the main session (review results for later tasks)

**Owner instruction (2026-12-22): get real UI screenshots, then finish the website, then deploy v2.** Order to follow:
1. screenshots tool (branch `ci/ui-shots`, commits with [skip ci]); 2. tasks 14 and 15, push `feature/polonic`, both
editions must build and boot in CI; 3. take final screenshots from those ISOs and put them on the site; 4. website to
`main`; 5. merge to `main` (keep `.github/pages/`, `static.yml`), then `deploy`. Do not deploy anything that fails CI.

First v2 ISOs (branch `feature/v2` at c8f85fc, Bors only, before Polonic): both arches built, every boot test passed.
The amd64 one is about 1843 MiB; the split limit is 1900 MiB.

Reviewed and committed on local branch `feature/polonic` (NOT pushed until task 15 lands): wallpapers, tasks 1-14.
Running: 15 (workflows), 16 (docs), ui-shots.
Website (17) is reviewed, uncommitted in its worktree, waiting for the real screenshots.
Next: push `feature/polonic` once 15 is committed, then 18 (review and CI).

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
