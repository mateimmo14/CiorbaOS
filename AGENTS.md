# AGENTS.md — CiorbaOS

Instructions for any AI model (or human) working in this repo. Read this first.

## 1. Continue here (handoff log)

> **Rule for Claude:** whenever the user says "stop" (or the session ends), rewrite
> this section before stopping: what is done, what is half-done, what to do next,
> and what you verified vs. could NOT verify. Keep it short and honest. Date it.

**Last updated:** 2026-12-18 (end of session). The user asked for this file to be kept current and for everything to be pushed before usage runs out, because the work is handed to another model (Codex) next.
Branches: dev `claude/laughing-dirac-r8hv8g` (PR #1 into `main` is open) and `deploy` (see Releases below). The user is in the Romanian-speaking, hobby-OS mindset: funny names, but a really usable system.

**Releases (user decision, 2026-12-18):** done by workflows only. Every push to branch `deploy` builds, boot-tests and publishes a GitHub release named after the commit message (title = subject, description = body) with tags `v<minor>.N` (`v0.2.0`, `v0.2.1`, ...). Logic: `build/ci/release.sh`, shared by `build-iso.yml` (amd64) and `build-iso-arm64.yml`; whichever finishes first creates the release, the other attaches. The Claude session type cannot create releases itself (HTTP 403) and must not work around that.
**Version bump checklist** (0.2 "Perișoare" is current): `build/config.env` (`OS_VERSION`, `OS_CODENAME`, `ISO_LABEL`), `overlay/usr/share/calamares/branding/ciorba/branding.desc`, `VERSION` in `overlay/usr/bin/{ciorba-store,ciorba-welcome,ciorbafetch}` and the label in ciorba-welcome, README status line. Codenames are soups: 0.1 Zeamă, 0.2 Perișoare (other candidates the user saw: Rădăuțeană, Burtă, Zarzavat, Găluște).

**State of CI (2026-12-18, commit 1c2365f, pushed to both the dev branch and `deploy`):** amd64: build OK, BIOS + UEFI + Secure Boot boot tests all PASS, release published. arm64 (`build-iso-arm64.yml`): build OK on the `ubuntu-24.04-arm` runner, QEMU UEFI boot test PASS, release job OK. First release **v0.2.0 "CiorbaOS 0.2 „Perișoare”"** carries `ciorbaos-0.2.0-amd64.iso` and `ciorbaos-0.2.0-arm64.iso` (+ .sha256/.manifest). Boot screenshots show the Bors desktop, the new "Instalează CiorbaOS" tile icon and version text 0.2 „Perișoare”. One thing to watch: the very last boot-test screenshot (taken right when GDM starts + 25 s) catches the Bun venit window half transparent; earlier screenshots in the same run show it opaque, so it is probably the 350 ms fade-in meeting a busy boot, but re-check if it keeps showing up. The off-centre Plymouth logo on VMware cannot be seen in QEMU; only the user's VMware VM can confirm the fix.

**Done after that run (committed locally/pushed, all UNVERIFIED by CI until the next run):**
* One terminal only: kitty named **Oala** (GNOME Terminal removed from `packages.list`; `org.gnome.desktop.default-applications.terminal`=kitty; Nautilus right-click "Deschide în Oala" via `overlay/usr/share/nautilus-python/extensions/ciorba-oala.py`, needs `python3-nautilus`; `00-ciorba` dconf file is now just comments).
* Icon set: `artwork/appicons.py` draws 14 stock-app icons (Nautilus, kitty, TextEditor, Settings, SystemMonitor, Epiphany, Calculator, Evince, eog, DiskUtility, FileRoller, Totem, tweaks, Logs; names verified from the real .desktop files) into the `Ciorba` icon theme by real icon name, plus the same tile style for Store/Welcome/installer. Contact sheet looked at; never seen in the real shell.
* Installer app choices (Calamares): two steps after "users": `packagechooser@presets` (one preset: minim, birou, creativ, dezvoltator, jocuri, complet) and `packagechooser@apps` (any extra apps). Both use method `legacy` (they only store ids in global storage). Our own job `ciorbaapps` (`overlay/usr/lib/ciorba/calamares-modules/ciorbaapps/`, listed in `modules-search`) installs the packages in the target with apt, *non-fatally* (the stock `packages` module would abort the whole install after partitioning): it swaps in the live DNS servers for the chroot, tries one transaction then package by package, and writes failures to `/var/lib/ciorba/apps-not-installed`; Bun venit shows a banner to retry from Ciorba Store. Needs internet; `hasInternet` comes from the welcome module check. `tests/calamares-apps-test.py` passes (ids match, 33 packages resolve on noble, fake-libcalamares logic test). **Never run inside real Calamares**: global-storage key names (`packagechooser_<instance id>`) and the Python job API usage were read from upstream v3.3.5 source, not run.

* **arm64 workflow written, UNTESTED on GitHub.** `build/*` takes `ARCH=amd64|arm64` (default amd64; `config.env` picks the ports mirror for arm64, `setup.sh` writes ports.ubuntu.com final apt sources, `packages.list` = common + `packages-$ARCH.list`, `10-deps.sh` refuses a host of another arch, `50-squashfs.sh` drops `-Xbcj x86` on arm64, `60-iso.sh` builds a UEFI-only hybrid ISO with `shimaa64`/`grubaa64` and `@SERIAL_CONSOLE@` in `grub.cfg` = `ttyAMA0,115200`). Workflow `build-iso-arm64.yml` runs on `ubuntu-24.04-arm`, same triggers/release logic (`build/ci/release.sh`, own concurrency group), boot test `--mode uefi-arm64` is `continue-on-error`. Checked locally on the x86 dev box: package lists simulated for arm64 on ports.ubuntu.com, shim/grub/AAVMF file paths read out of the real arm64 debs, the arm64 xorriso command on a dummy tree (El Torito UEFI entry + GPT ESP), and a mini ISO with the real arm64 shim+GRUB booted in `qemu-system-aarch64` (TCG) through `boot-test.py`'s own command builder: GRUB menu appeared, `grub_menu_visible` fired, `sendkey` moved the selection. NOT checked: debootstrap/chroot on arm64, kernel/initrd boot, the desktop on arm64 (virtio-gpu), Calamares install on arm64, Secure Boot on arm64, disk space on the arm runner. amd64 packaging is unchanged (same package set, same xorriso command).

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
4. Verify the 18 Flathub ids in the store catalog (written from memory).
5. Nice to have: Romanian README, gettext if a second language is ever wanted, a LICENSE (the user has not chosen one).
6. Releases/PRs only when the user asks.

### Unverified (only CI or real hardware can prove it)
Everything at build/boot/install time: debootstrap and chroot steps, squashfs/xorriso, GRUB BIOS + UEFI + Secure Boot, casper, GDM autologin, Bors session start, extension load, `slow_down_factor` effect, Plymouth, Calamares end to end (unpackfs from `/cdrom`, bootloader, cleanup script), the installed system's first boot, Flathub ids.

### Decisions the user should know about
* Third wallpaper "Borș Verde" **dropped** (two supplied photo wallpapers only); the green scene survives only as installer slide 3.
* The supplied "SVG" logo was really a 512x512 JPEG on white; it is masked and wrapped as `assets/logo.svg`. A true vector would help.
* Wallpapers are upscaled about 1.9x to 3840x2160; real 4K sources would be sharper.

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

**Default look:** dark ("Ciorbă caldă": `Ciorba-dark`, `color-scheme=prefer-dark`, dark wallpaper). Light variant "Smântână" (`Ciorba`, light wallpaper). Rounded corners (10 px controls, 14 px windows, 20–26 px cards/hero), no pure black/white.

**Names** (keep jokes consistent; the real function must stay findable via GenericName/Keywords)

| Thing | CiorbaOS name | | Thing | CiorbaOS name |
|---|---|---|---|---|
| OS | CiorbaOS (releases are soups: 0.1 "Zeamă", 0.2 "Perișoare") | | Disks | Frigider |
| Desktop | **Bors Desktop** (session `bors`) | | Archive manager | Borcan |
| App store | **Ciorba Store** (`os.ciorba.Store`) | | Videos | Televizorul |
| First-run app | **Bun venit** (`os.ciorba.Welcome`, binary `ciorba-welcome`) | | Tweaks | Mirodenii |
| Installer | **Instalează CiorbaOS** (`ciorba-installer`) | | Logs | Caiet de Bucătărie |
| Files | Cămara | | Calculator | Abac |
| Terminal | **Oala** (kitty, the only terminal; shows images) | | Doc viewer | Rețetar |
| Text editor | Lingura | | Image viewer | Vitrina |
| Settings | Condimente | | Web browser | Gustă (Epiphany) |
| System monitor | Cuptor | | | |

New renames go in `overlay/usr/lib/ciorba/rename-apps.py`, never by editing system files.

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

## 3. Images: what is supplied vs. drawn from code

**Supplied by the user (source of truth, in `assets/`):**
- `logo.svg`: the brand logo. NOTE: the user's file was a 512×512 **JPEG** on white, so `prepare_assets.py` cut the disc out with a circular mask and wrapped the pixels in an SVG. If a true vector arrives, just replace `assets/logo.svg`; `generate.py` nests whatever viewBox it has. `logo-original.jpg` is the untouched upload.
- `wallpaper-dark.png` (desktop `picture-uri-dark`, GRUB background, login screen) and `wallpaper-light.png` (desktop `picture-uri`), 2000×1125 originals; `generate.py` resizes to 3840×2160 JPEG q90. They are upscaled ~1.9×; real 4K sources would be sharper.
- `ciorbafetch-source.png` (full photo) → `overlay/usr/share/ciorba/ciorbafetch.png` (600×600 centre crop, 256-colour PNG, ~160 KiB because `ciorbafetch` sends the whole file to the terminal).
- `avatar.png`: the smiling-bowl default profile picture (supplied as a disc on a white 2000x2000 square; cut out with the same circular mask as the logo by `prepare_assets.py --avatar`). Copied to `overlay/etc/skel/.face` and `overlay/usr/share/pixmaps/faces/ciorba-bowl.png`.
- The third generated wallpaper ("Borș Verde") was **dropped**; the two photo wallpapers are the only choices.

**Still hand-drawn as SVG from code (until the user says otherwise):** app badges (Store/Welcome/installer; they nest the logo in a viewBox'd `<svg>`), the Plymouth spinner, the 16×16 monochrome panel icon, Calamares welcome art and slides, letter avatars in the Store. Never commit rendered PNGs of these; they are produced by `artwork/generate.py` at build time.

## 4. Guidance for other models working here

1. **Read before you write.** The repo is small: skim `build/`, `overlay/`, `artwork/generate.py`.
2. **Local checks live in `tests/README.md`** (use `/usr/bin/python3.12` for GTK apps in the dev container; `CIORBA_ICON_PATH` must be the directory that *contains* `hicolor/`).
2b. **Do not build the ISO locally.** Builds run in GitHub Actions. Locally you may: `bash -n` / shellcheck scripts, `python3 -I -m py_compile`, run `artwork/generate.py <outdir>` and look at the PNGs, run the GTK apps under `xvfb-run`, validate package names with `apt-cache policy`, compile gsettings with `glib-compile-schemas --strict`.
3. **Never claim something works if only CI can prove it.** Say "untested until CI runs".
4. **Don't fight Ubuntu where it isn't needed.** We keep `ubuntu-session`, Ubuntu's dock/appindicator/tiling extensions and `GNOME_SHELL_SESSION_MODE=ubuntu` (those extensions only load in that mode). Bors is its own *session* (own `gnome-session` name + systemd target + look) on top.
5. **No snaps.** `snapd` and the Firefox snap stub are pinned out (`overlay/etc/apt/preferences.d`). Extra apps come from apt or Flathub via Ciorba Store.
6. **Package list changes:** edit `build/packages.list` (common) or `build/packages-amd64.list` / `build/packages-arm64.list` (per arch; the amd64 and arm64 builds merge common + their own), then verify with `apt-cache policy` and `apt-get -s install --no-install-recommends $(grep -vE '^\s*(#|$)' build/packages.list)` on Ubuntu 24.04.
7. **Branding must survive upgrades.** Package-owned files get overwritten; re-apply from `/usr/lib/ciorba/rebrand.sh` / `rename-apps.py` (run after every dpkg operation). Prefer overrides (`/usr/local/share/applications`, gsettings overrides, dconf, extension stylesheets) over editing packaged files. Don't ship overlay files that a package also owns as a conffile (dpkg conffile conflicts); append in `chroot/setup.sh` instead (see `.bashrc`).
8. **Overlay mirrors the rootfs** and is rsynced over `/`; keep exec bits. Hand-placed overlay files must win over generated art.
9. **Calamares runs as root in the live session** (`sudo -E`; casper gives passwordless sudo). Keep module configs minimal; cleanup steps use `|| true`. The Calamares package ships no module `.conf` defaults.
10. **Commits:** small, imperative, branch `claude/laughing-dirac-r8hv8g`. No PRs or releases unless the user asks.
11. **Update §1 before you stop.**

## 5. Map of the repo

```
assets/       supplied brand images (logo, wallpapers, photo, avatar)
artwork/      generate.py (build-time rendering) + prepare_assets.py (one-off import)
build/        host-side pipeline; chroot/setup.sh runs inside the image
  config.env  name, version, codename, mirror, ISO label
  packages.list (common), packages-amd64.list, packages-arm64.list, iso/grub.cfg, stages/10..60   (ARCH=amd64|arm64)
overlay/      files copied over / in the image (mirrors the rootfs), incl. all app code:
  usr/bin/{ciorba-store,ciorba-welcome,ciorba-installer,ciorbafetch}
  usr/lib/ciorba/{store-helper,rebrand.sh,rename-apps.py,live-session.sh}
  etc/calamares/{settings.conf,modules/*.conf}  usr/share/calamares/branding/ciorba/ (branding.desc, show.qml, stylesheet.qss)
  etc/xdg/autostart/ (Bun venit, live-session)  etc/skel/.face
  usr/share/ciorba/ (css, themes extras, ciorbafetch.png)   usr/share/ciorba-store/catalog.json
  usr/share/gnome-shell/extensions/bors-shell@ciorba.os/    usr/share/plymouth/themes/ciorba/
  etc/ (apt, dconf, polkit, netplan, skel, xdg/kitty, default/grub.d)
.github/workflows/build-iso.yml   build + QEMU boot tests (BIOS/UEFI/Secure Boot) + opt-in release
.github/workflows/build-iso-arm64.yml   arm64 twin (native arm runner, UEFI only, best-effort QEMU boot test, shares build/ci/release.sh)
build/ci/boot-test.py             QEMU smoke test used by the workflows (modes bios, uefi, uefi-secureboot, uefi-arm64)
tests/                            local checks (gauge unit test, how to run GTK apps headless)
```

Files `build/chroot/setup.sh` expects from overlay or artwork (build fails if missing):
`/usr/lib/ciorba/rebrand.sh`, `/usr/share/glib-2.0/schemas/90_ciorba.gschema.override`,
`/usr/share/ciorba/gtk-extra-3.0.css`, `gtk-extra-4.0.css`, `/etc/skel/.face`, `/usr/share/plymouth/themes/ciorba/ciorba.plymouth`,
`/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/`, `/etc/dconf/db/local.d/`, `/usr/share/icons/Ciorba/index.theme`.
