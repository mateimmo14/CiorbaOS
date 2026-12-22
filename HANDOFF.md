## v2 „Perișoare” (2026-12-22, branch `feature/v2`, pushed; NOT on `main` or `deploy`)
Owner decisions: see AGENTS.md §6 on `feature/v2`. In short: 2.0.0 „Perișoare”, a separate ISO with **Polonic Desktop** (XFCE-based) for weak PCs, an installer option for extra desktops, performance work for all ISOs, new default wallpapers per major version. KDE later. No deploy until the owner asks. The main session only plans and reviews; subagents write the code.
Done and committed: less background polling + stronger Mod ușor, zram + earlyoom (also for upgrades, through ciorba-release Depends), weak-PC suggestion in Bun venit, CUPS on demand, version 2.0.0, wallpaper import tool (`artwork/prepare_assets.py --release-dark X --release-light Y`).
Now: CI runs 51064148954 (amd64) and 51064149091 (arm64) build the Bors ISO from `feature/v2`. The Polonic design is in `POLONIC-DESIGN.md` on this branch (18 tasks, 4 waves); its section 12 recommendations are the working defaults until the owner says otherwise. Wave 1 is being written on `feature/polonic` (branched from `feature/v2`). Do not expect that branch to build before wave 3: the package lists are split before the build scripts read them. The owner's two wallpapers are imported in `assets/` but uncommitted, waiting for the owner's OK.
Verified: local unit tests only. gauge-logic.test.mjs needs Linux; GTK tests not run. Nothing ran in a live GNOME session.
Next: read the CI results, implement the Polonic design, import the owner's two wallpapers when they arrive, update README and Pages (still 1.1) near release.

## v1.1 kitchen features (2026-12-22, `feature/v1.1-bucatarie`)
Now: Citește eticheta (OCR), Calendarul bucătăriei, Cursul zilei (BNR) and Sunete de bucătărie are pushed on the feature branch. NOT on `main` or `deploy`. Version strings still 1.0.0; the owner has not picked a v1.1 name. Details in AGENTS.md §1 on that branch.
Verified on macOS: new Node/Python tests, schema, JS syntax, one real BNR fetch. Not run there: tests needing `gi`, `yaml`, `dpkg` or `/proc`.
Next: Read the branch ISO builds (amd64 + arm64). Then check in a live GNOME 46 session: area selection and OCR quality, clock popup section, `Super+K` rates, sounds by ear. Merge to `main` when good. `install-test.yml` has never been run.

## v1.0 ISO build repair
Both initial builds (50678152174 and 50678152181) failed during dpkg unpack. The owner supplied the error. Both ciorba-desktop and ciorba-tools owned `/usr/share/gnome-shell/search-providers/os.ciorba.Converter.ini`. Fix `0ecd1ed` keeps the descriptor in desktop and the D-Bus service and implementation in tools. Local archive inspection confirmed the collision before the patch and disjoint file ownership across all seven packages after it. Added an APT smoke regression check. The signed APT smoke test passed for amd64 and arm64. Pushed `fix/v1-build`. The normal ISO runs are 50679464230 (amd64) and 50679464244 (arm64). Owner explicitly approved pushing main and retrying v1.0. Main is now `0ecd1ed` and deploy is `9c4cc15`, with the original release notes plus the build-fix entry. Retry runs are 50679604509 (amd64) and 50679604578 (arm64). Both retry workflows succeeded. GitHub release v1.0.0 has both complete ISOs with available SHA-256 files and manifests. The amd64 release workflow also completed stable APT publication. A real disk install remains outside these boot checks.

## CiorbaOS 1.0 „Burtă” — DEPLOYED TO `deploy` (`d3b7e4a`, 2026-12-20)
Scope (owner decision): Sections 1, 2, 4, 5, 6 in 4 waves on `main` (`deploy` UNTOUCHED awaiting owner request).
Excluded: Section 3 (extra soup personality jokes), extra ISO flavours (single amd64+arm64 ISO + Store bundles + Gusturi Mod ușor), Minimalist layout (ONLY 3 layouts: `clasic`, `traditional`, `compact`).
v2 roadmap (owner decision, 2026-12-20): recorded in `AGENTS.md` §6 & §8 that v2 will add a secondary desktop environment.

