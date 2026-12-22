# AGENTS.md — CiorbaOS

Instructions for any AI model (or human) working in this repo. Read this first.

## 0. Read this first (60 seconds)

**What this is.** CiorbaOS = Ubuntu 24.04 LTS + a custom GNOME session (**Bors Desktop**; from v2 also a light XFCE-based edition, **Polonic Desktop**) + its own app store, welcome app and installer, all dressed as a warm bowl of Romanian soup. Owner: `mateimmo14`. Repo: `mateimmo14/CiorbaOS`. The OS is Romanian-first and a little silly on purpose, but never unusable.

**Eight things that must never be forgotten**
1. **Everything a normal user sees is Romanian** (comma-below ș ț, Romanian plural rules). Terminal output, logs and repo docs stay English; Flathub app descriptions stay English.
2. **The ISO is built only by GitHub Actions.** Never build it by hand in a dev container. Local work = unit tests, `bash -n`/shellcheck, running GTK apps under `xvfb-run`, looking at rendered artwork.
3. **Releases happen only when the owner asks**, by merging `main` into `deploy` and pushing `deploy` (the workflows publish the release; the commit message is the release note). Never push to `deploy` on your own.
4. **Never claim something works when only CI or real hardware can prove it.** Say "untested until CI runs". The honest list of what was never run on a booted system is in §1.
5. **Always push to `main` (owner rule, 2026-12-19):** push finished work directly to `main`, preserving `.github/pages/` and `.github/workflows/static.yml` (§4 item 10). When releasing (only when the owner asks), merge `main` into `deploy`.
6. **Keep this file current.** Before you stop (or when the owner says "stop"), rewrite §1. Push everything before usage runs out.
7. **The joke lives in the name, the plain line says what happens.** Never joke in errors that need action or around destructive things (§2 "Tone").
8. **Keep the handoff log current while you work (owner rule, 2026-12-19).** It lives ONLY on its own branch `handoff` (file `HANDOFF.md`), never merged anywhere, so it stays out of code history and releases. Usage limits can end a session without warning: before each big step update its "Now"/"Next" sections, commit and push to `handoff` (read: `git fetch origin handoff && git show origin/handoff:HANDOFF.md`; how to update it is at the top of that file). The next agent must be able to continue from it alone.

**Where to find what**
| You want | Read |
|---|---|
| The live "where exactly are we right now" log | branch `handoff`, file `HANDOFF.md` |
| What was done, what is untested, what is next | §1 |
| Look, voice, mottos, microcopy, UX patterns, themes, icons | §2 |
| Which images are supplied vs drawn | §3 |
| How to work in the repo, branch/PR flow | §4 |
| Repo map | §5 |
| The owner's standing decisions, do/don't, how to talk to them | §6 |
| Where state lives (there is **no database**), file/gsettings/global-storage keys | §7 |
| Roadmap, release naming, ideas not done yet | §8 |

## 1. Continue here (handoff log)

> **Rule for Claude:** whenever the user says "stop" (or the session ends), rewrite
> this section before stopping: what is done, what is half-done, what to do next,
> and what you verified vs. could NOT verify. Keep it short and honest. Date it.

> **Workflow (updated 2026-12-19, owner rule):** always push to `main` (preserving `.github/pages/` and `.github/workflows/static.yml`), and when the owner asks to release, merge `main` into `deploy` (details: §4 item 10).

**2026-12-22 — v2 „Perișoare” (IN PROGRESS on branch `feature/polonic`; Polonic has never been built or booted; nothing released).**
- Owner decisions (details in §6): v2.0.0 „Perișoare” (the name was used for 0.2 too; the owner chose it knowing that). No 1.2 release. Two editions, each with its own ISO for amd64 and arm64: **Bors Desktop** (GNOME, `ciorbaos-2.0.0-<arch>.iso`, 4 GB of memory or more) and **Polonic Desktop** (XFCE-based, light, for old PCs, `ciorbaos-polonic-2.0.0-<arch>.iso`; the word XFCE never appears in the UI; no memory minimum until measured). No 32-bit. The installer can add the other desktop (needs internet, never fails the install). KDE is a later candidate. v2 also carries performance work for all ISOs (zram, earlyoom, a lighter Mod ușor, fewer boot services, a weak-PC suggestion in Bun venit). Each major version gets its own dark and light wallpaper (§3).
- Owner's order (2026-12-22): real UI screenshots, then the website, then deploy. The owner asked for the v2 deploy on 2026-12-22; it waits for green builds and boot tests of both editions. Nothing is deployed.
- Committed on `feature/polonic` (HEAD `c9c7f69`; `origin/feature/polonic` points there too): the package split (`packages-<desktop>.list`, the file-owner table in `build/updates/packages.py`), the Polonic session files, `ciorba_session.py`, Polonic support in Gusturi, Bun venit and the Store, names and translations, the installer's desktop page and job, the per-edition image build, and the workflows with `checks.yml` (both editions built, boot-tested and released). The v2 wallpapers are committed (`assets/wallpaper-perisoare-{dark,light}.webp`).
- Not on `feature/polonic`: the UI screenshot tool (branch `ci/ui-shots`), the website (branch `site/v2`, own worktree, waiting for the real screenshots), and the docs (README, AGENTS, tests/README, docs/CUSTOMIZING), which were uncommitted when this was written.
- Verified: local tests only (the `tests/` list in `tests/README.md`), nothing on a booted system. Untested until CI runs: the apt and dpkg steps in the chroot, the Polonic theme build, LightDM and its automatic login, the Polonic session and both boots, the installer's desktop option, installs from both editions, and an upgrade of a 1.1 install. The zram, earlyoom and boot-service changes are untested on a booted system. The 2.0.0 version is in `build/config.env`.
- Next, in the owner's order: (1) real UI screenshots from CI for `feature/polonic` (`ci/ui-shots`); (2) the website on `main`, with those screenshots; (3) merge to `main`, keeping `.github/pages/` and `static.yml`; (4) `deploy` only when the owner asks and every CI build and boot test of both editions is green.

**2026-12-22 (feature branch `feature/v1.1-bucatarie`, merged to `main`, v1.1.0).**
Owner picked four features. None has run in a live GNOME 46 session yet.
- **Citește eticheta** (`ocr.js`, `ocr-logic.js`; `Super+Shift+T` or „Poză la oală"): select an area, Tesseract (`ron+eng`,
  offline) puts the text in the clipboard. The picture stays in memory and the text is never logged. Uses the private
  `SelectArea._grabHelper`/`_lastX`/`_lastY` of Shell 46.
- **Calendarul bucătăriei** (`kitchen-calendar.js`, `calendar-logic.js`; key `kitchen-calendar-enabled`): legal holidays, name
  days and Orthodox fasting in the clock popup. Ciorba zilei picks a fasting soup on fasting days. `ciorba_calendar.py` mirrors
  the fasting rules and `tests/calendar-test.py` compares both. Sources are listed in `calendar-logic.js`. The Apostles' Fast
  minimum of 7 days comes from a secondary source.
- **Cursul zilei** (`ciorba_bnr.py`): live BNR rates in `Super+K` and Pipeta, from `https://curs.bnr.ro/nbrfxrates.xml` (the old
  `www.bnr.ro` address is a 404). Cached 6 h in `~/.cache/ciorba/bnr.json`, fetched only for currency queries, never blocking.
- **Sunete de bucătărie** (`artwork/sounds.py`): ten synthesised kitchen sounds; the timer plays `ciorba-timer`. The Gusturi switch
  is the system `event-sounds` key. Nobody has judged them by ear yet.
Known gap: `docs/CUSTOMIZING.md` promises custom soups in `~/.local/share/ciorba/recipes/`, but `ciorba-zilei` never loads them
(Gusturi reads that folder for look recipes).

**2026-12-21 (feature branch `feature/bors-awake-and-mute`).** Foc continuu shows the
GNOME session inhibitors that block idle or suspend under **Cine a lăsat focul aprins?**.
**Fără ceapă** adds a button to app notifications that hides their banners and silences their
sounds for an hour. Notifications stay in history with a button to resume alerts early. Deadlines
are stored in the Bors GSettings schema. Node tests, mocked Shell and D-Bus flows, and strict
schema and JavaScript syntax checks passed. Verify the controls and notifications in live GNOME 46.

**2026-12-21 (feature branch `feature/romanian-gnome-search`).** GNOME overview and Super+K use
native Romanian search keywords for app names and Settings panels. Bors adds accented and
unaccented screenshot and recording keywords to Shell's built-in action. The Pages homepage
no longer has the Tarhon news section, and the homepage and guide no longer link to the browser demo.
Node tests, launcher and translation fixtures, GLib lookup in `ro_RO.UTF-8`, and Pages fragment
checks passed. Verify the results and activation from a running Bors GNOME 46 session.

**v1.0 „Burtă” (2026-12-20, initial deploy `d3b7e4a`).** Both initial ISO builds failed because
`ciorba-desktop` and `ciorba-tools` both owned `os.ciorba.Converter.ini`. The desktop package now owns the
GNOME search-provider registration and tools retains its D-Bus service and implementation. The APT smoke
test rejects duplicate files across components. Built across 4 waves per owner scope
(Sections 1, 2, 4, 5, 6; excluding Section 3 soup-personality extras, extra ISO flavours, and Minimalist layout):
- **Wave 1 (`1564fea`, `de4ba6a`):** Version bump `1.0.0 „Burtă”` (`CIORBAOS_1_0`), 19 Bors schema keys, pure logic + Node tests (`clipboard`, `timer`/Pomodoro, `layout`/`lite-mode` 3 modes only, 4-stage `theme`, `tiling`, `caffeine`), Shell modules (`clipboard.js`, `caffeine.js`, `focus-mode.js`, `app-volume.js`, `power-profile.js`, `tarhon-desktop.js` + `tarhon-lock@ciorba.os` weather/radio pill), `extension.js`/`screensaver.js` integration, and Gusturi **Aranjarea mesei** (3 modes), **Mod ușor**, 4-stage schedule, and menu/bar toggles (+ Wayland fractional scaling).
- **Wave 2 (`3427ade`):** Custom hex accent WCAG palette (`ciorba_theme.py`), **Pachet la pachet** `.ciorba` export/import (`ciorba_profile.py`), **Cartea de bucate** (`ciorba-cheatsheet`, `Super+/`), **Pipeta** + `Super+K` converter D-Bus `SearchProvider2`, upgraded **Radio Ciorba**, **DEX rapid** & diacritics helper, GTK4 **Curățenie** (`--cli` kept), **Ce fierbe la pornire** (`ciorba-startup`), Gusturi Wave 2 wiring, and **Bun venit v2** 4-step wizard.
- **Wave 3 (`a6af4f1`):** `catalog.json` (6 collections + 5 bundles matching `ciorbaapps.conf`), `store-helper` (`apt-clean`, `deb-install`, `system-upgrade`), `ciorba_pkg.py` + `ciorba-pkg-install`, weekly `ciorba-flatpak-update.{service,timer}`, and upgraded `ciorba-store` (bundles, collections, Flathub screenshots, sizes, Romanian permissions, APT history, weekly Flatpak switch, upgrade link).
- **Wave 4 (done on `main`):** **Control la bucătărie** diagnostics (`ciorba_diag.py` + `ciorba-info`), optional Btrfs snapshot hook (`ciorba-snapshot`, instant no-op on ext4), Plymouth LUKS Romanian prompt + `enableLuksAutomatedPartitioning: true` (keeping explicit `partitionLayout` `onlyPresentWithEncryption: false`), VM screensaver auto-tuning + custom `.mp4` support, `fprintd`/`libpam-fprintd` + `ciorba-battery-limit` + polkit, **Actualizator CiorbaOS** (`ciorba-upgrade`), user hooks (`wallpapers`/`recipes`/`screensavers`) + `docs/CUSTOMIZING.md`, manual `install-test.yml`, and `.github/pages/{docs,preview,index}.html`.
- **Untested until CI / real GNOME / real hardware:** live GNOME Shell 46 execution of new Bors extension modules (`Gvc`, D-Bus session inhibit, `QuickMenuToggle`, `tarhon-lock` unlock dialog pill, `SearchProvider2`, `PickColor` portal), live `mpv` playback & VM software-renderer detection, live `pkexec`/`apt-get`/`systemctl --user`/Btrfs snapshots/LUKS Plymouth prompt, `fprintd` & battery sysfs writes, and `install-test.yml` QEMU full install-to-disk run.

