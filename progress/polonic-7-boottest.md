# Polonic task 7: test harness (boot-test.py, install-test.py, install-test.yml, tests/boot-test-test.py)

Status: DONE (edited + checked locally). Not committed. Only CI can prove the boots.

Done:
- SUCCESS regex in boot-test.py and install-test.py: GDM, Light Display Manager/lightdm, Simple Desktop Display Manager/sddm, graphical target.
- boot-test.py: --memory MB (default 4096; min 512), passed to both qemu builders. Polonic BIOS run uses --memory 2048.
- serial_fatal(): TROUBLE (kernel panic, emergency) + LOGIN_FAILED (gdm/gdm3/lightdm/sddm .service: Failed, Failed to start ... Display Manager) are fatal at once. WARNING logic unchanged. CUPS/Bluetooth failures are not fatal.
- Near-black check on the LAST frame only, after 25 s settle; if near-black, re-check for 120 s more before FAIL. Unreadable frame = no decision. Same code in install-test.py.
- install-test.yml: new inputs desktop (bors default, polonic) and run_id (optional); iso_url now optional (exactly one should be set). bors default uses iso_url as before. run_id downloads ciorbaos-iso-<desktop> / ciorbaos-iso-arm64-<desktop>, bors falls back to ciorbaos-iso / ciorbaos-iso-arm64. Upload artifact name unchanged for bors, install-test-<arch>-polonic for polonic. permissions gain actions: read.
- tests/boot-test-test.py: 22 tests, all pass (python3 -I tests/boot-test-test.py).

Checks: py_compile of all 3 scripts OK; install-test --dry-run OK; workflow YAML parsed with Ruby (keys/inputs/steps as expected). actionlint NOT available here (not installed, no PyYAML).

Next step: coordinator reviews the diff; CI run of install-test.yml with run_id, and build-iso boot tests (unchanged command line) are the real proof.
Files touched: build/ci/boot-test.py, build/ci/install-test.py, .github/workflows/install-test.yml, tests/boot-test-test.py.
Untested: any real boot, the black-frame thresholds on real VM frames, actionlint, gh run download with a real run_id.
