# Polonic task 1: package lists and edition switch

Status: in progress (started).
Done: nothing committed or edited yet; originals backed up in scratchpad (packages.list.orig, config.env.orig).
Next: verify design bors list against current packages.list; write build/packages-bors.list, common list, polonic lists; config.env; tests/package-lists-test.py; noble index check via curl.
Files touched (planned): build/config.env, build/packages.list, build/packages-bors.list, build/packages-polonic.list, build/packages-polonic-amd64.list, build/packages-polonic-arm64.list, tests/package-lists-test.py.
Key facts: setup.sh (build/chroot/setup.sh:27) and stages/40-customize.sh read packages.list; until a later task reads packages-bors.list the Bors ISO would lose those packages. Other tests (hardware-test.py fprintd, services-test.py cups-browsed, memory-test.py) read packages.list directly.
Untested: everything (no build, no apt). Index check pending.