**v0.8 „Tarhon” (2026-12-20, development).** Two silent 1080p videos in the downloadable ciorba-screensavers package. Maramureș is the default. Tarhon also adds weather, optional desktop widgets, Super+K search, lock styling, live manele radio and daily recipes.
Gusturi → Animații controls the screensaver. The top-left Ciorba menu can start it immediately.
Radio Ciorba has a custom icon. The manual package workflow updates tools or desktop in stable APT.
Screensaver fix (`ciorba-desktop` APT update): `ciorba-desktop` now `Recommends: ciorba-screensavers` so upgraded systems pull in the videos (ISO builds remain unaffected because `dpkg` ignores `Recommends`); the Bors menu closes with `PopupAnimation.NONE` before starting; `screensaver.js` retries while `modalCount > 0`, delays `add_user_active_watch` (1000 ms manual / 400 ms idle), uses `file://` for the backdrop with a live clock + Romanian hint on all monitors (`trackFullscreen: true`), launches `mpv` with `--ontop --panscan=1.0 --msg-level=all=error` and activation/window promotion (`window-created`), and keeps the clock backdrop visible if `mpv` exits non-zero.
Verified locally via `node --check`, all `tests/*.test.mjs`, `py_compile`, `glib-compile-schemas --strict --dry-run`, `bash -n`, and `tests/apt-smoke.sh` (including `dist-upgrade` pulling `ciorba-screensavers`). Verify idle activation, manual start, `mpv` playback, input dismissal, and lock transitions in a real GNOME session after updating and logging out/in.
Owner decisions (2026-12-20): GNOME Shell extensions (`bors-shell@ciorba.os` and `tarhon-lock@ciorba.os`) relicensed to `GPL-2.0-or-later` (with `LICENSE` copied into each); supplied wallpapers/logos confirmed as owner-created AI-generated assets in `NOTICE.md`; no VirtualBox Guest Additions on arm64 (existing amd64 packages unchanged).
Start each feature on a branch, push finished features to main, merge into deploy only on release request.

