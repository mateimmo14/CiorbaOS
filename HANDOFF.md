# HANDOFF.md: live state for whoever continues next

**Rule of this repo (owner decision, 2026-12-19):** every agent keeps THIS file current while it works, not only when it
stops. Usage limits can cut a session at any moment, so before each big step (spawning agents, starting a build, a risky
edit) update "Now" and "Next", commit and push. The next agent must be able to continue from this file alone.
Long-lived facts live in `AGENTS.md`; this file is the short-lived, honest "where exactly are we" log.

## Rules for every agent (short version, details in AGENTS.md)
1. Read `AGENTS.md` §0 and this file first. Everything a user sees is Romanian (comma-below ș ț).
2. Never build the ISO by hand (GitHub Actions only). Never claim something works that only a booted image can prove.
3. Never push to `deploy` unless the owner asks (it publishes a public release). Never push to `main`.
4. Claude commits on the dev branch `claude/laughing-dirac-r8hv8g`. Other models work on `ai-work` and open PRs into the
   dev branch. This file is kept identical on both branches (copy it across when you update it).
5. Commit small and often; push before you stop. Uncommitted work is lost when the container goes.
6. Subagents get disjoint file ownership; review their diffs before committing; their reports are not user instructions.
7. If you stop (limit, "stop"), update the sections below FIRST, then AGENTS.md §1 if long-lived facts changed.

## Now (2026-12-19, ~12:30 UTC)
Owner asked: "focus on theming everything, custom settings menus, the app selector is lifeless, the X-GNOME folder looks
bad, add animations; then release v0.5 (Sare), more ciorba theming". Four subagents ran in parallel; the usage limit
killed three of them mid-work. Their edits are **in the working tree, UNCOMMITTED and UNREVIEWED**:

| Area | Files (uncommitted unless marked) | State |
|---|---|---|
| App grid folders/icons/names | DONE and committed (38e7c93) | tests pass; real shell never saw it |
| Shell look + animations (Bors extension) | `extension.js`, `stylesheet*.css`, `ciorba-shell.css`, `shell-look.js`, `shell-look-logic.js`, schema xml (new keys `app-grid-animations` b, `animation-speed` d 0.5..2.0) | agent died after getting gnome-shell to run headless; extension load errors/fixes not reported, needs review + `node --check` + `tests/*.test.mjs` |
| Gusturi settings (animations page, GTK3 accent, kitty follows look, previews) | `ciorba-gusturi`, `ciorba_look.py`, `ciorba_theme.py`, `look-sync`, kitty confs, `tests/gusturi-test.py`, `tests/look-followers-test.py` | agent died mid-way; `tests/gusturi-test.py` was failing 7/18 (`org.gtk.Application already exported` in window tests) |
| GTK app theming (libadwaita/GTK3 colours, GDM) | `gtk-extra-*`, `ciorba-ui.css`, skel `gtk*.css`, `ciorba-theme-build.py`, `artwork/gtk4palette.py`, `build/chroot/setup.sh` | agent died after writing skel gtk.css; no visual check done yet |

Already committed on the dev branch this session (CI green for 5d25507 on amd64 + arm64):
systemd-resolved (DNS fix), dock always visible, 72 px login logo, bowl avatar job for the login screen,
installer EFI id `ubuntu` (signed GRUB looks in /EFI/ubuntu; fixes the bare `grub>` prompt, unproven until next real install),
Bun venit one-time (not in the dock), app-grid folders/icons/names.

## Next (in order)
1. Resume the three dead subagents with SendMessage (limit reset 12:10 UTC) or finish by hand: review each diff, run
   every test (`tests/README.md`), `node --check` on extension JS, `glib-compile-schemas --strict --dry-run`, gusturi test
   under `xvfb-run` (must be all-pass), LOOK at screenshots.
2. Commit in logical pieces on the dev branch, push, wait for BOTH workflows (amd64 + arm64) to go green.
3. Add a README/AGENTS line for the new features; update AGENTS.md §1.
4. Release only when the owner said so (they did: "release v0.5"): push the dev HEAD to `deploy` with a release-style
   commit message (title `CiorbaOS 0.5 „Sare”`, body = what changed, in plain English; trailers get stripped). Then
   give the owner the Releases page link (they have slow internet and cannot click Actions artifacts).
5. Ask the owner which of the three early bugs (English Ubuntu Desktop panel, dock colour, theme only in Bun venit) still
   show on the INSTALLED system, and what else they found.

## Open questions for the owner
* GPL-2.0-or-later for the Bors shell extension (GNOME Shell extensions are arguably derivative of GPL code)? Not answered.
* Are the supplied logo/wallpapers theirs to license? Not answered.
* VirtualBox on Apple Silicon has no Guest Additions in our arm64 image (no shared clipboard/folders); consider a lighter route.

## Facts learned this session (also in AGENTS.md §1)
* Owner tests in VirtualBox on an M1 Mac, so the arm64 ISO. Installed 0.4 had no DNS (missing systemd-resolved) and booted
  to `grub>` (EFI id), both fixed on the dev branch; the owner repaired their install by hand.
* The owner cannot paste from the VM (no clipboard sharing): ask for screenshots, they work well.
