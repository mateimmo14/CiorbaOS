# Notes from the main session (review results for later tasks)

Reviewed and committed on local branch `feature/polonic` (NOT pushed yet, a push cancels running CI):
wallpapers, task 3 (library), task 5 (window borders), task 7 (boot tests).
Running: tasks 1, 2, 4, 6 (wave 1) and 9, 10, 11 (wave 2, started early: they only need task 3).

## For task 8 (package split)
- `ciorba_session.py` ships in `ciorba-gusturi`, beside `ciorba_look.py`.
- `ciorba-theme-build.py` imports `gi`, but `ciorba-themes` does not declare `python3-gi`: add it to its dependencies.
- On a package upgrade the theme script replaces `Ciorba[-dark]/index.theme` (written by `build/chroot/setup.sh`) with
  Yaru-red's, and the postinst does not write ours back: fix it.
- Make sure `__pycache__` folders under `overlay/` never reach a package or the image.
## For task 15 (workflows)
- The Polonic BIOS boot test must pass `--memory 2048`.
- ISO artifact names expected by install-test.yml: `ciorbaos-iso-<desktop>` and `ciorbaos-iso-arm64-<desktop>`.
