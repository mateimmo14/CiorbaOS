# Notes from the main session (review results for later tasks)

Reviewed and committed on local branch `feature/polonic` (NOT pushed: the build scripts do not read the split lists
until task 14, and a push cancels running CI): wallpapers, tasks 1, 3, 4, 5, 6, 7, 11.
Running: task 2 (session files), 9 (look, Gusturi), 10 (Bun venit), 13 (installer).
Next: 8 and 12 as soon as 2 is reviewed; then 14, 15, 16, 17; then 18.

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
## For task 15 (workflows)
- The Polonic BIOS boot test must pass `--memory 2048`.
- ISO artifact names expected by install-test.yml: `ciorbaos-iso-<desktop>` and `ciorbaos-iso-arm64-<desktop>`.
## For task 16 (docs)
- List the new tests in `tests/README.md`.
