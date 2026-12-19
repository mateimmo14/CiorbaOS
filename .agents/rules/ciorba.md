---
trigger: always_on
---
<!-- SPDX-License-Identifier: PolyForm-Strict-1.0.0 -->
# CiorbaOS: rules for Antigravity (Gemini)

Read `AGENTS.md` at the repo root first (section 0 takes a minute). This file is only the short version.

1. Work for the v0.6 update goes straight onto its feature branch `feature/piper-v0.6` (just the feature branch for that release; any model may push there). Anything else: use your own branch `antigravity/<topic>` created from `claude/laughing-dirac-r8hv8g` and open a PR into it. Never push to `main`, `deploy` or the dev branch, and do not use `ai-work`.
2. Never build the ISO by hand. Only GitHub Actions builds it. Locally: unit tests (`tests/README.md`), `bash -n`, shellcheck, GTK apps under `xvfb-run`.
3. Everything a normal user sees is Romanian (comma-below ș ț, never ş ţ). Terminal output, logs and repo docs stay English.
4. Never claim something works when only CI or a booted VM can prove it. Say "untested until CI runs".
5. Releases happen only when the owner asks (push to `deploy`). Never do it yourself.
6. Live state is on the `handoff` branch, file `HANDOFF.md` (`git fetch origin handoff && git show origin/handoff:HANDOFF.md`). Update it before each big step and before you stop. Never merge that branch anywhere.
7. Keep AGENTS.md section 1 current if long-lived facts change. Joke in names, never in errors or destructive dialogs. No snaps, no telemetry.