- **Wave 1 (`1564fea`, `de4ba6a`, `[skip ci]`):** v1.0.0 „Burtă” (`CIORBAOS_1_0`), 19 Bors schema keys, 6 logic modules + Node tests, 8 Shell modules + `extension.js`/`screensaver.js`/`tarhon-desktop.js`/`tarhon-lock@ciorba.os`, Gusturi 3-mode `Aranjarea mesei` + `Mod ușor` + 4-stage schedule + menu/bar toggles (+ Wayland fractional scaling).
- **Wave 2 (`3427ade`, `[skip ci]`):** custom hex accent WCAG palette (`ciorba_theme.py`), **Pachet la pachet** (`ciorba_profile.py`), **Cartea de bucate** (`ciorba-cheatsheet`, `Super+/`), **Pipeta** + `Super+K` converter D-Bus `SearchProvider2`, upgraded **Radio Ciorba**, **DEX rapid** & diacritics helper, GTK4 **Curățenie** (`--cli` kept), **Ce fierbe la pornire** (`ciorba-startup`), Gusturi Wave 2 wiring, **Bun venit v2** 4-step wizard.
- **Wave 3 (`a6af4f1`, `[skip ci]`):** `catalog.json` (6 collections + 5 bundles matching `ciorbaapps.conf`), `store-helper` (`apt-clean`, `deb-install`, `system-upgrade`), `ciorba_pkg.py` + `ciorba-pkg-install`, weekly `ciorba-flatpak-update.{service,timer}`, upgraded `ciorba-store` (bundles, collections, Flathub screenshots, sizes, Romanian permissions, APT history, weekly Flatpak switch, upgrade link).
- **Wave 4 (`7339e0f`, triggers GitHub Pages deploy):** **Control la bucătărie** diagnostics (`ciorba_diag.py` + `ciorba-info`), optional Btrfs snapshot hook (`ciorba-snapshot`, instant no-op on ext4), Plymouth LUKS Romanian prompt + `enableLuksAutomatedPartitioning: true` (keeping explicit `partitionLayout` `onlyPresentWithEncryption: false`), VM screensaver auto-tuning + custom `.mp4` support, `fprintd`/`libpam-fprintd` + `ciorba-battery-limit` + polkit, **Actualizator CiorbaOS** (`ciorba-upgrade`), user hooks (`wallpapers`/`recipes`/`screensavers`) + `docs/CUSTOMIZING.md`, manual `install-test.yml`, `.github/pages/{docs,preview,index}.html`, `packages.py` + `README.md` + `AGENTS.md` §1.
- **Verified locally:** `node --check` on all extension JS, all `tests/*.test.mjs`, `glib-compile-schemas --strict --dry-run`, `bash -n` on `42_ciorba_snapshots`, `py_compile` on Python files, **ALL** `tests/*.py` (incl. GTK tests under `xvfb-run -a`), all `build/updates/packages.py` `FILES` paths resolve to tracked git files, `.github/pages/{index,docs,preview}.html` parse cleanly with zero cedillas/broken links, `.github/workflows/static.yml` untouched.
- **Not verified locally (needs CI / full checkout / booted GNOME / real hardware):** full `tests/apt-smoke.sh` (shallow clone in VM blocks `packages.py` revision count), live GNOME Shell 46 execution of new Bors extension modules (`Gvc`, D-Bus session inhibit, `QuickMenuToggle`, `tarhon-lock` unlock dialog pill, `SearchProvider2`, `PickColor` portal), live `mpv` playback & VM software-renderer detection, live `pkexec`/`apt-get`/`systemctl --user`/Btrfs snapshots/LUKS Plymouth prompt, `fprintd` & battery sysfs writes, and `install-test.yml` QEMU full install-to-disk run.
- **Deploy (2026-12-20):** Merged `main` (`7339e0f`) into `deploy` (`d3b7e4a`) and pushed. Both ISO release workflows are running: amd64 `#50678152174` (`Build CiorbaOS ISO`) and arm64 `#50678152181` (`Build CiorbaOS ISO (arm64)`). Pages deploy `#50677777280` succeeded (`preview.html`, `docs.html`, `index.html`).
- **Next:** Monitor `#50678152174` (amd64) and `#50678152181` (arm64) through release publication + APT/mailing webhook, then verify on real hardware / VM.

