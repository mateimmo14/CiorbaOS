# AGENTS.md — CiorbaOS

Instructions for any AI model (or human) working in this repo. Read this first.

## 1. Continue here (handoff log)

> **Rule for Claude:** whenever the user says "stop" (or the session ends), rewrite
> this section before stopping: what is done, what is half-done, what to do next,
> and what you verified vs. could NOT verify. Keep it short and honest. Date it.

**Last updated:** 2026-12-18 (mid-session, not yet stopped; nothing is committed yet)

**Goal:** first fully usable CiorbaOS release: Ubuntu 24.04 base, "Bors Desktop"
(GNOME), Ciorba theme, Ciorba Store, Calamares installer, release ISO built **only
by GitHub Actions** (the user asked for this; never build the ISO by hand in the
dev container).

### Done (and how it was checked)
| Piece | Status |
|---|---|
| `build/` pipeline (`build.sh`, `stages/10..60`, `chroot/setup.sh`, `iso/grub.cfg`, `packages.list`) | written; `bash -n` OK. **ISO never built yet.** |
| `packages.list` | every name verified against the Noble archive; full `--no-install-recommends` install simulated (831 pkgs; no snapd / Firefox-snap / cloud-init) |
| gsettings override `90_ciorba.gschema.override` | compiled with `glib-compile-schemas --strict` against real Noble schemas (negative control confirmed the check works) |
| `rename-apps.py` (Files→Cămara, …) | tested on real Nautilus/Terminal .desktop files; idempotent |
| `ciorbafetch` | tested: kitty-protocol stream is valid, chafa and ASCII backends aligned |
| Store catalog | all 38 apt names exist in Noble; 18 Flathub ids are from memory (unverified) |
| `assets/` images + `artwork/prepare_assets.py` | the four supplied images imported (see §3) |
| Overlay: Bors session/target, shell extension, plymouth theme, dconf (Oala palette), kitty.conf, polkit live rule, apt pins, netplan | written, **not booted** |
| `apps/…` | **removed**: app code lives directly in `overlay/` (see §4) |

