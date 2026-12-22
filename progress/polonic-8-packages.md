# Task 8: package split (design 3, 11.8)

Status: packages.py, repository.sh, refresh-component.sh and README written (uncommitted). Tests in progress.
Files: build/updates/{packages.py,repository.sh,refresh-component.sh,README.md}, tests/apt-smoke.sh, tests/packages-test.py.
Key facts
- `translations/` has been in `ciorba-themes` in every published version, so it stays there (the design said "in no package").
- The feed holds v1.0.0 at most (1.1.0 was never published); no file changed owner between published versions.
- `packages.py --components [desktop]` and `--exclude-list <desktop>` are the interface for the image build.
- Image build (stage 40) still copies every .deb: it must copy only `--components "$DESKTOP"`, or the Bors image breaks.
Next: packages-test.py, apt-smoke.sh.
Untested: everything that needs dpkg/apt.