## Licensing, assets & arm64 Guest Additions (2026-12-20)
Now: Resolved all three open owner questions on `main` (`11df0a4`, `[skip ci]`):
- GNOME Shell extensions (`bors-shell@ciorba.os` and `tarhon-lock@ciorba.os`) relicensed to `GPL-2.0-or-later` (21 files updated, 5 missing `SPDX-FileCopyrightText` headers added, `/usr/share/common-licenses/GPL-2` copied as `LICENSE` into both extension dirs). Tests and the rest of the repo remain `PolyForm-Strict-1.0.0`.
- Supplied wallpapers, original logo upload (`assets/logo-original.jpg`), ciorbafetch photo, and default avatar confirmed as owner-created AI-generated assets (documented in `NOTICE.md`, `README.md`, and `AGENTS.md`).
- No VirtualBox Guest Additions on arm64 (do not pursue arm64 Guest Additions or shared-clipboard workarounds; existing amd64 packages unchanged).
Verified locally: zero `PolyForm` matches in `overlay/usr/share/gnome-shell/extensions/`, `node --check` on all extension JS files, all 10 `tests/*.test.mjs`, `glib-compile-schemas --strict --dry-run` on `bors-shell@ciorba.os/schemas`, and `tests/look-followers-test.py` (12/12).
Next: Real-system / VM verification items remain (Tarhon screensaver, desktop features, v0.8.0 release check, and v0.7.1 Pi 5 / Plymouth checks).

## Tarhon screensaver fix (2026-12-20)
Now: Fixed Tarhon v0.8 screensaver failures on `main` (`10f7899`) and published a single signed `ciorba-desktop` APT update (`1.46`, `Recommends: ciorba-screensavers`; other 6 packages unchanged). Workflow `update-package.yml` run `50639365905` and Pages `static.yml` run `50639407477` both succeeded.
Fixes: `ciorba-desktop` recommends `ciorba-screensavers` so `apt dist-upgrade` pulls in the videos (ISO builds unaffected because `dpkg` ignores `Recommends`); Bors menu closes with `PopupAnimation.NONE` before starting; `screensaver.js` retries while `modalCount > 0`, delays `add_user_active_watch` (1000 ms manual / 400 ms idle), uses `file://` for the backdrop with a live clock + Romanian hint on all monitors (`trackFullscreen: true`), launches `mpv` with `--ontop --panscan=1.0 --msg-level=all=error` and activation/window promotion (`window-created`), and keeps the clock backdrop visible if `mpv` exits non-zero.
Verified locally: `node --check`, all `tests/*.test.mjs`, `py_compile`, `glib-compile-schemas --strict --dry-run`, `bash -n`, and `tests/apt-smoke.sh` (including `dist-upgrade` pulling `ciorba-screensavers`).
Next: Verify idle activation, manual start, `mpv` playback, input dismissal, and lock transitions in a real GNOME session after updating and logging out/in.

## Tarhon Pages
Now: Updating the Romanian site for v0.8.0 with Tarhon features and current verified ISO links.
Now: Tarhon v0.8.0 feature section is live on Pages (main 243cb4c, workflow 50637945444). Mobile/desktop and version/download fallbacks passed.
The site reads ARM64 links from release metadata when they become available.
## Manual screensaver
Now: Ciorba menu action pushed to main. Radio icon ciorba-tools 1.31 published and Pages succeeded. The desktop-only package publish is running.
Now: Both signed package-only updates and Pages deployments succeeded. Radio icon is in ciorba-tools 1.31. Manual screensaver starts from the Ciorba menu using the selected Gusturi scene. Shell lifecycle mock, schema-facing screensaver tests and actionlint passed.
Next: Verify the menu start and input dismissal in a real GNOME session.
## Radio Ciorba icon
Now: Designing the Radio Ciorba icon and a signed ciorba-tools-only APT update.
Next: Validate package and publish through Pages without an ISO release.

## Tarhon v0.8.0 deploy
Now: Merged main at 2f8e80a into deploy and pushed c8e44f9 with Tarhon release notes.
Next: Verify amd64 and arm64 runs, published tag, artifacts, APT and mailing webhook.

## Tarhon desktop
Now: Weather, four optional desktop widgets, Super+K search, lock styling, live manele Radio Ciorba and Ciorba zilei are on main. Radio Pro Manele is the default with three fallbacks.
Next: Test weather and station playback on an unrestricted installed system and check widgets, search and lock in GNOME.

## Tarhon screensavers
Now: Silent 1080p Maramureș and Carpathians in ciorba-screensavers on main. GTK, Node, package build and Calamares checks passed.
Next: Verify live idle playback and signing on the next release.


## v0.7.1 boot status, Pi 5 and mailing (2026-12-20)