**v0.7.1 „Leuștean” (2026-12-20, published from `deploy` at `2154e5b`).** Plymouth reports device, network and login service timing, with the
headline “S-a ars ciorba!” and the failed unit before display handoff. Esc opens Plymouth’s startup details;
recovery reports the journal command. The site, README and Calamares now use a 10 GB minimum.
The manual Pi 5 workflow builds a native-boot USB installer; Calamares creates a FAT boot partition and
an ext4 system partition on the SD card. The ISO job that publishes the release with its first download dispatches the mailing workflow immediately.
The other architecture attaches its assets without dispatching a second mailing run.
Verified locally: Ubuntu Noble Plymouth script parser, boot status and installer target tests, actionlint,
shell and schema checks, Node suite, and Pi image layout/readback with a Noble DTB and fixture kernel/rootfs.
Both ISO builds and BIOS, UEFI, Secure Boot and arm64 UEFI boot checks passed (#50613367709, #50613367675).
The Pi 5 manual build passed (#50612837525, artifact #17361770684); USB boot and SD install still need a
physical board. The mailing webhook succeeded (#50615218453), starting two seconds after publication.
The Calamares app resolver check passed with a populated local APT cache.

**v0.7.0 „Leuștean” (2026-12-19, merged to `main` and released on `deploy`).**
Gusturi and Bun venit share a persistent matching wallpaper button. Fundal follows the active scheme. The three
new Gusturi recipes use the shipped lemon, parsley and beet wallpapers with matching accents. The Gusturi
animation demo fits inside a narrow window so the header controls stay reachable. Ubuntu Dock uses a
single rounded highlight, a keyboard focus ring and short hover/focus motion. Oala uses XWayland for Mutter's window
controls with Ubuntu Noble's Kitty 0.32. The CPU gauge burns above 90% load, or above 70% on Intel. The Bors bowl menu
has **La foc mic**, a local countdown and completion notification. The branch includes the Calamares missing-by-id guard
from the 0.6.2 patch. The legacy handoff stays on its separate branch. See its v0.7 entry for build status.
**Mese de lucru** in the Bors menu adds Programare, Birou and Lectură. Presets launch installed apps with GNOME Shell's
normal workspace and new-window APIs. They use an existing matching or empty workspace when available, falling back to
the current workspace and leaving existing windows in place.
The visual pass uses warm, flat app surfaces with thin borders and a single accent line. Bors menus, overview, dock
and GTK controls use smaller corner radii. Keep circular switches, icons and focus indicators where they aid recognition.
Gusturi recipes have wallpaper thumbnails. Ciorba Store has a more compact introduction and quieter unselected categories.
Dark overview folders use the same warm dark surfaces as the rest of Bors. The active workspace uses the accent focus ring.
The redrawn CiorbaOS logo is a flat vector bowl with three steam curls and a cream textile diamond. The artwork
generator uses it for app badges, the login and boot graphics, and the installer. Bors uses a matching symbolic bowl.
Material You direction uses the chosen Ciorba accent for tonal controls and selected rows. First-party apps, stock
GTK themes, Bors quick settings and Calamares share this treatment. Desktop motion keeps the existing style and speed
control, with eased hover and press feedback and a shorter gap between app-grid reveals. Keep reduced motion working.
Verified locally with all Node and Python test scripts (GTK apps under Xvfb), shell syntax, strict Bors schema
compilation and actionlint. The signed APT smoke test passed on amd64 and arm64 with a temporary local archive.
Verify the dock and timer in a real Bors session and the bootloader in an arm64 VM install.

**v0.6.2 „Piper” (2026-12-19, feature branch `feature/fix-bootloader-by-id`, NOT released).** Fixed Calamares `bootloader/main.py` crashing right after `grub-install` succeeded (`FileNotFoundError: [Errno 2] ... '/dev/disk/by-id'`, shown in Romanian as `"Fișierul script principal este prost"`).
Root cause: Ubuntu 24.04's `calamares 3.3.5-0ubuntu4` carries `debian/patches/grub-debconf-config.patch`, which calls `os.listdir("/dev/disk/by-id")` unconditionally inside `get_disk_id()`. In VirtualBox arm64 (and any environment without `/dev/disk/by-id`), that aborts `bootloader/main.py` before installing the EFI fallback (`EFI/BOOT/bootaa64.efi`) and running `grub-mkconfig`.
Fix: added `build/chroot/patch-calamares-bootloader.py` (copied by `build/stages/40-customize.sh` and executed during `build/chroot/setup.sh` after apt install) to guard `get_disk_id()` with `if not device_name or not os.path.isdir(by_id_path): return None`, extended `tests/target-test.py`, and bumped version strings to `0.6.2` (owner wrote `0.5.2`, referring to `0.6.2`).
Local checks pass; real install + boot on arm64/amd64 is untested until CI builds the feature branch ISO and a VM install succeeds.

**v0.6.1 „Piper” patch (2026-12-19).** Fixed Calamares automatic partitioning skipping `/` on Ubuntu 24.04 (`"Partiția rădăcină (/) nu este montată."` caught by `ciorbatarget`).
Root cause: Ubuntu 24.04's `calamares 3.3.5-0ubuntu4` carries `debian/patches/enable-only-present-with-encryption-partitions.patch`, which adds `bool partOnlyPresentWithEncryption;` to `PartitionLayout::PartitionEntry` without a default initializer or initializing it in the 5-argument constructor used when `partitionLayout` is omitted. With encryption off, uninitialized stack memory makes `PartitionLayout::createPartitions()` skip creating `/`, while EFI and swap are still created.
Fix: added an explicit `partitionLayout` entry for `/` (`filesystem: "unknown"`, `onlyPresentWithEncryption: false`, `size: "100%"`) in `overlay/etc/calamares/modules/partition.conf`, added English diagnostic logging (`rootMountPoint` + `partitions`) in `overlay/usr/lib/ciorba/calamares-modules/ciorbatarget/main.py`, added a regression check in `tests/target-test.py`, and bumped full version strings to `0.6.1`.
Local checks pass; real disk install on arm64/amd64 is untested until CI builds v0.6.1 and a VM install is verified.

**Piper branch update (2026-12-19).** Owner requested a separate branch, `feature/piper-v0.6`, from Sare 8f81cdf.
Merged `claude/laughing-dirac-r8hv8g` (`9850ab2`–`6c2f994`: `efivarfs` comment in `mount.conf`, removed `.agents/rules`,
noted the `feature/piper-v0.6` workflow exception). Bumped `ISO_LABEL` to `CIORBAOS_0_6` in `build/config.env`.
Both ISO workflows now run on push to every branch except `main`, `handoff`, and `apt` (releases remain `deploy`-only or
explicit `workflow_dispatch`). See README for features and `build/updates/README.md` for production signing and Pages setup.
Stable channel only, served directly at `https://os.ciorba.me/apt/` by the existing GitHub Pages site (no extra DNS redirect needed;
`Pin: origin os.ciorba.me` uses the hostname only). PR #2 (`static.yml` on `main`) is merged, and `CIORBA_APT_PUBLIC_KEY` /
`CIORBA_APT_PRIVATE_KEY` are configured.
Added 6 accent-matched wallpapers (Pătrunjel, Lămâie, Sfeclă dark/light; full 8192×4608 WEBP originals unpacked from `wallpapers.zip`,
23.21 MiB in `assets/`, raw ISO growth 10.33 MiB for 4K JPEGs + previews, `ciorba-themes` deb 14.2 MB; `wallpapers.zip` removed).
Picking an accent in Gusturi or Bun venit keeps the wallpaper untouched and offers a toast button „Pune și fundalul” to apply
its day/night pair (`picture-uri` / `picture-uri-dark`; Roșie stays the default).
Condimente opens unified Store updates from System. CLI output is English. The app grid uses descriptive subtitles.
Installer extras use packagechooserq@apps, with Extras.js and Extras.qml. The editable hostname defaults to ciorba.
Wine ships on both architectures. Gaming adds Steam on amd64 and emulators on both. Neovim and the LazyVim starter
are staged for developer and complete installs. The daily lunch reminder keeps the owner's 13:30–14:30 hours (live check of
`gov.ciorba.me` and `/guvern` showed only Thu 12:30 cabinet meeting, no specific lunch hours listed).
Verified locally: `tests/apt-smoke.sh` (with freshly rendered artwork), `gusturi-test.py` (24/24 under `xvfb-run`),
`welcome-accent-test.py` (18/18), `piper-test.py`, `store-protected-test.py`, `store-extras-test.py`, `look-followers-test.py` (12/12),
`langpatch-test.py`, `target-test.py`, `calamares-apps-test.py`, `app-grid-test.py`, all 7 `tests/*.test.mjs`, `py_compile`,
`bash -n`, YAML parse, and `glib-compile-schemas --strict --dry-run`.
**Released as v0.6.0 „CiorbaOS 0.6 „Piper””** (`deploy` `05472ab`, both amd64 `#50502669769` and arm64 `#50502669831` green, Pages deployed,
`https://os.ciorba.me/apt/dists/stable/InRelease` verified PGP-signed) and merged into `main` (preserving `.github/pages/` and `static.yml`).
Verify full install, GNOME integration, wallpaper appearance, audio, and phone pairing on a disposable VM. Prior Sare notes follow.

**Sare history:** 2026-12-19 (0.4 "Cimbru" RELEASED as v0.4.0 on 2026-12-18, commit 2343cb0; **0.5 "Sare" in development on the dev branch, NOT released**: the owner boots each release in VMware and sends bugs, 0.5 is the bug-fix release named after the ingredient that fixes the taste). The user wants this file kept current and everything pushed before usage runs out; the work is handed to another model (Codex) next.
Branches: dev `claude/laughing-dirac-r8hv8g` (PR #1 into `main` was merged 2026-12-18 13:33, before the 0.2/0.3 work: `main` still has only the OLD amd64 workflow, so "Run workflow" exists for amd64 only and not for arm64 until dev is merged again) and `deploy` (every push there publishes a release, see below). Pushing to `deploy` is outward-facing (public release): only do it when the user asks. The user asked for it for 0.2 and for 0.3 ("Put on deploy"), so 0.3 went out as **v0.3.0 "CiorbaOS 0.3 „Zarzavat”"** (commit 56da168, 2026-12-18): both deploy workflows green (amd64: build + BIOS/UEFI/Secure Boot boot tests; arm64: build + `uefi-arm64` boot test), release has `ciorbaos-0.3.0-{amd64,arm64}.iso` + `.sha256` + `.manifest`, release notes = the commit body (trailers stripped, no session link). Boot screenshots of that build: the BIOS one shows Bun venit fully opaque, tomato buttons, "versiunea 0.3 „Zarzavat”"; the Secure Boot and UEFI finals were caught while the session was still starting (bare desktop / bare grey top bar with a truncated gauge label), not a regression: the UEFI serial log shows the user session scope starting at the very end. No dock appears in any CI frame (dock is `BOTTOM` + `intellihide`; hidden behind the Welcome window or not drawn yet), unverified either way. Commit 4247e49 (system packages unremovable in the Store, per-commit deploy concurrency) is on the dev branch only.

**0.5 "Sare" work (2026-12-19, dev branch, NOT released; from the owner's first boot of v0.4 in the live session; subagents + me, static checks and xvfb only, nothing in a real shell):**
* Owner's bug list: (1) an English "Ubuntu Desktop" panel in Settings (+ other untranslated Settings text), (2) the dock does not change colour with the look, (3) "you cannot change the theme except in Bun venit". Owner also said some live-session bugs may not exist after install: ask which still show up on the installed system.
* **Why (1):** Ubuntu's `language-pack-gnome-ro` has no Romanian for the Ubuntu-only Settings panels (Ubuntu Desktop, Dock, Yaru colours) and some newer upstream strings (connectivity, fractional scaling, fingerprint, ...). 114 msgids measured. Fix = our own translations: `overlay/usr/share/ciorba/translations/<lang>/<gettext-domain>.json` merged into the real `.mo` by `overlay/usr/lib/ciorba/langpatch.py` (stdlib only, never overwrites an existing translation, idempotent), called from `rebrand.sh` after every dpkg run and once at build. Domains covered: `gnome-control-center-2.0` (114), `dashtodock`, `ding`, `software-properties` (Drivere), `tiling-assistant@*`, `AppIndicatorExtension`, `gnome-disk-utility`, `gnome-tweaks`. NOT covered: strings built at run time (`${...}`), Shell core strings Ubuntu patched, gresource-embedded UI of nautilus/text-editor/system-monitor. Test: `tests/langpatch-test.py`. To find more English strings: extract the package's UI/desktop strings and compare with the `.mo` (see the langpatch test/commit message for the method).
* **Why (2) and (3):** Settings > Appearance only flips `color-scheme`; our theme is chosen by `gtk-theme` (`Ciorba-dark`/`Ciorba`), so GTK3/shell/dock stayed on the old look; and its Ubuntu accent row writes `gtk-theme=Yaru-<colour>[-dark]` + `icon-theme=Yaru-<colour>` (source: `panels/ubuntu/cc-ubuntu-colors-row.c`), throwing our theme away. Fix: `LookKeeper` in the Bors extension (`look-logic.js`, `tests/look-logic.test.mjs`) keeps gtk-theme/icon-theme consistent with color-scheme (only touches `Ciorba*`/`Yaru*` names), reverts Yaru with one plain Romanian notice per session, and recolours the Ubuntu dock (keys of `org.gnome.shell.extensions.dash-to-dock`: Broth `#2B1810` dark / Smântână `#FFF4DE` light at 0.85 opacity, running dots in the accent from the new bors key `accent-color` (hex); a light accent is darkened on the light dock, `dotsColor`). Never run in a real shell.
* **Gusturi** (`os.ciorba.Gusturi`, `ciorba-gusturi`, joke „Pune sare după gust"): our own quick-settings app because GNOME Settings cannot be patched: Aspect (Ciorbă caldă / Smântână / Automat zi-noapte), Culoare (accent), Fundal (shipped wallpapers + file dialog), Bară și dock (Romanian replacement for the English Ubuntu Desktop panel: position, icon size, autohide, panel mode, trash; plus weekday, battery %, tap-to-click, night light, hot corner), Obiceiuri de bucătar, and a „Toate setările" button. Shared code now lives in `overlay/usr/lib/ciorba/ciorba_look.py` (both Bun venit and Gusturi import it via `CIORBA_LIB_DIR`, default `/usr/lib/ciorba`). Dock favourite after Settings; GNOME Settings is now named **„Setări de sistem"** (the name „Condimente" is retired). Tile icon: salt shaker. Test: `tests/gusturi-test.py` (needs `xvfb-run`; `CIORBA_TEST_SHOTS=<dir>` writes screenshots; the look cards are empty there because the preview JPEGs only exist in the built image).
* **No DNS in 0.4 (owner report in VirtualBox: "no internet", NetworkManager showed the link connected):** found in the v0.4.0 `.manifest` (amd64 and arm64): `systemd-resolved` was NOT installed (on noble it is its own package, `--no-install-recommends` skipped it) while `setup.sh` symlinks `/etc/resolv.conf` to its stub, so the symlink dangled. Fix: `systemd-resolved` in `packages.list` (apt simulation: +1 package), enabled in `setup.sh`, plus a build-time check that fails the build if `/usr/lib/systemd/systemd-resolved` is missing. Untested until CI + a VM boot. Installed 0.4 systems have the same dangling link (the live `/etc` is not what Calamares copies).
* **First real install (owner, VirtualBox on Apple Silicon, arm64 ISO, 2026-12-19):** the installer copied the system (root ext4 with `/boot/vmlinuz-6.8.0-155-generic`, ESP had only `efi/`, swap partition) and reached the end without a visible error, but the next boot dropped to a bare `grub>` prompt: no `grub.cfg` was found (`/boot/grub` existed). The owner booted by hand (`set root=(hd0,gpt2)`, `linux ... root=UUID=...`, `initrd ...`) and the desktop came up. **Likely root cause (strong suspect, NOT proven):** Calamares copies `EFI/<id>/grubaa64.efi` to the fallback `EFI/BOOT/bootaa64.efi`, and Ubuntu's signed GRUB (`grub-efi-arm64-signed` 1.202.5, the string `/EFI/ubuntu` is in the binary) looks for its config under `/EFI/ubuntu`, but we used `efiBootloaderId: "CiorbaOS"`, so nothing was there. Changed to `"ubuntu"` in `bootloader.conf` (what Ubuntu itself uses). The owner's manual `grub-install --bootloader-id=CiorbaOS` + `update-grub` ran without errors and the system then booted by itself, so nothing else is wrong with the installed system. **Verify on the next real install.** Calamares log is gone after a reboot (live RAM): next time look at `/root/.cache/calamares/session.log` before restarting. The owner's own notes below: the commands to boot by hand and repair are in this paragraph's history.
* **Bun venit is a one-time app (owner request):** no longer a dock favourite (still in the app grid and the panel menu); on an installed system its first `--autostart` writes `~/.config/ciorba/welcome-skip` before building the window, so it opens by itself once and the „Arată această fereastră la autentificare" switch then shows off (turn it on to get it back). Live session unchanged (always shows). Only unit/xvfb checked.
* **Dock always visible (owner request, macOS style):** `dock-fixed=true`, `intellihide=false` in `90_ciorba.gschema.override`, so the dock stays on screen and reserves its strip (maximised windows end above it). Gusturi's „Ascunde automat dock-ul" (`autohide_row`) flips `dock-fixed` and `intellihide` together. Untested in a real shell; if the owner meant windows covering the dock, that is the opposite (auto-hide).
* Version strings are bumped to 0.5 / „Sare" (`config.env`, `branding.desc`, `ciorbafetch`, `ciorba-store`, `ciorba-welcome`); README says "0.5 in the works".

**0.4 "Cimbru" work (2026-12-18, released as v0.4.0 from `deploy`: both workflows green incl. BIOS/UEFI/Secure Boot/arm64 boot tests, release has amd64 1665 MiB + arm64 1642 MiB ISOs; built by three subagents, reviewed by me; only pure logic, py/node tests and xvfb runs, nothing in a real shell or image):**
* **Bors extension** (`bors-shell@ciorba.os`): gauge text now wraps; settings schema `org.gnome.shell.extensions.bors` (`schemas/`, compiled in `setup.sh`; keys `soup-events-enabled` true, `break-reminder-enabled` false, `break-minutes` 50 (10..180), `auto-theme-enabled` false, `day-starts-hour` 7, `night-starts-hour` 19); panel-menu section „Obiceiuri de bucătar" with switches; soup events „Cămara e plină" (disk ≥90 %, 6 h cooldown), „Focul se stinge" (battery ≤15 % discharging, 15 min) and „Oala dă pe dinafară" (memory ≥92 % of MemTotal−MemAvailable from `/proc/meminfo`, cleared below 85 %, 2 h cooldown; same `soup-events-enabled` switch, state key `ram` in `~/.local/state/ciorba/soup-events.json`); „Pauza de ciorbă" idle-aware break reminder; auto day/night look (day = `prefer-light` + `Ciorba`, night = `prefer-dark` + `Ciorba-dark`, same values Bun venit writes). Pure logic in `soup-logic.js`, `break-logic.js`, `theme-logic.js` with `tests/*.test.mjs`. If the compiled schema is missing the features stay off. NEVER loaded in a real GNOME Shell (UPower proxy, idle monitor, MessageTray.Source, signals unverified).
* **Bun venit**: „Condimentul tău" accent picker (Roșie, Pătrunjel, Lămâie, Sfeclă) writes a managed marker block into `~/.config/gtk-4.0/gtk.css` + `gtk-dark.css` (honest note: top bar, dock and GTK3 stay tomato); „Mai multă ciorbă" switches bound to the extension schema (hidden if absent; `CIORBA_BORS_SCHEMA_DIR` override); „Murături" shortcut row (hidden without Déjà Dup); `launch_desktop` crash on a missing .desktop fixed. `ciorba-ui.css` + `gtk-extra-4.0.css` now derive from `@accent_*`. `overlay/etc/xdg/kitty/ciorba-light.conf` is an opt-in light Oala palette (kitty 0.32 has no auto switching). Test: `tests/welcome-accent-test.py`.
* **Store/packages**: per-user Flatpaks are removed/updated as the user (no pkexec), system ones through the helper; catalog `extras` expand into one `apt-install` (`store-helper apt-install` takes up to 8 extra validated names, skips ones without a candidate; LibreOffice → `libreoffice-l10n-ro`; `libreoffice-help-ro` does not exist on noble); `hyphen-ro`, `mythes-ro`, `deja-dup` added to `packages.list` (+8 MB), Déjà Dup renamed **Murături** (GenericName „Copii de rezervă") with a pickle-jar icon for `org.gnome.DejaDup`. Test: `tests/store-extras-test.py`.
* New defaults in `90_ciorba.gschema.override` (checked with `glib-compile-schemas --strict` against the real schemas): `tap-to-click`, `show-battery-percentage`, `clock-show-weekday`, night light on + automatic schedule. Six more `WISDOM` one-liners.
* Version strings bumped to 0.4 / „Cimbru" everywhere (checklist above); workflows also run on `pull_request` into the dev branch (for PRs from model branches).
* Wallpapers: the owner's AI-upscaled versions (originals 8000×4500, WEBP, sent in chat) are now committed at FULL resolution, byte for byte, as `assets/wallpaper-{dark,light}.webp` (owner's request; 4.5 MB each, the same pixels as PNG would be ~30 MB each; `generate.py` still renders 3840×2160 JPEGs for the desktop, so the ISO is unchanged in size). `artwork/generate.py` outputs, GRUB background and borders looked at: fine.

**Final bug round before 0.3 (two review agents + me, all STATIC checks only, nothing ran on a booted image):**
* Calamares `shellprocess_cleanup` purged the nonexistent `lupin-casper`, so apt aborted and installed systems kept calamares + casper; now `apt-get purge -y calamares casper` (no `--autoremove` on purpose, untested mass removal). **Never ran: watch the first real install.**
* `welcome.conf` now has `internet` in `check:` (not `required:`); without it Calamares never sets `hasInternet` and `ciorbaapps` skipped every app/driver choice.
* Store: featured-card buttons did not sync after install, parallel installs fought over the dpkg lock (tasks are queued now), curated catalog ignored CPU arch (`arches` added), removed the stale `cups` entry, "Am eliminat X." wording, `store-helper` refuses names ending in `-` and uses `--force-confdef/--force-confold`; `rename-apps.py` deletes dead renamed launchers.
* Apps now carry the tomato accent in `ciorba-ui.css` themselves (it used to come only from `/etc/skel/.config/gtk-4.0/gtk.css`, so older profiles saw a blue Store).
* Ubuntu logo: dock "show apps" button was already overridden (`view-app-grid-ubuntu-symbolic`, the name is `view-app-grid-<session mode>-symbolic`, mode = `ubuntu`); added symbolic bowls for `start-here-symbolic`, `distributor-logo-symbolic`, `ubuntu-logo-icon-symbolic` in the Ciorba theme. The user reported "the Ubuntu logo in the tab switch menu for app picking" and I could NOT find where Alt+Tab would show it; if it still shows in 0.3, get a screenshot.
* `release.sh`: strips `Co-Authored-By`/`Claude-Session`/`Signed-off-by` trailers from release notes, counts bare git tags, re-checks for a concurrent release. `boot-test.py` no longer fails on "Dependency failed"/"Failed to mount" alone. Extension: gauge timer stopped on actor `destroy`, app launches use `global.create_app_launch_context`.
* README rewritten with real screenshots in `docs/img/` (CI boot screenshots of the UEFI run for 0.3, the Store/Bun venit rendered under xvfb with a stub `flatpak`, the icon sheet from `artwork/appicons.py sheet`, wallpapers) and the user's tagline „Îți face atât de poftă, încât te oprești din muncă.”. Re-take them when the look changes.
* Found, NOT fixed: per-user Flatpaks show as installed but the helper only removes `--system` ones; gauge "meaning" menu line is not wrapped; a `deploy` push touching only `*.md`/`tests/**` triggers nothing (paths-ignore, on purpose: the user only pushes to `deploy` with real changes).
* **After 0.3 (dev branch only, NOT on `deploy`, i.e. goes out with the next release):** (1) the Store can no longer remove system packages: `store-helper apt-remove` simulates the removal and refuses (exit 3, "Refuz să elimin ... face parte din sistem.") when anything Essential / Priority required|important / matching `PROTECTED_APT` (gdm3, gnome-shell, linux-*, systemd*, network-manager, nautilus, kitty, ...) would go too, or more than 40 packages; the GUI shows such apps as "Instalat ✓" but locked (`apt_protected()` in `ciorba-store`). The pattern lives in BOTH files and `tests/store-protected-test.py` checks they match. (2) workflows: a `deploy` push now gets its own concurrency group per commit (`build-iso-<sha>`), because GitHub keeps only ONE pending run per group and would drop the middle of rapid pushes; other branches still cancel older runs. Parallel deploy builds are safe with `release.sh` (it retries with the next tag), but tag numbers follow finishing order, not commit order.

**LICENSE (user decision, 2026-12-18; updated 2026-12-20): PolyForm Strict License 1.0.0**, verbatim in `LICENSE` (source-available: personal/non-commercial use and copying only; no distributing, no changes), except the GNOME Shell extensions (`bors-shell@ciorba.os`, `tarhon-lock@ciorba.os`), which are **`GPL-2.0-or-later`** (with `LICENSE` in each extension directory). `NOTICE.md` lists what PolyForm does NOT cover (Ubuntu/GNOME/Calamares/Yaru/Flathub apps keep their licenses; the supplied wallpapers/logos/photo/avatar are confirmed owner-created AI-generated assets, 2026-12-20). Source files carry `SPDX-License-Identifier: PolyForm-Strict-1.0.0` (or `GPL-2.0-or-later` in the GNOME Shell extensions); new files should too. `build/stages/40-customize.sh` installs LICENSE + NOTICE.md into `/usr/share/doc/ciorbaos/`; the Store's About dialog points there.

**0.3 "Zarzavat" (chosen by me as default, the user has not picked a codename; change = the version bump checklist below), released as v0.3.0 from `deploy`:** (1) Ciorba Store browses all of Flathub with real logos (details in the Store paragraph below); (2) out-of-the-box: ffmpegthumbnailer, cups + printer drivers (gutenprint, brlaser, hplip, cups-pdf), sane-airscan, avahi, bluetooth extras, alsa-ucm-conf, VirtualBox guest tools (amd64 only), VMware shared folders mount (`mnt-hgfs.mount`), unattended security updates (`52ciorba-unattended`), an update counter (`update-check` timer -> `/var/lib/ciorba/updates-count`) and a Romanian "actualizări gata de gătit" notification in the Bors extension (`update-logic.js`), "Drivere" launcher (Additional Drivers, drawn icon `jockey`) and an opt-in installer item `drivers` that runs `ubuntu-drivers install`; (3) the old `systemctl mask apt-daily*` in setup.sh was REMOVED (it would have disabled all automatic updates on installed systems; the live session is silenced with `ConditionKernelCommandLine=!boot=casper` drop-ins instead). Everything is statically checked only (node/python/shell tests, apt simulation on amd64 + arm64, desktop-file-validate, systemd-analyze verify); nothing ran on a booted image yet. Check the next CI run.

**Releases (user decision, 2026-12-18):** done by workflows only. Every push to branch `deploy` builds, boot-tests and publishes a GitHub release named after the commit message (title = subject, description = body) with tags `v<minor>.N` (`v0.2.0`, `v0.2.1`, ...). Logic: `build/ci/release.sh`, shared by `build-iso.yml` (amd64) and `build-iso-arm64.yml`; whichever finishes first creates the release, the other attaches. The Claude session type cannot create releases itself (HTTP 403) and must not work around that.
**Version bump checklist** (0.5 "Sare" is the current development version; the owner delegated that name: "a funny ingredient that fixes the taste"): `build/config.env` (`OS_VERSION`, `OS_CODENAME`, `ISO_LABEL`), `overlay/usr/share/calamares/branding/ciorba/branding.desc`, `VERSION` in `overlay/usr/bin/{ciorba-store,ciorba-welcome,ciorbafetch}` (+ `USER_AGENT` in ciorba-store) and the label in ciorba-welcome, README status line. Codenames: soups up to 0.3 (0.1 Zeamă, 0.2 Perișoare, 0.3 Zarzavat), **ingredients from 0.4 on** (user decision 2026-12-18: 0.4 **Cimbru**, 0.5 **Sare**; the other four options offered were Leuștean, Pătrunjel, Mărar, Tarhon). The owner always picks the name: offer five, then use their choice.

**State of CI (2026-12-18, commit 1c2365f, pushed to both the dev branch and `deploy`):** amd64: build OK, BIOS + UEFI + Secure Boot boot tests all PASS, release published. arm64 (`build-iso-arm64.yml`): build OK on the `ubuntu-24.04-arm` runner, QEMU UEFI boot test PASS, release job OK. First release **v0.2.0 "CiorbaOS 0.2 „Perișoare”"** carries `ciorbaos-0.2.0-amd64.iso` and `ciorbaos-0.2.0-arm64.iso` (+ .sha256/.manifest). Boot screenshots show the Bors desktop, the new "Instalează CiorbaOS" tile icon and version text 0.2 „Perișoare”. One thing to watch: the very last boot-test screenshot (taken right when GDM starts + 25 s) catches the Bun venit window half transparent; earlier screenshots in the same run show it opaque, so it is probably the 350 ms fade-in meeting a busy boot, but re-check if it keeps showing up. The off-centre Plymouth logo on VMware cannot be seen in QEMU; only the user's VMware VM can confirm the fix.

**Done after that run (committed locally/pushed, all UNVERIFIED by CI until the next run):**
* One terminal only: kitty named **Oala** (GNOME Terminal removed from `packages.list`; `org.gnome.desktop.default-applications.terminal`=kitty; Nautilus right-click "Deschide în Oala" via `overlay/usr/share/nautilus-python/extensions/ciorba-oala.py`, needs `python3-nautilus`; `00-ciorba` dconf file is now just comments).
* Icon set: `artwork/appicons.py` draws 14 stock-app icons (Nautilus, kitty, TextEditor, Settings, SystemMonitor, Epiphany, Calculator, Evince, eog, DiskUtility, FileRoller, Totem, tweaks, Logs; names verified from the real .desktop files) into the `Ciorba` icon theme by real icon name, plus the same tile style for Store/Welcome/installer. Contact sheet looked at; never seen in the real shell.
* Installer app choices (Calamares): two steps after "users": `packagechooser@presets` (one preset: minim, birou, creativ, dezvoltator, jocuri, complet) and `packagechooser@apps` (any extra apps). Both use method `legacy` (they only store ids in global storage). Our own job `ciorbaapps` (`overlay/usr/lib/ciorba/calamares-modules/ciorbaapps/`, listed in `modules-search`) installs the packages in the target with apt, *non-fatally* (the stock `packages` module would abort the whole install after partitioning): it swaps in the live DNS servers for the chroot, tries one transaction then package by package, and writes failures to `/var/lib/ciorba/apps-not-installed`; Bun venit shows a banner to retry from Ciorba Store. Needs internet; `hasInternet` comes from the welcome module check. `tests/calamares-apps-test.py` passes (ids match, 33 packages resolve on noble, fake-libcalamares logic test). **Never run inside real Calamares**: global-storage key names (`packagechooser_<instance id>`) and the Python job API usage were read from upstream v3.3.5 source, not run.

* **arm64 workflow written, UNTESTED on GitHub.** `build/*` takes `ARCH=amd64|arm64` (default amd64; `config.env` picks the ports mirror for arm64, `setup.sh` writes ports.ubuntu.com final apt sources, `packages.list` = common + `packages-$ARCH.list`, `10-deps.sh` refuses a host of another arch, `50-squashfs.sh` drops `-Xbcj x86` on arm64, `60-iso.sh` builds a UEFI-only hybrid ISO with `shimaa64`/`grubaa64` and `@SERIAL_CONSOLE@` in `grub.cfg` = `ttyAMA0,115200`). Workflow `build-iso-arm64.yml` runs on `ubuntu-24.04-arm`, same triggers/release logic (`build/ci/release.sh`, own concurrency group), boot test `--mode uefi-arm64` is `continue-on-error`. Checked locally on the x86 dev box: package lists simulated for arm64 on ports.ubuntu.com, shim/grub/AAVMF file paths read out of the real arm64 debs, the arm64 xorriso command on a dummy tree (El Torito UEFI entry + GPT ESP), and a mini ISO with the real arm64 shim+GRUB booted in `qemu-system-aarch64` (TCG) through `boot-test.py`'s own command builder: GRUB menu appeared, `grub_menu_visible` fired, `sendkey` moved the selection. NOT checked: debootstrap/chroot on arm64, kernel/initrd boot, the desktop on arm64 (virtio-gpu), Calamares install on arm64, Secure Boot on arm64, disk space on the arm runner. amd64 packaging is unchanged (same package set, same xorriso command).

**0.3 "works out of the box" (2026-12-18, subagent; checked with apt simulations on amd64+arm64, node/python tests, systemd-analyze; NOTHING run on a real image):** codecs were already there (gst good/bad/ugly/libav; added `ffmpegthumbnailer`; deliberately NOT `ubuntu-restricted-extras` = its Recommends pull the EULA font installer, and not `libavcodec-extra`); `software-properties-gtk` + launcher renamed **Drivere** (`rename-apps.py`, Bun venit row); installer option `drivers` (`packagechooser_apps.conf`, `ciorbaapps.conf` entry with `command: ubuntu-drivers install --no-oem`, `marker: drivere` -> line `drivere` in `/var/lib/ciorba/apps-not-installed`, Bun venit shows a separate banner; the Store must ignore that non-package line); CUPS + gutenprint/hplip/brlaser/cups-pdf, sane-airscan, avahi, bluez-obexd/sendto, `alsa-ucm-conf`; VM tools were already listed, added `virtualbox-guest-*` (amd64 only) and a `mnt-hgfs.mount` for VMware shared folders (`/mnt/hgfs`, only inside VMware, uid 1000); unattended-upgrades for noble-security only (`apt.conf.d/52ciorba-unattended`, never reboots); the old `systemctl mask apt-daily*.timer` in `setup.sh` is GONE (it would have disabled updates on every install) and replaced by `ConditionKernelCommandLine=!boot=casper` drop-ins; `ciorba-update-check.{service,timer}` + `/usr/lib/ciorba/update-check` write `/var/lib/ciorba/updates-count`; Bors extension notifies once per 24 h (`update-logic.js`, `tests/update-logic.test.mjs`). Doubts: `ubuntu-drivers` inside the Calamares chroot (needs the bound /sys,/proc,/dev,/run/udev; Secure Boot relies on Canonical-signed prebuilt `linux-modules-nvidia-*`), Wi-Fi chips that do not work in the live session cannot download their own driver (needs cable/USB tethering), the notification API was read from the real 46.0 shell JS but never loaded in a shell.

**Subagent work that landed in this session:** (1) Plymouth logo off-centre on the user's VMware VM: investigation + fix in `overlay/usr/share/plymouth/themes/ciorba/` and the Plymouth part of `artwork/generate.py`; (2) arm64 ISO as a separate workflow `.github/workflows/build-iso-arm64.yml` (ARCH-parametrized build scripts, `build/packages-{amd64,arm64}.list`, UEFI-only ISO, boot-test mode `uefi-arm64`): **written (see the arm64 bullet below)**. Both are untested until CI runs; arm64 in particular has never been built.

**Goal:** first fully usable CiorbaOS release: Ubuntu 24.04 base, "Bors Desktop" (GNOME), Ciorba theme,
Ciorba Store, Calamares installer, release ISO built **only by GitHub Actions** (the user asked for this;
never build the ISO by hand in the dev container).

### Done (and how it was checked)
| Piece | Status |
|---|---|
| `build/` pipeline, `packages.list`, `iso/grub.cfg` (Romanian entries, `locale=ro_RO.UTF-8`) | written; `bash -n` OK; every package name verified on Noble, full `--no-install-recommends` install simulated |
| `.github/workflows/build-iso.yml` + `build/ci/boot-test.py` | written; actionlint clean; boot-test helpers unit-checked (PPM/PNG/menu detection). **Never run on GitHub.** |
| Artwork (`artwork/generate.py`, `prepare_assets.py`) | supplied logo/wallpapers/photo/avatar imported; outputs looked at (icons, badges, GRUB bg, slides, welcome art); steam banding in slides fixed |
| Default avatar | `assets/avatar.png` -> `overlay/etc/skel/.face` + `/usr/share/pixmaps/faces/ciorba-bowl.png` (disc cut out, transparent). Only affects NEW users |
| Ciorba Store | runs under xvfb: Explore, search (real apt cache), Installed, Updates verified by screenshot. Install/remove through pkexec **not exercised** |
| Bun venit (`ciorba-welcome`) | runs under xvfb in live and installed mode; look picker works against real schemas |
| Calamares config | `settings.conf`, all module confs, branding + QML slideshow. YAML parses; `grubcfg`/`bootloader` validated against the package's JSON schemas. **No install ever run** |
| gsettings override | compiled `--strict` against real schemas incl. the dash-to-dock one |
| Bors extension | `node --check` OK; gauge logic unit-tested (`tests/`). **Never loaded in a real GNOME Shell** |
| Animations | slow-down 0.8 + CSS 150 ms transitions + dock timings + Plymouth fade/breathing + Store/Welcome transitions (all in place, none seen running) |
| Romanian GUI | see section 2 "Language" |

### Seen in the CI boot screenshots (fixes pushed after run 2, unverified until the next run)
* Session started in the Activities overview and the Bun venit window froze half transparent -> extension hides the startup overview; Welcome forces opacity 1 after 700 ms.
* "Too hot" popup at login (boot is busy) -> 3 min warm-up before any notification.
* Dock apps button showed the Ubuntu logo (`view-app-grid-ubuntu-symbolic`) -> overridden in the Ciorba icon theme with the bowl.
* boot-test.py menu detection now looks for a long straight light-red run (GRUB highlight), not just red pixels.

### Next steps, in order
0. Look at the first CI run that contains the Oala/icon/installer-apps changes (and the arm64 workflow once it exists). Things most likely to break: package list for arm64, `python3-nautilus`, kitty needing OpenGL in VMs (software GL usually works), Calamares loading the `ciorbaapps` module from the extra search path, the VMware Plymouth centring fix.
1. **Every push to the dev branch builds** (dispatch returns 404 until the workflow is on `main`; the `push` trigger is a temporary workaround). Read the run, fix the first failure. Artifacts: `ciorbaos-iso`, `boot-*`.
2. Read the boot-test screenshots/serial logs (artifacts `boot-bios`, `boot-uefi`, `boot-uefi-secureboot`). Trust them over assumptions. Check the Bors session actually starts, the shell extension loads (gauge in the top bar), the Plymouth theme shows.
3. Try the installer path in a VM by hand if possible (the user can); CI does not install.
4. ~~Verify the 18 Flathub ids in the store catalog~~ done 2026-12-18 against `GET /api/v2/appstream` (one was wrong: `org.mozilla.Thunderbird` -> `org.mozilla.thunderbird`, fixed).
4b. **Ciorba Store shows all of Flathub (2026-12-18, subagent work, uses the live API, never run on a real image):** `ciorba-store` browses `collection/popular` and `collection/category/<id>` (30 per page, "Arată mai multe", 11 category chips incl. Educație/Știință/Sănătate which are Flathub-only), merges Flathub `POST /search` with the curated catalog and apt (debounce 350 ms, filtered by `platform.machine()` against `arches`), real logos downloaded to `~/.cache/ciorba-store/icons/` (6-thread pool, dedup, letter avatar until loaded), API answers cached 1 h in `~/.cache/ciorba-store/api/` (stale answer used when offline), detail dialog per app, Installed page lists any installed Flatpak. Verified: `tests/store-flathub-test.py` (pure parts) and screenshots under xvfb with the real network (Explore shelf, category + 2 pages, search, detail, offline via `CIORBA_FLATHUB_API=http://127.0.0.1:9/api/v2`, installed with a fake `flatpak`). NOT verified: install/remove through pkexec/flatpak, arm64, the flathub remote on a real image (`store-helper` adds it lazily on first install, so the first Flatpak install needs internet), API shape changes (documented at https://flathub.org/api/v2/openapi.json).
5. Nice to have: gettext if a second language is ever wanted. (README is English on purpose; LICENSE is chosen: PolyForm Strict.)
6. Releases/PRs only when the user asks.

### Unverified (only CI or real hardware can prove it)
Everything at build/boot/install time: debootstrap and chroot steps, squashfs/xorriso, GRUB BIOS + UEFI + Secure Boot, casper, GDM autologin, Bors session start, extension load, `slow_down_factor` effect, Plymouth, Calamares end to end (unpackfs from `/cdrom`, bootloader, cleanup script), the installed system's first boot, Flathub ids.

### Decisions the user should know about
* Third wallpaper "Borș Verde" **dropped** (two supplied photo wallpapers only); the green scene survives only as installer slide 3.
* The supplied 512×512 logo upload remains at `assets/logo-original.jpg`. The current `assets/logo.svg` is a vector design.
* Wallpapers (since 0.4) are the owner's real upscaled sources, stored at 3840x2160.

## 2. UI style guide (CiorbaOS look & feel)

**Idea:** a warm bowl of Romanian soup. Folk-embroidery rhombi, tomato red, sour-cream white, parsley green. Friendly, a bit silly, never unusable. Polished: consistent radii, spacing and motion everywhere.

**Palette** (constants at the top of `artwork/generate.py`; keep CSS/QML in sync)

| Name | Hex | Use |
|---|---|---|
| Tomato (accent) | `#E2552B` | accent, buttons, selection, links |
| Paprika | `#B8321E` | pressed/hover accent, hero gradient end |
| Broth | `#2B1810` | dark backgrounds, top bar |
| Broth 2 | `#4A2418` | dark cards/sidebars |
| Smântână (sour cream) | `#FFF4DE` | light backgrounds, text on dark |
| Parsley | `#5B9A3C` | success, "installed", Flathub badge |
| Lemon | `#F2C14E` | highlights |
| Carrot | `#F08A24` | secondary highlight |

**Default look:** dark ("Ciorbă caldă": `Ciorba-dark`, `color-scheme=prefer-dark`, dark wallpaper). Light variant "Smântână" (`Ciorba`, light wallpaper). Use 5–6 px corners on controls, 8 px on cards and menus, and 10–12 px on larger surfaces. Keep surfaces warm and use color sparingly for emphasis.

**Names** (keep jokes consistent; the real function must stay findable via GenericName/Keywords)

| Thing | CiorbaOS name | | Thing | CiorbaOS name |
|---|---|---|---|---|
| OS | CiorbaOS (releases: soups 0.1 "Zeamă", 0.2 "Perișoare", 0.3 "Zarzavat"; ingredients from 0.4 "Cimbru"; v2.0.0 reuses "Perișoare" by owner choice) | | Disks | Frigider |
| Desktop | **Bors Desktop** (session `bors`) | | Archive manager | Borcan |
| Light desktop (v2 edition for weak PCs) | **Polonic Desktop** (XFCE-based; never write "XFCE" in the UI; polonic = ladle, fits the „guvernul ciorbei” theme) | | | |
| App store | **Ciorba Store** (`os.ciorba.Store`) | | Videos | Televizorul |
| First-run app | **Bun venit** (`os.ciorba.Welcome`, binary `ciorba-welcome`) | | Tweaks | Mirodenii |
| Installer | **Instalează CiorbaOS** (`ciorba-installer`) | | Logs | Caiet de Bucătărie |
| Files | Cămara | | Calculator | Abac |
| Terminal | **Oala** (kitty on Bors, xfce4-terminal on Polonic; shows images) | | Doc viewer | Rețetar |
| Text editor | Lingura | | Image viewer | Vitrina |
| Settings (GNOME on Bors, XFCE settings on Polonic) | **Condimente** (generic name „Setări de sistem”) | | Web browser | Gustă (Epiphany) |
| System monitor | Cuptor | | Quick settings (our own) | **Gusturi** (`os.ciorba.Gusturi`, `ciorba-gusturi`) |
| Help (yelp) | Bunica | | Shell extensions | Ingrediente |
| Software & Updates | Piața | | Language Support | Limba (icon `ciorba-limba`) |
| Advanced network (nm-connection-editor) | Robinetul (icon `ciorba-robinet`) | | Characters | Supă cu litere |
| Fonts | Tăiței | | htop | Termometrul |
| System updater | **Actualizator** (`os.ciorba.Upgrade`; short so the grid does not cut it) | | | |
| Grid folder: system tools | Sertarul cu unelte | | Grid folder: settings-type tools | Raftul cu arome |

New renames go in `overlay/usr/lib/ciorba/rename-apps.py`, never by editing system files.

Polonic Desktop names (`POLONIC` in `rename-apps.py`; they show only when Polonic is installed, and the Bors names above keep
their own launchers): Cămara (thunar), Oala (xfce4-terminal), Lingura (mousepad), Vitrina (ristretto), Cuptor (xfce4-taskmanager),
Abac (galculator), Televizorul (mpv), Condimente (xfce-settings-manager), Poză la oală (screenshooter), Tava (clipman),
Volum (pavucontrol), Bluetooth (blueman-manager), Protector de ecran (screensaver preferences). Settings are Condimente on both
desktops, with the generic name „Setări de sistem”.

**Language (user decision, 2026-12-18): everything a normal user sees is Romanian**: our own apps, installer slideshow, GRUB entries, polkit prompts, desktop-file texts, panel menu, notifications, store catalog descriptions of apt apps. Strings are written in Romanian directly (no gettext yet). Exceptions, on purpose: terminal output/logs/helper command echo (`ciorbafetch`, `store-helper` `$` lines), **Flathub app descriptions in the catalog stay English**, brand names (CiorbaOS, Ciorba Store, Bors Desktop), and repo docs (README/AGENTS are English). The system locale is `ro_RO.UTF-8` (build/chroot/setup.sh + `locale=` on every GRUB live entry), so stock GNOME apps follow via `language-pack-gnome-ro`. Use correct diacritics (comma-below ș ț, never cedilla ş ţ) and Romanian plural rules (see `update_count_title` in `ciorba-store`).

**Tone:** Romanian food puns, short and warm; the joke lives in titles, subtitles, empty states and loading lines ("Se încălzește ciorba…", "Nu am găsit nimic în oală"). The line that tells the user what to do or what is happening stays plain. Never joke in errors that need action or around anything destructive (partitioning, removing apps; the remove dialog is deliberately serious).

**The computer is a pot of soup** (user idea): the Bors extension's panel gauge turns CPU load/temperature into a "ciorba temperature". Messages (kept verbatim from the user): hot "Ciorba e prea fierbinte, răcește-o acum!", idle "Ciorba a devenit gheață, bravo boss.", comfortable "Ciorba este perfectă." plus a plain-Romanian line below ("Procesor foarte încărcat…"). Logic lives in `gauge-logic.js` (pure, unit-tested); hysteresis avoids flicker; a "too hot" notification fires at most once per 10 min. Extend the metaphor the same way: a joke headline plus a plain explanation.

**Motion:** fast and soft. 150 ms for hover/colour transitions, 250–400 ms for reveals and fades, ease-out. Must stay snappy in VMs and on weak GPUs; never block input on an animation; respect `enable-animations`.
What is actually set (and the honest limits): shell animation speed via `St.Settings.slow_down_factor` = 0.8 in the Bors extension (restored on disable; shell JS drives windows/overview/menus); `transition-duration: 150ms` in the extension stylesheet; dash-to-dock `animation-time=0.18`, `show-delay=0.10`, `hide-delay=0.10` (Ubuntu hard-codes the dock *startup* animation); Plymouth ~0.6 s fade-in then a slow logo "breathing"; Store/Welcome use Gtk.Stack/Revealer/Adw.TimedAnimation (250-350 ms), which respect the system animation setting. There are no per-effect compositor knobs, so do not promise custom window-open animations.

**Theming rules**
- GTK3/Shell: `Ciorba`/`Ciorba-dark` are build-time copies of Yaru-red/-dark with `overlay/usr/share/ciorba/gtk-extra-*.css` appended (Yaru's CSS lives in a gresource and cannot be `@import`ed).
- libadwaita/GTK4 apps ignore theme names → accent and dark surface colours come from `@define-color` in `/etc/skel/.config/gtk-4.0/gtk.css` and `gtk-dark.css`.
- Our own apps: GTK4 + libadwaita (`Adw.Application`, `Adw.ToolbarView`, `Adw.StatusPage`, `Adw.AlertDialog`, `Adw.AboutDialog`), shared look in `overlay/usr/share/ciorba/ciorba-ui.css`. Don't hand-roll what Adw already has.
- Oala (kitty) uses the broth/tomato palette from `overlay/etc/xdg/kitty/kitty.conf`. GNOME Terminal is not installed; "Deschide în Oala" in Cămara comes from `overlay/usr/share/nautilus-python/extensions/ciorba-oala.py`.

### Voice, mottos and microcopy (catalogue: reuse these, extend in the same spirit)

**The owner's tagline** (use it in README/marketing, it is the promise of the whole OS): „**Îți face atât de poftă, încât te oprești din muncă.**" (it makes you so hungry that you stop working).

**Voice.** Romanian, warm, short, kitchen-flavoured. Titles, subtitles, empty states and loading lines may joke; the line that says what to do or what is happening is plain Romanian. Pun on the *name*, never on the *failure*. Imperative for buttons ("Instalează", "Elimină", "Păstrează"), no exclamation marks except celebrations ("e pe masă!").

| Where | Joke line | Plain line / action |
|---|---|---|
| Store introduction | „Aplicații pentru CiorbaOS” | „Descoperă și instalează aplicații din Ubuntu și Flathub.” |
| Store shelf | „Meniul zilei” | category chips (Toate, Internet, Birou, Grafică, Audio și video, Jocuri, Dezvoltare, Sistem, Utilitare, Educație, Știință, Sănătate), „Arată mai multe” |
| Store states | „Se încălzește ciorba…" (loading), „Nu am găsit nimic în oală" (no results), „Cămara e goală" (apt lists empty) | button: „Instalează" → „Se lucrează…" → „Instalat ✓"; toast „{App} e pe masă!" / „Am eliminat {App}."; failure: „Nu a mers pentru {App}." + „Detalii" |
| Welcome | „Bun venit în CiorbaOS", „Alege-ți zeama", „Începe de aici" („Aplicațiile de bază, cu nume de bucătărie.") | „Gata de instalare?" + „Instalează CiorbaOS" / „Continuă să o încerc" |
| Installer slides | „Bors Desktop: Un desktop cald și rapid, construit pe GNOME. Proaspăt din oală." / „Ciorba Store: … Fără snap-uri, cu extra smântână." | „Aproape gata: Se copiază fișierele și se configurează sistemul. Poate dura câteva minute." |
| Installer app step | presets „Ciorbă simplă / de birou / creativă / de programator / de gamer / cu de toate" | each lists what is inside, in plain words |
| GRUB | „Încearcă sau instalează CiorbaOS (sesiune live)" | „grafică sigură (nomodeset)", „pornire detaliată + consolă serială (pentru depanare)", „Verifică discul pentru erori", „Setări firmware UEFI" |
| Updates | „Sunt actualizări gata de gătit" | count + „Deschide Ciorba Store" |
| Panel gauge | „Ciorbă Fierbinte / Rece / Perfectă · NN%" | state meaning line (see "The computer is a pot of soup") |
| Panel menu | „Linguri de înțelepciune": a random one-liner, e.g. „Ciorba bună nu se grăbește.", „Un pic de smântână face orice bug mai suportabil.", „Backup-ul e ca ciorba de a doua zi: mai bun decât crezi.", „Un reboot e un borș proaspăt.", „Sudo e ca ardeiul iute: puțin, și cu grijă." | add new ones to `WISDOM` in `extension.js`, same tone |
| Removal dialog | **deliberately serious**: „Elimini {App}?" / „Aplicația va fi dezinstalată. Documentele tale nu sunt atinse." default response „Păstrează" | only the „Elimină" button is destructive |

**Recurring motifs** (use them, do not invent unrelated jokes): bowl/ciorbă, smântână (sour cream) = polish and extras, borș, oală (pot), cămară (pantry), linguri, condimente (spices = settings/choices), „gata de gătit", „fierbinte/rece/perfectă", folk-embroidery rhombi.

### UX principles and UI patterns

1. **Joke + plain pair** everywhere (headline jokes, the line under it is literal).
2. **Safe defaults, honest limits.** Dark look, Bors as the only session, no snaps, security updates automatic but no automatic reboot, non-fatal installer app step. If a feature cannot do something (e.g. accent colour does not recolour the shell), say so plainly in the UI.
3. **Never block, always show progress.** Long work runs in a queue with a live activity bar; raw helper output is available under „Detalii". One apt/flatpak task at a time (they fight over the dpkg lock).
4. **Destructive = serious and reversible-by-default.** Confirm dialogs default to the safe answer; system packages are locked (`PROTECTED_APT`), never removable from the Store.
5. **Keyboard and contrast.** Everything reachable by keyboard; text on the accent must stay readable (white on tomato; a light accent such as lemon needs dark text).
6. **Respect the system.** `enable-animations`, dark/light preference, locale. Never promise per-effect compositor animations (GNOME has no such knobs).
7. **Don't hand-roll what libadwaita has.** `Adw.ToolbarView`, `Adw.StatusPage` (empty states), `Adw.AlertDialog`, `Adw.AboutDialog`, `Adw.SwitchRow`, `Adw.ActionRow`, toasts for outcomes.

**Shared UI patterns** live in `overlay/usr/share/ciorba/ciorba-ui.css`. Use a warm surface with a narrow accent rule for banners. Cards and category buttons have small corners and clear edges. Keep labels readable and use the accent for selected categories and primary actions. Use the existing letter-avatar fallback while a logo downloads, toasts for results and `Adw.StatusPage` for empty or offline states.

### Themes and the boot-to-desktop look

| Piece | What it is |
|---|---|
| **Ciorbă caldă** (default) | dark: `Ciorba-dark` GTK/shell theme, `color-scheme=prefer-dark`, wallpaper „Ciorbă de Seară" (`wallpaper-dark.webp`), Yaru-red based with `gtk-extra-*.css` appended |
| **Smântână** | light: `Ciorba` theme, wallpaper „Smântână" (`wallpaper-light.webp`); switched in Bun venit („Alege-ți zeama") |
| Accent | tomato `#E2552B` by default; libadwaita apps read it from `~/.config/gtk-4.0/gtk.css` (+ `gtk-dark.css`), our apps also carry it in `ciorba-ui.css`. 0.4 adds user-selectable accents (see §1, "0.4 work") |
| Fonts / cursor / icons | Ubuntu Sans 11, Ubuntu Sans Mono 13, cursor DMZ-White, icon theme `Ciorba` (inherits Yaru-red, Yaru, hicolor) |
| GRUB | the dark wallpaper blurred and dimmed so the Romanian menu text stays readable; light-red highlight bar |
| Plymouth | logo + slow „breathing", ~0.6 s fade-in, ring-of-dots spinner (8 frames), re-centred on every size change (VMware fix) |
| GDM login | logo (256 px) + dark wallpaper, autologin in the live session |
| Installer (Calamares) | branding `ciorba`: tomato stylesheet, welcome art, 3 drawn slides (rhombi border, soup scenes), app presets with drawn icons |
| Oala (kitty) | broth `#1B100C` background, cream `#FFF4DE` text, tomato selection/cursor `#E2552B`, Ubuntu Sans Mono 12, beam cursor, powerline round tabs, no audio bell |
| Motif | folk-embroidery rhombi (red/cream/green) as borders on wallpapers and slides |

### Icon style

Every default app has a hand-drawn tile icon (`artwork/appicons.py`, written into the `Ciorba` icon theme under the app's **real icon name**, so no `.desktop` file is edited). Spec: 512×512 SVG, rounded tile `x32 y28 w448 h448 rx110`, vertical gradient (a different hue per app, warm palette), soft drop shadow, thin white top highlight, glyph in cream `#FFF4DE` with **one** accent colour, same stroke weights everywhere. Jokes in the glyphs (Oala = pot with a prompt, Frigider = fridge, Abac = abacus, Borcan = jar, Murături = pickle jar). Preview the family with `python3 artwork/appicons.py sheet /tmp/sheet.png` and LOOK at it before committing. Panel/symbolic icons are 16×16 monochrome (`#bebebe`), see `symbolic_svg()` in `artwork/generate.py`. Store/Welcome/installer badges nest the logo disc on a tile with a small glyph badge.

## 3. Images: what is supplied vs. drawn from code

**Supplied by the user (source of truth, in `assets/`):**
- `logo-original.jpg`: the unmodified original logo upload. The current mark is an original vector in `logo.svg`.
  Leave out `prepare_assets.py --logo` when importing other images so the vector stays in place.
- `wallpaper-dark.webp` (desktop `picture-uri-dark`, GRUB background, login screen) and `wallpaper-light.webp` (desktop `picture-uri`), full-resolution WEBP files (owner-upscaled since 0.4: 8000×4500 both, ~4.5 MB each); `generate.py` writes 3840×2160 JPEG q90.
- Six accent-matched photo wallpapers (added in 0.6 „Piper”, all full-resolution **8192×4608** WEBP, 23.21 MiB total in `assets/`, raw ISO growth 10.33 MiB as 4K JPEGs + 480×270 previews):
  - `wallpaper-patrunjel-dark.webp` (3.28 MiB → `patrunjel-de-seara.jpg`, „Pătrunjel de Seară”) and `wallpaper-patrunjel-light.webp` (3.64 MiB → `patrunjel-de-zi.jpg`, „Pătrunjel de Zi”)
  - `wallpaper-lamaie-dark.webp` (4.20 MiB → `lamaie-de-seara.jpg`, „Lămâie de Seară”) and `wallpaper-lamaie-light.webp` (4.02 MiB → `lamaie-de-zi.jpg`, „Lămâie de Zi”)
  - `wallpaper-sfecla-dark.webp` (4.11 MiB → `sfecla-de-seara.jpg`, „Sfeclă de Seară”) and `wallpaper-sfecla-light.webp` (3.97 MiB → `sfecla-de-zi.jpg`, „Sfeclă de Zi”)
- `ciorbafetch-source.png` (full photo) → `overlay/usr/share/ciorba/ciorbafetch.png` (600×600 centre crop, 256-colour PNG, ~160 KiB because `ciorbafetch` sends the whole file to the terminal).
- `avatar.png`: the smiling-bowl default profile picture (supplied as a disc on a white 2000x2000 square; cut out with the same circular mask as the logo by `prepare_assets.py --avatar`). Copied to `overlay/etc/skel/.face` and `overlay/usr/share/pixmaps/faces/ciorba-bowl.png`.
- The third generated wallpaper ("Borș Verde") was **dropped**; Piper also renders 4 seasonal Carpathian landscape SVGs (`primavara`, `vara`, `toamna`, `iarna`) from code in `artwork/generate.py`.
- **Per major version (owner decision, 2026-12-22):** every major version gets its own default dark and light wallpaper, themed on its name (v2 „Perișoare”). The owner makes the two images with an AI image generator **without** the folk border; `artwork/prepare_assets.py` adds the border when they are imported. Earlier defaults stay selectable. Status: the v2 pair (`wallpaper-perisoare-dark.webp`, `wallpaper-perisoare-light.webp`) is in `assets/` and on `feature/polonic`.

**Still hand-drawn as SVG from code (until the user says otherwise):** app badges (Store/Welcome/installer; they nest the logo in a viewBox'd `<svg>`), the Plymouth spinner, the 16×16 monochrome panel icon, Calamares welcome art and slides, letter avatars in the Store. Never commit rendered PNGs of these; they are produced by `artwork/generate.py` at build time.

## 4. Guidance for other models working here

1. **Read before you write.** The repo is small: skim `build/`, `overlay/`, `artwork/generate.py`.
2. **Local checks live in `tests/README.md`** (use `/usr/bin/python3.12` for GTK apps in the dev container; `CIORBA_ICON_PATH` must be the directory that *contains* `hicolor/`).
2b. **Do not build the ISO locally.** Builds run in GitHub Actions. Locally you may: `bash -n` / shellcheck scripts, `python3 -I -m py_compile`, run `artwork/generate.py <outdir>` and look at the PNGs, run the GTK apps under `xvfb-run`, validate package names with `apt-cache policy`, compile gsettings with `glib-compile-schemas --strict`.
3. **Never claim something works if only CI can prove it.** Say "untested until CI runs".
4. **Don't fight Ubuntu where it isn't needed.** We keep `ubuntu-session`, Ubuntu's dock/appindicator/tiling extensions and `GNOME_SHELL_SESSION_MODE=ubuntu` (those extensions only load in that mode). Bors is its own *session* (own `gnome-session` name + systemd target + look) on top.
5. **No snaps.** `snapd` and the Firefox snap stub are pinned out (`overlay/etc/apt/preferences.d`). Extra apps come from apt or Flathub via Ciorba Store.
6. **Package list changes:** edit `build/packages.list` (common), `build/packages-<desktop>.list` (`bors` or `polonic`) or `build/packages-<arch>.list` (per arch; a build merges common + its desktop's + its arch's lists), then verify with `apt-cache policy` and `apt-get -s install --no-install-recommends $(grep -vE '^\s*(#|$)' build/packages.list)` on Ubuntu 24.04.
7. **Branding must survive upgrades.** Package-owned files get overwritten; re-apply from `/usr/lib/ciorba/rebrand.sh` / `rename-apps.py` (run after every dpkg operation). Prefer overrides (`/usr/local/share/applications`, gsettings overrides, dconf, extension stylesheets) over editing packaged files. Don't ship overlay files that a package also owns as a conffile (dpkg conffile conflicts); append in `chroot/setup.sh` instead (see `.bashrc`).
8. **Overlay mirrors the rootfs** and is rsynced over `/`; keep exec bits. Hand-placed overlay files must win over generated art.
9. **Calamares runs as root in the live session** (`sudo -E`; casper gives passwordless sudo). Keep module configs minimal; cleanup steps use `|| true`. The Calamares package ships no module `.conf` defaults.
10. **Branches, `main` and `deploy` (owner decision, 2026-12-19).** Always push finished work to `main`, preserving `.github/pages/` and `.github/workflows/static.yml` (so the website and `/apt` feed keep working; ISO workflows ignore `main`, `handoff`, and `apt`). When the owner asks for a release, merge `main` into `deploy` and push `deploy` (never push to `deploy` on your own). Commits: small and imperative. Keep §1 current.
11. **Update §1 before you stop, and keep the `handoff` branch's `HANDOFF.md` current all the time** (rule 8 in §0).

## 5. Map of the repo

```
assets/       supplied brand images (logo, wallpapers, photo, avatar)
artwork/      generate.py (build-time rendering) + prepare_assets.py (one-off import)
build/        host-side pipeline; chroot/setup.sh runs inside the image, then chroot/desktop-<desktop>.sh
  config.env  name, version, codename, mirror, ISO label, DESKTOP (bors|polonic), ISO name
  packages.list (common), packages-bors.list, packages-polonic.list, packages-<arch>.list,
  packages-polonic-<arch>.list, iso/grub.cfg, stages/10..60   (ARCH=amd64|arm64, DESKTOP=bors|polonic)
  updates/      the APT feed: packages.py (which package owns which file, per desktop), repository.sh, refresh-component.sh
overlay/      files copied over / in the image (mirrors the rootfs), incl. all app code:
  usr/bin/{ciorba-store,ciorba-welcome,ciorba-gusturi,ciorba-installer,ciorbafetch}
  usr/lib/ciorba/{store-helper,rebrand.sh,rename-apps.py,live-session.sh,ciorba_look.py}   (ciorba_look.py = look/accent/extension logic shared by Bun venit and Gusturi)
  etc/calamares/{settings.conf,modules/*.conf}  usr/share/calamares/branding/ciorba/ (branding.desc, show.qml, stylesheet.qss)
  etc/xdg/autostart/ (Bun venit, live-session)  etc/skel/.face
  usr/share/ciorba/ (css, themes extras, ciorbafetch.png)   usr/share/ciorba-store/catalog.json
  usr/share/gnome-shell/extensions/bors-shell@ciorba.os/    usr/share/plymouth/themes/ciorba/
  etc/ (apt, dconf, polkit, netplan, skel, xdg/kitty, default/grub.d)
  Polonic Desktop (2.0): usr/share/xsessions/polonic.desktop, etc/xdg/xdg-polonic/ (the session's XFCE defaults),
    etc/X11/Xsession.d/96ciorba-polonic (tells D-Bus about xdg-polonic, GSK_RENDERER=cairo; Polonic only), usr/lib/ciorba/polonic/ (update-notify, touchpad-setup),
    usr/share/glib-2.0/schemas/91_ciorba-polonic.gschema.override, usr/share/lightdm/ (LightDM and its greeter)
  usr/lib/ciorba/ciorba_session.py (Bors or Polonic session and edition, xfconf for Polonic), set-display-manager (login manager),
    calamares-modules/ciorbaapps/ (installer app and desktop job), usr/share/calamares/branding/ciorba/Desktops.js (the installer's desktop page)
.github/workflows/build-iso.yml   build + QEMU boot tests (BIOS/UEFI/Secure Boot) per desktop + opt-in release
.github/workflows/build-iso-arm64.yml   arm64 twin (native arm runner, UEFI only, best-effort QEMU boot test, shares build/ci/release.sh)
.github/workflows/checks.yml      local tests (APT smoke test, every tests/ file); a build and a release wait for it
build/ci/boot-test.py             QEMU smoke test used by the workflows (modes bios, uefi, uefi-secureboot, uefi-arm64)
tests/                            local checks; every test, what it needs and how to run it: tests/README.md
```

Files `build/chroot/setup.sh` expects from overlay or artwork (build fails if missing):
`/usr/lib/ciorba/rebrand.sh`, `/usr/share/glib-2.0/schemas/90_ciorba.gschema.override`,
`/usr/share/ciorba/gtk-extra-3.0.css`, `gtk-extra-4.0.css`, `/etc/skel/.face`, `/usr/share/plymouth/themes/ciorba/ciorba.plymouth`,
`/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/`, `/etc/dconf/db/local.d/`, `/usr/share/icons/Ciorba/index.theme`.

## 6. The owner: standing decisions, do and don't

**Standing decisions (all given by the owner, still in force)**
* Before v1.0, CiorbaOS focuses on theming, polish and small fun features on stock Ubuntu and GNOME. Prefer native
  APIs, installed apps and working upstream defaults. Compatibility comes first. Broader custom OS features are for after v1.0.
* Use Material 3 / Material You as visual direction. Keep Ciorba's warm themes and recognizable motion, with tonal
  accent surfaces and deliberate transitions across UI that CiorbaOS controls.
* ISO only via GitHub Actions workflows; releases only via a push to `deploy` that the owner asks for; the commit message becomes the release title/description (`release.sh` strips `Co-Authored-By`/`Claude-Session`/`Signed-off-by` lines), so write release-style subjects/bodies for those pushes.
* Romanian everywhere a user looks (see §2 Language). Flathub descriptions stay English.
* Preserve supplied wallpapers, the ciorbafetch photo, the avatar and the original logo upload (owner-created AI-generated assets, confirmed 2026-12-20). Render the current vector
  logo and other original artwork through the normal build pipeline.
* License: PolyForm Strict 1.0.0 (source-available, no distribution/changes by others), except the GNOME Shell extensions (`bors-shell@ciorba.os`, `tarhon-lock@ciorba.os`), which are `GPL-2.0-or-later` (updated 2026-12-20). New files get the matching SPDX header.
* No VirtualBox Guest Additions on arm64 (owner decision, 2026-12-20): do not pursue arm64 Guest Additions or shared-clipboard workarounds; leave existing amd64 packages unchanged.
* **v1.0 „Burtă”** shipped as one ISO on Ubuntu + Bors Desktop / GNOME 46 (with Gusturi „Mod ușor” and Store app bundles). Its history stays as written.
* **v2 decisions (owner, 2026-12-20 and 2026-12-22):** v2.0.0 „Perișoare” (the name was used for 0.2 too; the owner chose it knowing that). There is no 1.2 release. v2 ships **two editions as separate ISOs, each for amd64 and arm64**: (a) the current GNOME edition with Bors Desktop; (b) a light edition for old, weak PCs with **Polonic Desktop** (based on XFCE; never call it "XFCE" in the UI). KDE is a later candidate, not part of v2. v2 also includes performance work for all ISOs (zram, earlyoom, a lighter Mod ușor, fewer boot services, a weak-PC suggestion in Bun venit) and an installer option to add extra desktops, which needs internet and must never fail the install. Each major version gets its own dark and light default wallpaper (§3). No deploy until the owner asks.
* **Working method (owner, 2026-12-22):** the main session plans, delegates and reviews. Subagents write the code: Haiku 5.5 for most tasks, Sonnet 5.6 for moderate ones that need thinking, Opus 5.6 for heavy ones. Parallel agents get files that do not overlap.
* Release names (owner decision, 2026-12-22): **only major versions (v2, v3...) get a name**, chosen by the owner. Minor and patch
  releases such as 1.1 have none: keep `OS_CODENAME=""` in `build/config.env`. Earlier names stay in history.
* Keep AGENTS.md up to date constantly and push before usage runs out, for hand-off to other models.
* Other models: each on its own branch + PRs; Claude reviews and merges when the owner says so.
* Chosen product ideas: the computer is a pot of soup (gauge), one terminal named Oala (kitty), no snaps, Store shows all of Flathub, installer app presets, auto security updates, releases for amd64 **and** arm64.

**How to talk to the owner**: short, plain, human; always say *why* something is the way it is; for anything that changes over time (tool UIs, prices, model names, app versions) look up current docs instead of answering from memory and link the sources; don't recite what you know about them, just use it; give options (usually five) when they ask for names/ideas, then go with their pick. The owner has a **slow internet connection**: avoid asking them to download big things, prefer resumable links and small pieces. They test in VMware (and may be on macOS); they cannot click GitHub Actions artifacts easily, so hand over the Releases page or a direct link.

**Do**
* Read §0–§2 and the files you touch before editing; run the checks in `tests/README.md`; look at rendered artwork/screenshots.
* Add a test next to any new pure logic (see `tests/*.test.mjs`, `tests/*.py`).
* Prefer overrides to editing package-owned files; re-apply branding from `rebrand.sh`/`rename-apps.py`.
* Write what you verified AND what you could not in commits/PRs and in §1.
* Offer 5 name options when naming something; keep jokes consistent with the catalogue in §2.

**Don't**
* Don't build the ISO locally; don't push to `deploy`, `main` or the dev branch as a non-Claude model; don't create releases or PRs outside the agreed flow; don't work around a 403 (the Claude session type cannot create releases).
* Don't use cedilla ş ţ; don't leave English strings in the GUI; don't joke in errors/destructive dialogs.
* Don't add snaps, Firefox-snap stubs, or telemetry. Don't commit rendered PNGs of drawn art (they are built).
* Don't publish credentials or the owner's personal details anywhere (commits, release notes, docs).
* Don't claim a feature works from a unit test alone if it needs a booted system.

## 7. Where state lives (there is no database)

CiorbaOS has no database. State is plain files and settings:

| What | Where | Written by / notes |
|---|---|---|
| Pending-updates count | `/var/lib/ciorba/updates-count` | `usr/lib/ciorba/update-check` (timer + after every dpkg run); read by the Bors extension |
| Installer failures | `/var/lib/ciorba/apps-not-installed` | `ciorbaapps` Calamares job: one apt package per line, plus the line `drivere` when the driver step failed and `desktop:<id>` when an extra desktop failed; read by Bun venit; the Store must ignore the non-package lines |
| Edition of this ISO | `/etc/ciorba/edition` (one line, `DESKTOP=polonic`; missing = Bors) | written by the image build (`build/stages/40-customize.sh`); read by `ciorba_session.py`, `store-helper`, the installer job; no package owns it |
| Other desktop, for the installer | `/usr/share/ciorba/desktops/<bors\|polonic>/` (`packages.list` and that edition's session `.deb`) | written by the image build for the edition that is NOT this one; used by `store-helper desktop-install` and the installer, so it works without the APT feed |
| Login manager | `/etc/X11/default-display-manager` and the `display-manager.service` link | `/usr/lib/ciorba/set-display-manager`, run by the image build and by `desktop-install`; LightDM on Polonic, GDM on Bors (and when Bors is added to Polonic) |
| Polonic session settings | `/etc/xdg/xdg-polonic/` (system defaults); the user's XFCE settings in xfconf (`xfconf-query`, normally `~/.config/xfce4/`) | Polonic only. Gusturi writes the theme and wallpaper to both gsettings and xfconf, because XFCE does not read gsettings. The XDG path that makes `xdg-polonic` count is Ubuntu's `Xsession.d` (design assumption, not tested) |
| Own wallpapers and looks | `~/.local/share/ciorba/wallpapers/`, `recipes/` (`.json` looks for Gusturi), `screensavers/` (`.mp4`, Bors only) | the user puts files here; read by `ciorba_look.py` |
| Live-session marker | `/var/lib/ciorba/live` (removed by the post-install cleanup) | live session only |
| Update-notification cooldown | `$XDG_STATE_HOME/ciorba/update-notified` | Bors extension (`update-logic.js`) |
| Store caches | `~/.cache/ciorba-store/api/*.json` (1 h), `~/.cache/ciorba-store/icons/<app-id>.png` | `ciorba-store`; stale API answers are used when offline |
| Store data (static) | `/usr/share/ciorba-store/catalog.json` (curated apps, apt + Flathub ids, `arches`, optional extras) | edit by hand; verify Flathub ids against `https://flathub.org/api/v2/appstream/<id>` |
| Accent / look | `~/.config/gtk-4.0/gtk.css` and `gtk-dark.css` (from `/etc/skel`), gsettings `org.gnome.desktop.interface` `gtk-theme` + `color-scheme` | Bun venit |
| Defaults | `/usr/share/glib-2.0/schemas/90_ciorba.gschema.override` (every section is duplicated for `:ubuntu` by `setup.sh`), dconf `local.d` (now only comments) | build time |
| Extension settings (0.4) | gsettings schema `org.gnome.shell.extensions.bors` (keys in §1 "0.4 work") in the extension's own `schemas/` dir, compiled at build | Bors extension + Bun venit |
| Calamares global storage | `packagechooser_presets`, `packagechooser_apps` (selected ids), `hasInternet` (set only because `welcome.conf` lists `internet` in `check:`) | read by the `ciorbaapps` job; id → package tables live in `etc/calamares/modules/ciorbaapps.conf` |
| Build config | `build/config.env` (name, version, codename, mirror, ISO label), package lists in `build/packages*.list` | version bump checklist in §1 |

## 8. Roadmap, naming, ideas not done yet

**Release naming.** Soups: 0.1 Zeamă, 0.2 Perișoare, 0.3 Zarzavat. Ingredients from 0.4 onward: 0.4 Cimbru,
0.5 Sare and 0.6 Piper. The owner chose **Tarhon** for v0.8. Major v2.0.0 reuses **Perișoare** (owner's choice, 2026-12-22). Unused names include Leuștean, Pătrunjel, Mărar,
Usturoi, Smântână, Ardei, Țelină, Păstârnac and Cartof.

**v2 „Perișoare” (owner decisions, 2026-12-20 and 2026-12-22; IN PROGRESS, see §1 and §6)**
* Two editions as separate ISOs, amd64 and arm64: GNOME + Bors Desktop, and a light edition with Polonic Desktop (XFCE-based) for weak PCs. KDE is a later candidate.
* Performance work for all ISOs, and an installer option to add extra desktops (never fails the install).
* Per-major-version wallpapers (§3). Nothing here is released; no deploy until the owner asks.

**Backlog (not scheduled)**
* The owner tests the 0.4 additions in v0.5: a real install in a VM, the app presets/drivers step, the new panel features, Murături backups, the accent picker. Fix what breaks first.
* A true vector logo (real 4K wallpapers landed in 0.4).
* Light-theme polish for Oala (kitty), GDM/shell recolouring for accents (not possible without per-accent shell themes), more soup events (RAM, temperature spikes), sound theme (bubbling pot), gettext if a second language ever appears.
* CI idea: install the ISO into a virtual disk and boot it (hard to script with Calamares); until then the install path stays hand-tested.
* Known issues: see §1 "Found, NOT fixed" and the Ubuntu-logo note (the owner saw an Ubuntu logo in the app picker; not reproduced in CI frames).
