# Task 16: docs
Status: started. Reading design sections 1, 11, 12 and the code.
Files: README.md, AGENTS.md, tests/README.md, docs/CUSTOMIZING.md
Next: read the design and notes, then edit each file.
Facts gathered (code wins): ISO names ciorbaos[-polonic]-<ver>-<arch>.iso; /etc/ciorba/edition (missing = bors); /usr/share/ciorba/desktops/<id>/ (packages.list + session .deb of the other edition); Polonic names in rename-apps.py POLONIC dict (Settings = Condimente, generic Setări de sistem, same as Bors); Polonic Oala = xfce4-terminal; update-notify uses 24 h cooldown (design said 6 h: code wins); CUSTOMIZING recipes section WRONG: user recipes are Gusturi look presets (name, description, look, accent, layout), read by Gusturi only, not ciorba-zilei; screensavers/Animații are Bors-only.
Tests: all tests/*.py listed; macOS python3 -I run: 0 fail except gi/yaml-needing ones; gauge-logic.test.mjs reads /proc/stat (Linux only).
Next: edit tests/README.md, then CUSTOMIZING, README, AGENTS.

Done: tests/README.md (added "The other tests" + CI paragraph, gauge Linux note), docs/CUSTOMIZING.md (recipes rewritten to the real schema, previews path, Polonic table in section 5, Bors-only notes). Next: README.md, then AGENTS.md.
Done: README.md (status, 2.0 section, names row, ISO names, RAM lines, arm64 artifacts, CI paragraph, repo map, Polonic untested). Next: AGENTS.md sections 0-2 names, 1 (v2 entry), 5, 7.
Done: AGENTS.md (v2 entry, names, Polonic names, wallpaper status, §4 item 6, §5, §7 rows). Next: final checks (links, paths), then report.

FINISHED (task 16). Uncommitted in repo: README.md, AGENTS.md, tests/README.md, docs/CUSTOMIZING.md. Nothing committed or pushed to the repo branch. Code issues noted for the main session: see final report.

REFRESH (2026-12-22 evening, coordinator request): README status/editions/minimum/arm64/untested updated; AGENTS §1 v2 entry rewritten, §5 repo map adds install-test.yml, upgrade-test.yml and their scripts; tests/README adds manual workflows section. Website is on feature/polonic, not main. Uncommitted in the main tree.
