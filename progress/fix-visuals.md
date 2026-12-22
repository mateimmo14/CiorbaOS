# fix-visuals
Status: done, uncommitted (main session reviews and commits).
- accounts-daemon failure: caused by an ordering cycle through mnt-hgfs.mount (systemd dropped tmpfiles-setup). Fixed with DefaultDependencies=no; the unit is now owned by the release package. Tests updated and passing.
- Boot splash: repaint every 50 frames in ciorba.script.
- Untested: real boot; install tests should show no "ordering cycle" lines.