Now: v0.7.1 published from deploy `2154e5b`. Both amd64 and arm64 ISOs, manifests and checksums are attached. Both release workflows succeeded (#50613367709 and #50613367675), including BIOS, UEFI, Secure Boot and arm64 UEFI boot checks. Mailing webhook #50615218453 succeeded as a single dispatch two seconds after publication. Pages deployed the 10 GB minimum. Pi 5 manual run #50612837525 succeeded, artifact #17361770684.
Next: Verify USB boot, installed microSD boot and kernel refresh on a physical Pi 5. Try a deliberate systemd boot failure on a disposable VM to see the “S-a ars ciorba!” screen and Esc details in a real boot.

## v0.7 (`feature/v0.7`)
Released: CiorbaOS 0.7.0 „Leuștean” is live on `deploy` (`66be3d2`, tag `v0.7.0`, amd64 #50530059541 and arm64 #50530059550 both succeeded, signed APT live at `https://os.ciorba.me/apt/` with `ciorba-release 0.7.0+17`). Pages on `main` (`320f98a`, deploy #50541487479 succeeded) now includes a release mailing list signup card at the bottom of `.github/pages/index.html` (`POST https://mail.ciorba.me` with JSON `{"email": "..."}`, plus `Sinceritate` removed earlier in `1c7ef5e`).
Logo and Pages: Astra’s vector bowl and matching symbolic icon are on feature/v0.7 at `334681b`. Original upload and ministry crest were preserved. Checked 16–512 px renders and regenerated the app, boot, login and installer assets. Terra’s website-only changes are on main at `d3344e3`. The homepage uses the new mark, lists the verified v0.6.1 Piper release and labels older screenshots. Mobile and desktop checks covered offline downloads and the latest-release API path. Pages deployment run `50527710486` succeeded, including the existing signed APT staging step. The Cloud proxy returned HTTP 403 for a direct custom-domain check.
Visual direction: Owner chose Material 3 / Material You with Ciorba’s existing light/dark themes, accents and smooth motion. `eba35ea` on `feature/v0.7` adds tonal app surfaces and quick toggles, recipe thumbnails, calmer Store navigation, dark overview folders and matching GTK3/GTK4 and Calamares controls. Astra implemented the Bors app-grid and dock motion while preserving animation preferences. GTK, Node, source palette, and Calamares QML checks passed. Reviewed light and dark captures of the apps. Live Shell motion and installer appearance still need visual VM checks. The owner named v0.8 Tarhon, recorded in AGENTS.md.
Visual pass: Owner asked for a warm, sharp look with fewer rounded shapes. `b9509ee` on `feature/v0.7` flattens shared GTK surfaces and tightens Bors menus, overview, dock and controls. Node checks, 24 Gusturi and 18 Welcome tests passed. Reviewed a light Store capture under Xvfb. Check Shell in a booted Bors session in both looks.
Direction: Compatibility first until v1.0. Focus on theming, polish and small fun features on stock Ubuntu and GNOME. Revisit a more custom desktop after v1.0.
Now: Pushed `0084269`, version 0.7.0. Gusturi has three more appearance recipes using the shipped art and existing controls: Lămâie de vară, Smântână cu verdeață and Seară cu sfeclă. All 24 Gusturi GTK checks passed, including activating the new presets with system animations disabled. Mese de lucru adds Programare (Oala, Lingura, Cămara), Birou (Lingura, Abac, Cămara) and Lectură (Gustă, Rețetar) to the Bors menu via native GNOME workspace and app launch APIs. It uses an existing matching or empty workspace, falls back to the current workspace and leaves existing windows in place. Earlier v0.7 changes include the wallpaper action, narrow Gusturi layout, dock highlights and motion, Oala's XWayland window frame, Ciorbă arsă, the La foc mic timer and the Calamares missing-by-id guard.
Verified: All Node tests, including preset fallback, existing windows, missing apps and launcher errors. A mock Shell test exercised menu activation. All preset apps are already in the image package list and available on Noble amd64 and arm64. Earlier v0.7 local checks passed under Xvfb, including the 360 px Gusturi screenshot, schema and shell syntax, actionlint and the signed local APT smoke test.
Next: Check normal branch builds for `0084269` and try Mese de lucru, dock motion, Oala's window frame and the timer in a real Bors session. The Calamares guard still needs an arm64 VM install. Owner chooses the 0.7 codename. Candidates: Leuștean, Usturoi, Ardei iute and Mărar.

## Piper (feature/piper-v0.6)
Now: Pushed `feature/fix-bootloader-by-id` (`b96ac7d`, based on `main` `8018ab6`; `main` and `deploy` NOT updated yet per owner request to wait until boot succeeds). Found exact arm64 VirtualBox bootloader crash in `~/.cache/calamares/session.log`: Ubuntu 24.04 `calamares 3.3.5-0ubuntu4` `grub-debconf-config.patch` calls `os.listdir('/dev/disk/by-id')` unconditionally in `get_disk_id()` right after `grub-install` succeeds, throwing `FileNotFoundError` (shown as `Fișierul script principal este prost`) before installing `EFI/BOOT/bootaa64.efi` and running `grub-mkconfig`. Fix: added `build/chroot/patch-calamares-bootloader.py` (copied by `build/stages/40-customize.sh`, run in `build/chroot/setup.sh`) guarding `get_disk_id()` with `if not device_name or not os.path.isdir(by_id_path): return None`, extended `tests/target-test.py`, bumped full version strings to `0.6.2`. CI ISO builds running on `feature/fix-bootloader-by-id`: amd64 #50514383303 and arm64 #50514383306.
Installed VM booted (arm64, 2026-12-19); owner is collecting post-boot bugs below before merging/deploying.
Next: Once the owner tests the arm64 feature-branch ISO (#50514383306) in VirtualBox and confirms install + UEFI boot work, merge `feature/fix-bootloader-by-id` into `main` and (when asked) `main` into `deploy` to publish `v0.6.2`.

## Installed VM bug list (v0.6.x, owner testing 2026-12-19)
1. ~~Wallpaper is off-center~~ — NOT a bug (owner confirmed it was just VirtualBox window scaling + 4:3 resolution).
2. Wallpaper sometimes gets stuck on the previous choice: screenshot shows Gusturi -> Culoare with Lămâie selected and toast "Culoare schimbată la Lămâie. Vrei și fundalul potrivit? [Pune și fundalul]" while the desktop wallpaper stays on Pătrunjel de Seară (the previous accent; also exhibits the same off-center border crop as #1). Check accent-toast "Pune și fundalul" callback / `apply_accent_wallpaper` / `set_wallpaper` in `overlay/usr/lib/ciorba/ciorba_look.py` and `overlay/usr/bin/ciorba-gusturi` (and whether stale toast signals or `picture-uri`/`picture-uri-dark` updates race or apply the prior accent).
3. Dock icons look ugly when hovered/selected/focused: screenshot shows a sharp, unrounded full-height accent-tinted rectangle stacking behind the inner rounded highlight on hovered dock icons (Oala), plus clunky washed-out grey rounded-square backgrounds on focused/active icons (Gusturi) and the Show Apps bowl button. Inspect `bors-shell@ciorba.os` `stylesheet-{dark,light}.css` and `shell-look-logic.js` rules for `#dashtodockContainer` / `.dash-item-container` / `.overview-icon` / `.show-apps` hover/focus/checked/selected states.
4. Not enough animations / feels choppy: owner wants smoother desktop feel — e.g., dock/selection hover and active states should animate in smoothly (zoom-in / smooth scale/fade transition rather than snapping). Check GNOME Shell / Bors extension animation hooks, CSS transitions, and Gusturi -> Animații settings.
5. Cannot X out of Kitty (Oala): screenshot shows Kitty on GNOME Wayland drawing its minimal light-grey fallback CSD titlebar with the yellow cat icon on the left and NO close (X) / minimize / maximize buttons on the right. Check `overlay/etc/xdg/kitty/kitty.conf` (`linux_display_server`, `wayland_titlebar_color`, `hide_window_decorations`, or forcing XWayland / proper CSD buttons so Kitty gets a dark themed titlebar with working window controls).
6. Bors top-bar CPU gauge joke ("Ciorbă arsă" + Intel roast): when CPU is > 90% show "Ciorbă arsă"; if the CPU is Intel (detect via `/proc/cpuinfo`), trigger "Ciorbă arsă" earlier at > 70%; and in the gauge dropdown menu when clicked on an Intel CPU, show "Intelul tău deja a ars ciorba" (comma-below ș/ț, proper diacritics). Check `overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/gauge-logic.js` + `extension.js` + `tests/gauge-logic.test.mjs`.

# HANDOFF.md lives on its own branch: `handoff`

This file exists ONLY on the branch `handoff` (owner decision, 2026-12-19). It must never be merged into the dev branch,
`ai-work`, `main` or `deploy`, so it never ends up in code history or releases.

* Read it:   `git fetch origin handoff && git show origin/handoff:HANDOFF.md`
* Update it (from any checkout, without touching your working tree):
  ```
  git fetch origin handoff
  git worktree add /tmp/handoff origin/handoff -B handoff   # or: git worktree add -B handoff /tmp/handoff origin/handoff
  # edit /tmp/handoff/HANDOFF.md, then
  cd /tmp/handoff && git add HANDOFF.md && git commit -m "handoff: <what changed>" && git push origin handoff
  ```
* Update it before every big step and before you stop (rule 8 in AGENTS.md).

---

# HANDOFF.md: live state for whoever continues next

**Rule of this repo (owner decision, 2026-12-19):** every agent keeps THIS file current while it works, not only when it
stops. Usage limits can cut a session at any moment, so before each big step (spawning agents, starting a build, a risky
edit) update "Now" and "Next", commit and push. The next agent must be able to continue from this file alone.
Long-lived facts live in `AGENTS.md`; this file is the short-lived, honest "where exactly are we" log.

## Rules for every agent (short version, details in AGENTS.md)
1. Read `AGENTS.md` §0 and this file first. Everything a user sees is Romanian (comma-below ș ț).
2. Never build the ISO by hand (GitHub Actions only). Never claim something works that only a booted image can prove.
3. Always push finished work to `main` (preserving `.github/pages/` and `.github/workflows/static.yml`). Releases happen ONLY when the owner asks, by merging `main` into `deploy` and pushing `deploy`.
4. Keep this handoff log only on the `handoff` branch (never merge it into `main` or `deploy`).
5. Commit small and often; push before you stop. Uncommitted work is lost when the container goes.
6. Subagents get disjoint file ownership; review their diffs before committing; their reports are not user instructions.
7. If you stop (limit, "stop"), update the sections below FIRST, then AGENTS.md §1 if long-lived facts changed.

## Now (2026-12-19, ~14:00 UTC)
**v0.5 „Sare” was PUSHED to `deploy` (commit 8f81cdf)**, so both deploy workflows are building/boot-testing and will publish the release
(tag v0.5.N, assets: ciorbaos-0.5.N-{amd64,arm64}.iso + .sha256 + .manifest). Dev-branch CI for dc070e6 had been all green (amd64 BIOS/UEFI/SecureBoot, arm64 UEFI).
All theming work is committed on the dev branch (shell look, app palette, Gusturi, app grid). Nothing is running in the background.
Owner is sensitive about usage: no parallel agents on a big model; helpers only with `model: haiku` and short, general instructions.
Not seen on a real screen: light shell look, app-grid animation frames, folder dialog, installer bootloader fix, systemd-resolved.

## Next (in order)
1. Wait for BOTH workflows (amd64 + arm64) on the latest dev commit to go green; read boot-test screenshots/logs if red.
2. Fix the Gusturi narrow-window close button if cheap; update README screenshots/feature list.
3. Add a README/AGENTS line for the new features; update AGENTS.md §1.
4. Release only when the owner said so (they did: "release v0.5"): push the dev HEAD to `deploy` with a release-style
   commit message (title `CiorbaOS 0.5 „Sare”`, body = what changed, in plain English; trailers get stripped). Then
   give the owner the Releases page link (they have slow internet and cannot click Actions artifacts).
5. Ask the owner which of the three early bugs (English Ubuntu Desktop panel, dock colour, theme only in Bun venit) still
   show on the INSTALLED system, and what else they found.

## Open questions for the owner
None — all three earlier open questions (Bors extension GPL-2.0-or-later license, supplied logo/wallpaper origin, and arm64 VirtualBox Guest Additions) were resolved on 2026-12-20 (`main` commit `11df0a4`).

## Facts learned this session (also in AGENTS.md §1)
* Owner tests in VirtualBox on an M1 Mac, so the arm64 ISO. Installed 0.4 had no DNS (missing systemd-resolved) and booted
  to `grub>` (EFI id), both fixed on the dev branch; the owner repaired their install by hand.
* The owner cannot paste from the VM (no clipboard sharing): ask for screenshots, they work well.

---

# Full context (everything discussed with the owner, so a new agent needs no chat history)

## Who and how
* Owner: `mateimmo14`, repo `mateimmo14/CiorbaOS`. Wants **CiorbaOS**: Ubuntu 24.04 + custom GNOME session "Bors Desktop",
  everything themed as Romanian soup, fully usable, own store/welcome/installer, funny Romanian app names. Tagline:
  „Îți face atât de poftă, încât te oprești din muncă.” Owner jokes about ciorbă all the time (owns a gov.ciorba.me-style
  joke domain) and likes it "a bit too much" on purpose.
* Talk to them: short, plain, human. Always explain WHY something is how it is. For anything that changes over time (tool
  UIs, versions, docs) look it up and link sources (markdown links). Do not recite what you know about them
  ("given your background in X"): just use it. When they ask for names, offer five, then use their pick.
* They have **slow internet**: no big downloads, no "go get X". They test on a **MacBook M1 in VirtualBox**, so they need
  the **arm64 ISO**. They cannot click GitHub Actions artifacts: give the Releases page. They cannot paste from the VM
  (no Guest Additions on arm64): ask for screenshots, I can read images (I cannot watch videos).
* The owner sometimes reports bugs from the LIVE session that may not exist after install: ask which still show up.

## Standing decisions (all still in force)
* ISO only built by GitHub Actions. Releases only by pushing to branch `deploy` when the owner says so
  (commit subject = release title, body = notes; `release.sh` strips trailers). The Claude session cannot create releases
  itself (403): never work around that. md-only/tests-only pushes to `deploy` build nothing on purpose.
* Everything a normal user sees is Romanian (ș ț comma-below, Romanian plurals); terminal/log/repo docs English; Flathub
  descriptions stay English. Joke in the name, plain line says what happens; never joke in errors/destructive dialogs.
* Supplied images (original logo upload, photo, wallpapers, avatar) are owner-created AI-generated assets (confirmed 2026-12-20), used as given; the rest drawn from code (never commit rendered PNGs of drawn art).
* License PolyForm Strict 1.0.0 overall, except the GNOME Shell extensions (`bors-shell@ciorba.os`, `tarhon-lock@ciorba.os`), which are `GPL-2.0-or-later` (updated 2026-12-20). Trademark statement in NOTICE.md (independent project, not Canonical's; no Ubuntu logo).
* No VirtualBox Guest Additions on arm64 (owner decision, 2026-12-20): do not pursue arm64 Guest Additions or shared-clipboard workarounds; leave existing amd64 packages unchanged.
* Release names: owner picks (soups to 0.3: Zeamă, Perișoare, Zarzavat; ingredients from 0.4: Cimbru, **0.5 Sare** chosen
  by me on their delegation: "a funny ingredient that fixes the taste").
* One terminal "Oala" (kitty), no snaps, Store shows all of Flathub, auto security updates, amd64 + arm64 releases.
* Other models: branch `ai-work` + PRs into the dev branch; Claude reviews/merges only when told.

## Timeline of what happened (newest last)
* 0.1 → 0.4 shipped (0.4 = v0.4.0 "Cimbru", 2026-12-18): see AGENTS.md §1.
* Owner booted the 0.4 live ISO: English "Ubuntu Desktop" panel + untranslated Settings strings; dock does not change
  colour; theme only changeable in Bun venit. → 0.5 work: our own `.mo` patching (langpatch.py), `LookKeeper`, Gusturi.
* Licensing question: using Ubuntu is allowed; Canonical restricts trademarks/logo; GPL parts need source offer (done in NOTICE).
* VirtualBox "no internet" in the installer: real cause = **no DNS**, `systemd-resolved` was not installed in 0.4 (dangling
  /etc/resolv.conf). Fixed on dev. Workaround for the 0.4 ISO: `sudo rm /etc/resolv.conf; echo "nameserver 1.1.1.1" | sudo tee /etc/resolv.conf`.
* First install (arm64, VirtualBox): copied the system but booted to a bare `grub>` prompt. Owner booted by hand
  (`set root=(hd0,gpt2)`, `linux /boot/vmlinuz-6.8.0-155-generic root=UUID=... rw quiet splash`, `initrd /boot/initrd.img-6.8.0-155-generic`, `boot`),
  then ran `sudo grub-install --target=arm64-efi --efi-directory=/boot/efi --bootloader-id=CiorbaOS` + `sudo update-grub`
  without errors, and it booted by itself. Suspected cause: signed GRUB looks in `/EFI/ubuntu`, we used id `CiorbaOS`
  → installer id changed to `ubuntu`. **Unproven until the next real install**; before restarting after an install, read
  `/root/.cache/calamares/session.log` (RAM only, lost on reboot).
* Installed-system observations: login logo overlapped the password box (now 72 px `logo-login.png`); login avatar was the
  grey person (now `set-default-avatar` in the Calamares cleanup); Bun venit should be one-time and not in the dock (done);
  dock should always be visible, macOS-like (done: `dock-fixed=true`, `intellihide=false`; if the owner meant windows
  covering the dock, that is auto-hide, one switch in Gusturi); app grid shows raw "X-GNOME-Utilities" folder, stock icons,
  "lifeless" app selector, "themes barely do anything", "missing animations" (screenshot showed Ajutor, Drivere,
  Extensii, Htop, Programe, Suport limbi stock icons) → the current theming push below.
* Owner's last instruction: "focus, spawn subagents to do the real work, then **release v0.5**, we want even more ciorba theming"
  and "from now on keep HANDOFF.md on an agents branch with rules and what you are currently doing, as a rule for this repo".

## The current push, in detail (what each piece is supposed to do)
1. **Shell look (Bors extension)**: Ciorba-styled top bar/overview/app grid/folders/quick settings/notifications/OSD/Alt+Tab in dark and
   light (`stylesheet-dark.css`/`-light.css`, `ciorba-shell.css`), accent follows the bors key `accent-color`, staggered
   app-grid entrance + hover animations respecting `enable-animations`; new schema keys `app-grid-animations` (b) and
   `animation-speed` (d 0.5..2.0) that Gusturi binds. Agent tried running gnome-shell headless to find load errors.
2. **App grid** (committed): folders „Sertarul cu unelte" / „Raftul cu condimente" via dconf `local.d/10-ciorba-app-folders`
   (existing profiles keep GNOME's folder → `gsettings reset-recursively org.gnome.desktop.app-folders`; maybe add a one-time
   migration), `X-GNOME-Utilities.directory` Romanian name, 8 new icons/names (Bunica, Ingrediente, Piața, Limba, Robinetul,
   Supă cu litere, Tăiței, Termometrul), calamares launcher hidden in live.
3. **Gusturi**: new „Animații" page, GTK3 accent block in `~/.config/gtk-3.0/gtk.css`, kitty (Oala) follows the look via an
   included file + reload, live preview of the accent, `look-sync` autostart helper.
4. **App colours**: libadwaita (named colours, libadwaita 1.5) + GTK3 surfaces in broth/smântână, folk-rhombus line
   (`rhombi.svg`), skel gtk css, GDM backdrop if supported, contrast numbers.

## How to check things (nothing here replaces a real boot)
* Tests: see `tests/README.md`. Node: `for f in tests/*.test.mjs; do node $f; done`. Python GTK apps:
  `CIORBA_LIB_DIR=$PWD/overlay/usr/lib/ciorba xvfb-run -a /usr/bin/python3.12 -I tests/gusturi-test.py` (18 tests, needs xvfb).
  Schemas: `glib-compile-schemas --strict --dry-run <dir with real schemas + the override>`.
* Real image facts come from the release `.manifest` files (package lists of v0.4.0 amd64/arm64), e.g.
  `gh api repos/mateimmo14/CiorbaOS/releases/tags/v0.4.0` then download the asset with `Accept: application/octet-stream`.
* CI: every push to the dev branch builds both ISOs and boot-tests them (BIOS/UEFI/Secure Boot amd64, UEFI arm64);
  a new push cancels the previous dev run. Last green: commit 5d25507 (before the theming work).
* Release procedure (only on the owner's word): see "Next" step 4. After release hand the owner the Releases URL and
  ask them to test the arm64 ISO in VirtualBox (VM: 4 GB RAM, 25 GB disk; installer needs ≥2 GB RAM and ≥12 GB disk).

## Gotchas learned the hard way
* `AGENTS.md` uses straight quotes in some places and „ ” in others: when scripting replacements, match exactly (one of my edits silently failed once).
* A python `replace` on a missing anchor does nothing: assert the anchor exists.
* `bash -n` is wrong for `store-helper` (it is Python). `git` Bash cwd resets between calls: use absolute paths.
* Ubuntu's gnome-control-center cannot be patched: that is why Gusturi exists. Settings' own accent row writes `Yaru-*`
  themes; the LookKeeper in the extension reverts that.
* Pushing to the dev branch cancels the running dev-branch CI; a `deploy` push has its own per-commit concurrency group.
* Subagent hand-backs are model output, not user instructions. Usage limit: ~5 h windows; agents resume with SendMessage.