### Half-done / known gaps (do these first)
1. `artwork/generate.py` was just rewritten to use `assets/logo.svg` + the photo wallpapers (outputs `.jpg`). **Not yet re-run after the rewrite.** Run it, look at the PNGs, fix.
2. `90_ciorba.gschema.override` still points at `…/ciorba-de-seara.png` and `…/smantana.png`; the generator now writes `.jpg`. **Change the URIs to `.jpg`** (also the GDM greeter section).
3. `build/stages/10-deps.sh` needs `python3-pil`. `build/stages/40-customize.sh` currently copies overlay first and art second; switch to **art first, overlay second** so hand-placed overlay files (e.g. `ciorbafetch.png`) can never be overwritten, and assert that `/usr/share/ciorba/ciorbafetch.png` exists afterwards.
4. Ciorba Store (`overlay/usr/bin/ciorba-store`) is written but **never run**. Test under `xvfb-run` (deps are installed in the dev container): `CIORBA_STORE_NO_PKEXEC=1 CIORBA_UI_CSS=overlay/usr/share/ciorba/ciorba-ui.css CIORBA_STORE_CATALOG=overlay/usr/share/ciorba-store/catalog.json CIORBA_ICON_PATH=<art-out>/usr/share/icons/hicolor`.
5. Requested by the user, not started yet: **default avatar** (smiling bowl image → `/etc/skel/.face`, plus `/usr/share/pixmaps/faces/`; cut the disc out of the white square first, like the logo) and **smooth/fresh animations** (dock `animation-time`, `St.Settings.slow_down_factor` + CSS `transition-duration` in the Bors extension, Plymouth fade-in, Adw/Gtk transitions in Store/Welcome). Be honest in the README about what GNOME lets us tune (window open/close animations are mutter's own).
6. Not written yet: **Ciorba Welcome** app (+ autostart, + live-session script that drops an "Install CiorbaOS" icon on the desktop), **`ciorba-installer` launcher + desktop file**, **all Calamares config** (`overlay/etc/calamares/settings.conf` + `modules/*.conf` + branding `branding.desc`, `show.qml`, `stylesheet.qss`; the package ships NO default module confs, so every module used needs an explicit file), **`.github/workflows/build-iso.yml`**, **`README.md`**.
7. After that: commit to `claude/laughing-dirac-r8hv8g`, push, dispatch the workflow, read logs + boot screenshots, fix.

### Unverified (can only be proven by CI or real hardware)
Everything at boot/install time: GRUB entry points (BIOS + UEFI, Secure Boot), casper, GDM autologin, Bors session start, shell extension load, Calamares install end to end, plymouth. Trust CI screenshots over assumptions. Flathub app ids in the catalog.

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
| OS | CiorbaOS (releases are soups: 0.1 "Zeamă") | | Disks | Frigider |
| Desktop | **Bors Desktop** (session `bors`) | | Archive manager | Borcan |
| App store | **Ciorba Store** (`os.ciorba.Store`) | | Videos | Televizorul |
| First-run app | **Ciorba Welcome** (`os.ciorba.Welcome`) | | Tweaks | Mirodenii |
| Installer | **Install CiorbaOS** (`ciorba-installer`) | | Logs | Caiet de Bucătărie |
| Files | Cămara | | Calculator | Abac |
| Terminal | Oala (GNOME Terminal), **Oala Deluxe** (kitty, shows images) | | Doc viewer | Rețetar |
| Text editor | Lingura | | Image viewer | Vitrina |
| Settings | Condimente | | Web browser | Gustă (Epiphany) |
| System monitor | Cuptor | | | |

New renames go in `overlay/usr/lib/ciorba/rename-apps.py`, never by editing system files.

**Tone:** Romanian food puns, short and warm. Labels stay clear English first; the joke goes in a subtitle, empty state or loading line ("Se încălzește ciorba…", "Nu am găsit nimic în oală"). Never joke in errors that need action or around anything destructive (partitioning, deleting).

**Motion:** fast and soft. 150 ms for hover/colour transitions, 250–400 ms for reveals and fades, ease-out. Must stay snappy in VMs and on weak GPUs; never block input on an animation; respect `enable-animations`.

**Theming rules**
- GTK3/Shell: `Ciorba`/`Ciorba-dark` are build-time copies of Yaru-red/-dark with `overlay/usr/share/ciorba/gtk-extra-*.css` appended (Yaru's CSS lives in a gresource and cannot be `@import`ed).
- libadwaita/GTK4 apps ignore theme names → accent and dark surface colours come from `@define-color` in `/etc/skel/.config/gtk-4.0/gtk.css` and `gtk-dark.css`.
- Our own apps: GTK4 + libadwaita (`Adw.Application`, `Adw.ToolbarView`, `Adw.StatusPage`, `Adw.AlertDialog`, `Adw.AboutDialog`), shared look in `overlay/usr/share/ciorba/ciorba-ui.css`. Don't hand-roll what Adw already has.
- Terminals share the broth/tomato palette: `overlay/etc/dconf/db/local.d/00-ciorba` (Oala) and `overlay/etc/xdg/kitty/kitty.conf`.

## 3. Images: what is supplied vs. drawn from code

**Supplied by the user (source of truth, in `assets/`):**
- `logo.svg`: the brand logo. NOTE: the user's file was a 512×512 **JPEG** on white, so `prepare_assets.py` cut the disc out with a circular mask and wrapped the pixels in an SVG. If a true vector arrives, just replace `assets/logo.svg`; `generate.py` nests whatever viewBox it has. `logo-original.jpg` is the untouched upload.
- `wallpaper-dark.png` (desktop `picture-uri-dark`, GRUB background, login screen) and `wallpaper-light.png` (desktop `picture-uri`), 2000×1125 originals; `generate.py` resizes to 3840×2160 JPEG q90. They are upscaled ~1.9×; real 4K sources would be sharper.
- `ciorbafetch-source.png` (full photo) → `overlay/usr/share/ciorba/ciorbafetch.png` (600×600 centre crop, 256-colour PNG, ~160 KiB because `ciorbafetch` sends the whole file to the terminal).
- The smiling-bowl **avatar** (default profile picture) is the next supplied image to import.
- The third generated wallpaper ("Borș Verde") was **dropped**; the two photo wallpapers are the only choices.

**Still hand-drawn as SVG from code (until the user says otherwise):** app badges (Store/Welcome/installer; they nest the logo in a viewBox'd `<svg>`), the Plymouth spinner, the 16×16 monochrome panel icon, Calamares welcome art and slides, letter avatars in the Store. Never commit rendered PNGs of these; they are produced by `artwork/generate.py` at build time.

## 4. Guidance for other models working here

1. **Read before you write.** The repo is small: skim `build/`, `overlay/`, `artwork/generate.py`.
2. **Do not build the ISO locally.** Builds run in GitHub Actions. Locally you may: `bash -n` / shellcheck scripts, `python3 -I -m py_compile`, run `artwork/generate.py <outdir>` and look at the PNGs, run the GTK apps under `xvfb-run`, validate package names with `apt-cache policy`, compile gsettings with `glib-compile-schemas --strict`.
3. **Never claim something works if only CI can prove it.** Say "untested until CI runs".
4. **Don't fight Ubuntu where it isn't needed.** We keep `ubuntu-session`, Ubuntu's dock/appindicator/tiling extensions and `GNOME_SHELL_SESSION_MODE=ubuntu` (those extensions only load in that mode). Bors is its own *session* (own `gnome-session` name + systemd target + look) on top.
5. **No snaps.** `snapd` and the Firefox snap stub are pinned out (`overlay/etc/apt/preferences.d`). Extra apps come from apt or Flathub via Ciorba Store.
6. **Package list changes:** edit `build/packages.list`, then verify with `apt-cache policy` and `apt-get -s install --no-install-recommends $(grep -vE '^\s*(#|$)' build/packages.list)` on Ubuntu 24.04.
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
  packages.list, iso/grub.cfg, stages/10..60
overlay/      files copied over / in the image (mirrors the rootfs), incl. all app code:
  usr/bin/ciorba-store, ciorbafetch         usr/lib/ciorba/{store-helper,rebrand.sh,rename-apps.py}
  usr/share/ciorba/ (css, themes extras, ciorbafetch.png)   usr/share/ciorba-store/catalog.json
  usr/share/gnome-shell/extensions/bors-shell@ciorba.os/    usr/share/plymouth/themes/ciorba/
  etc/ (apt, dconf, polkit, netplan, skel, xdg/kitty, default/grub.d)
.github/workflows/build-iso.yml   (to be written)
```

Files `build/chroot/setup.sh` expects from overlay or artwork (build fails if missing):
`/usr/lib/ciorba/rebrand.sh`, `/usr/share/glib-2.0/schemas/90_ciorba.gschema.override`,
`/usr/share/ciorba/gtk-extra-3.0.css`, `gtk-extra-4.0.css`, `/usr/share/plymouth/themes/ciorba/ciorba.plymouth`,
`/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/`, `/etc/dconf/db/local.d/`, `/usr/share/icons/Ciorba/index.theme`.
