# Polonic task 7: test harness (boot-test.py, install-test.py, install-test.yml, tests/boot-test-test.py)

Status: in progress (started, no file edited yet).

Done:
- Read design section 9.1, 9.2 and task 7 (xfce-design.md, section 11, Wave 1 item 7).
- Read build/ci/boot-test.py, build/ci/install-test.py, .github/workflows/install-test.yml.

Plan:
1. SUCCESS regex: add Light Display Manager, lightdm, sddm (both scripts).
2. boot-test.py: --memory MB, default 4096 (today's value), passed to both qemu command builders.
3. Login failure: LOGIN_FAILED regex (gdm/gdm3/lightdm/sddm .service Failed, Failed to start ... Display Manager) is fatal at once; WARNING logic unchanged.
   Near-black check on the LAST frame only, after 25 s settle; retries for 120 s more before FAIL. Unreadable frame = not decided.
4. install-test.yml: desktop input (bors default, polonic); bors keeps today's artifact names as fallback.
5. tests/boot-test-test.py with importlib; samples GDM ok, LightDM ok, LightDM failed, CUPS failed (ok), kernel panic; synthetic frames black / dark wallpaper + bright panel / normal desktop; default memory 4096.

Next step: edit build/ci/boot-test.py.

Files touched: none yet.
Untested: everything (no CI run). No commit, push or git add by this agent.
