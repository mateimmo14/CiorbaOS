# CiorbaOS 🍲

A warm bowl of an operating system: **Ubuntu 24.04 LTS** underneath, a custom **GNOME** session on top
(**Bors Desktop**), a tomato-and-sour-cream theme, its own app store, and an installer. The whole
interface is in **Romanian** by default; the jokes are in the names, never in the error messages.

> **Status: first build (release 0.3 "Zarzavat").** Everything is written, but nothing has been booted on real
> hardware yet. See [What is and isn't tested](#what-is-and-isnt-tested) before putting it on a machine you care about.

## What you get

| Thing | CiorbaOS name | What it really is |
|---|---|---|
| Desktop | **Bors Desktop** | GNOME 46 session (`bors`) with Ubuntu's dock, a themed top bar and a Bors menu |
| App store | **Ciorba Store** | apt + Flathub front-end (GTK4/libadwaita), **no snaps** |
| First-run window | **Bun venit** | pick dark/light, shortcuts, "Install CiorbaOS" on the live ISO |
| Installer | **Instalează CiorbaOS** | [Calamares](https://calamares.io), BIOS + UEFI |
| Files / Terminal / Text editor | Cămara / Oala / Lingura | Nautilus / kitty / Text Editor |
| Settings / System monitor | Condimente / Cuptor | GNOME Settings / System Monitor |
| Browser / Calculator | Gustă / Abac | Epiphany / Calculator |
| Disks / Archives / Videos | Frigider / Borcan / Televizorul | Disks / File Roller / Totem |
| Terminal (shows images) | **Oala** | kitty, the only terminal; `ciorbafetch` prints system info next to a photo of ciorbă |

Renamed apps keep their real function as a search keyword ("Terminal" still finds Oala).

**The computer is a pot of soup.** The top bar shows the *ciorba temperature*: CPU load and (where the
hardware has sensors) temperature decide whether the soup is too hot, frozen or perfect, with a plain-language
line underneath explaining what it means.

**Look & motion.** Dark "Ciorbă caldă" by default, light "Smântână" one click away in *Bun venit*. Animations
are tuned a little faster than stock GNOME (details below) and always honour the system "reduce animations" setting.

## Get it

The ISO is built only by GitHub Actions: **Actions → "Build CiorbaOS ISO"**. Open a finished run and download
the `ciorbaos-iso` artifact (ISO + `.sha256`). If a release was published, the ISO is under *Releases*; when it
is bigger than GitHub's 2 GiB file limit it comes in `.partNN` pieces:

```sh
cat ciorbaos-0.3.0-amd64.iso.part* > ciorbaos-0.3.0-amd64.iso
sha256sum -c ciorbaos-0.3.0-amd64.iso.sha256
```

Write it to a USB stick with balenaEtcher, Fedora Media Writer or `dd`. A virtual machine works too
(give it 4 GB RAM and 25 GB disk; enable EFI if you want to test UEFI).

## Install

1. Boot the stick. The menu entries are in Romanian; the first one starts the live session.
2. *Bun venit* opens by itself: **Instalează CiorbaOS** (there is also an icon on the desktop).
3. Follow Calamares: language, region, keyboard, **disk** (the default is *erase disk*: it is destructive,
   read the summary page), user, summary. Reboot when asked.

Minimum: 2 GB RAM (4 recommended), 12 GB disk, 64-bit PC, BIOS or UEFI. Secure Boot uses Ubuntu's signed
shim and GRUB.

## arm64 (ARM computers and VMs)

There is a second, separate build for 64-bit ARM: **Actions → "Build CiorbaOS ISO (arm64)" → Run workflow**
(artifact `ciorbaos-iso-arm64`; releases carry both ISOs, `ciorbaos-0.3.0-arm64.iso`). It uses the same scripts
(`ARCH=arm64`) on GitHub's native arm runner and is **UEFI only**: there is no BIOS on arm64, and the
Secure Boot path is the same signed shim + GRUB but is not boot-tested. It is meant for ARM VMs, for example
UTM, VMware Fusion or Parallels on an Apple Silicon Mac, or QEMU's `virt` machine, and for ARM PCs/boards that
boot standard UEFI ISOs. Raspberry Pi style boards that need their own firmware/device trees are not covered.

**Untested:** nothing about arm64 has been verified until a CI run of that workflow exists. Its QEMU boot test is
best effort (GitHub's arm runners may have no KVM, so it can be slow and is allowed to fail). The package list is
`build/packages.list` plus `build/packages-arm64.list`; all of it was checked to exist for arm64 on Noble.
Some apps (for example proprietary builds on Flathub) may not have arm64 versions.

## Build it yourself (CI)

The workflow `.github/workflows/build-iso.yml` runs `build/build.sh` on an Ubuntu 24.04 runner, then boots the ISO
in QEMU three ways (BIOS, UEFI, UEFI + Secure Boot), saving screenshots and the serial log as artifacts.
Releases are made by the workflows, never by hand: **every push to the `deploy` branch** builds the ISO(s), boot-tests
them and publishes a release whose title and description are the commit message. Tags count up per minor version
(`v0.2.0`, `v0.2.1`, ...; the minor comes from `OS_VERSION` in `build/config.env`). The amd64 and arm64 workflows attach
their ISOs to the same release (`build/ci/release.sh`). You can also tick **release** when running a workflow by hand.

Pipeline (`build/stages/`): `deps → art → bootstrap → customize → squashfs → iso`.

* `art`: `artwork/generate.py` renders icons, wallpapers, GRUB/Plymouth/installer images from the supplied
  brand images in `assets/` (and hand-written SVG for everything else).
* `bootstrap`: `debootstrap` Ubuntu noble, minimal.
* `customize`: art, then `overlay/` (a tree that mirrors `/`), then `build/chroot/setup.sh` inside the chroot.
* `iso`: hybrid BIOS + UEFI image with `xorriso`, casper live boot, md5/sha256 sums.

Package list: `build/packages.list` (installed with `--no-install-recommends`; no snapd, no Firefox snap, no cloud-init).

## License

Our own code and artwork: **PolyForm Strict License 1.0.0** (see [LICENSE](LICENSE)). You can read it, run it and copy it
for personal / non-commercial use; you may not distribute it or make changes or new works based on it. This is
"source-available", not open source. The software CiorbaOS is built on (Ubuntu, GNOME, Calamares, Yaru, ...) keeps its
own licenses: see [NOTICE.md](NOTICE.md). The license is also installed with the system in `/usr/share/doc/ciorbaos/`.

## Honest notes

* **Animations.** GNOME lets us tune: the shell's own animation speed (`St.Settings.slow_down_factor`, set to
  0.8 by the Bors extension; shell JS drives windows, overview and menus), CSS transition times, the dock's
  `animation-time`/show/hide delays, the boot splash fade, and transitions inside our own apps. What it does not
  expose is a set of per-effect knobs for the compositor, so there is no "custom window-open animation".
  The dock's startup animation is hard-coded by Ubuntu.
* **Romanian.** Our own apps, the installer slideshow, GRUB entries, the polkit prompt and the app descriptions are
  Romanian (written in directly, not through gettext). The system locale is `ro_RO.UTF-8`, so GNOME's own apps
  follow through Ubuntu's Romanian language packs. Descriptions of Flathub apps in the store are kept in English.
  Terminal output and logs are left alone on purpose. LibreOffice and other big apps installed later from the
  store do not automatically pull their Romanian language package.
* **Branding vs. Ubuntu.** `os-release` says CiorbaOS (`ID_LIKE="ubuntu debian"`); `lsb-release` still says Ubuntu so
  third-party scripts keep working. Package updates may re-write branding files; a dpkg hook re-applies it.
* **Logo.** The supplied logo was a raster image, not a true vector; it is cut out of its white square and wrapped in
  an SVG. A real vector would be sharper at very large sizes.

## What is and isn't tested

Checked locally (dev container): package names against the Noble archive, a full no-recommends install
simulation, the gsettings override compiled with `--strict` against real schemas, shell/Python syntax, desktop
files, Calamares YAML (plus the two module schemas that ship with the package), the artwork output (looked at),
Ciorba Store and Bun venit running under a virtual display, the gauge logic with unit tests.

**Not tested until CI or real hardware runs:** the build itself, booting (BIOS, UEFI, Secure Boot), casper and
the live session, GDM auto-login and the Bors session, the shell extension inside a real GNOME Shell
(only syntax-checked), Plymouth, a complete Calamares install, and the Flathub app ids in the store catalog.

## Repo map

```
assets/     supplied brand images (logo, wallpapers, photo, avatar)
artwork/    generate.py (build-time rendering), prepare_assets.py (one-off import of the supplied images)
build/      host-side pipeline (ARCH=amd64|arm64); chroot/setup.sh runs inside the image; ci/boot-test.py is the QEMU smoke test
overlay/    files copied into the image (mirrors the root filesystem), including all app code
tests/      quick local checks (see tests/README.md)
AGENTS.md   handoff log + style guide for whoever continues the work (human or AI)
```

No license file has been chosen yet.
