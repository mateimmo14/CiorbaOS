<div align="center">

<img src="assets/logo.svg" width="148" alt="CiorbaOS logo: a steaming bowl of ciorbă">

# CiorbaOS 🍲

**Bors Desktop · Ciorba Store · Romanian by default · no snaps**

> *„Îți face atât de poftă, încât te oprești din muncă.”*

Ubuntu 24.04 LTS underneath, a custom GNOME session on top, a tomato-and-sour-cream theme,
its own app store and an installer. The jokes live in the names, never in the error messages.

<img src="docs/img/desktop.png" width="860" alt="The Bors Desktop live session: dark wallpaper with a steaming bowl, Bun venit window, ciorba temperature in the top bar">

<sub>A real screenshot of the live session, taken by the CI boot test (UEFI, QEMU).</sub>

</div>

> **Status: 2.0.0 „Perișoare” is ready for release, but not released yet.** The
> [Releases page](https://github.com/mateimmo14/CiorbaOS/releases) has the latest published ISOs, from before 2.0.
> Every release ISO is built and boot-tested by GitHub Actions (amd64: BIOS, UEFI and Secure Boot, both editions; arm64: UEFI, both editions).
> The 2.0 ISOs have passed real installs in QEMU through the installer; see [What is and isn't tested](#what-is-and-isnt-tested).
> Read [What is and isn't tested](#what-is-and-isnt-tested) before putting it on a machine you care about.

## What's new in 2.0 „Perișoare” (in development)

CiorbaOS 2.0 comes in **two editions**. Each has its own ISO for amd64 and arm64:

- **Bors Desktop**, the full edition (GNOME, as before). It is meant for **4 GB of memory or more**.
  ISO: `ciorbaos-2.0.0-amd64.iso` and `ciorbaos-2.0.0-arm64.iso`.
- **Polonic Desktop**, the light edition for old and weak PCs (new). It is built on XFCE, but the
  name you see is always Polonic Desktop. Its only memory rule is the installer's: 1.7 GB (see [Install](#install)).
  ISO: `ciorbaos-polonic-2.0.0-amd64.iso` and `ciorbaos-polonic-2.0.0-arm64.iso`.

- The installer can add the other desktop. This needs internet, and the installation never fails because of it.
  At the login screen you choose which desktop to start.
- There is no 32-bit build: CiorbaOS 2.0 is for amd64 and arm64 only.
- Both editions get the performance work: compressed memory (zram), `earlyoom` for running out of memory,
  and a suggestion in Bun venit for weaker PCs.

## What's new in 1.1

- **Citește eticheta:** copy text from any part of the screen (`Super+Shift+T`), offline, in Romanian and English.
- **Calendarul bucătăriei:** Romanian holidays, name days and Orthodox fasting days in the clock popup.
- **Cursul zilei:** live BNR exchange rates in `Super+K` and Pipeta, with an offline fallback.
- **Sunete de bucătărie:** a kitchen sound theme, with its own sound when the timer ends.
- **Foc continuu** shows which apps keep the screen awake, and **Fără ceapă** mutes one app's notifications for an hour.
- Romanian search keywords for apps and settings.

## What's new in 1.0 „Burtă”

- **Bors Shell productivity:** **Tava** clipboard history (`Super+V`), **Foc continuu** (keep awake, timed or indefinite),
  **Nu mă deranja, mănânc** (Focus mode), upgraded **La foc mic** (custom minutes, pause/resume, Pomodoro 25/5),
  **Poză la oală** (quick screenshot & screencast menu), **Împarte la masă** (window tiling presets with accent preview),
  **Volum pe oale** (per-app volume mixer), power profiles, lock-screen weather + Radio pill, 4-stage automatic theme schedule,
  and customizable top-bar/menu visibility toggles.
- **3-mode Layout Switcher & Mod ușor:** switch between **Bors Clasic**, **Masă tradițională**, and **Compact** in **Gusturi**
  (single ISO — no extra flavours; **v2** is planned to add a secondary desktop environment), plus **Mod ușor** to turn off
  animations, video screensavers, and widgets in one click.
- **New first-party apps & tools:** custom hex accent picker (WCAG contrast palette), **Pachet la pachet** (`.ciorba` settings
  export/import), **Cartea de bucate** (`Super+/` shortcuts & dictionary), **Pipeta** color picker + `Super+K` unit/currency
  converter, **Radio Ciorba** categories/favorites/custom streams/sleep timer, **DEX rapid** & diacritics helper, GTK4 **Curățenie**
  disk visualizer (`--cli` kept), **Ce fierbe la pornire** startup manager, and **Bun venit v2** 4-step setup wizard.
- **Ciorba Store & packaging:** 6 curated collections, 5 one-click **Pachete** bundles (matching Calamares presets), Flathub
  screenshot carousels, sizes & Romanian permission summaries, APT update history, weekly Flatpak auto-update timer, and
  graphical **`.deb` / `.AppImage`** installer (`ciorba-pkg-install`).
- **System, installer & docs:** **Control la bucătărie** anonymized diagnostics in **Despre CiorbaOS**, optional Btrfs pre-upgrade
  snapshots (**Înapoi la ultima ciorbă bună**), Romanian LUKS Plymouth styling with automated encryption option in Calamares,
  VM screensaver auto-tuning, `fprintd` + 80% battery limit helper, **Actualizator** (`ciorba-upgrade`), user
  customization hooks ([docs/CUSTOMIZING.md](docs/CUSTOMIZING.md)), manual install-test CI workflow, and interactive browser
  preview + RO/EN user docs on `os.ciorba.me` (`.github/pages/{preview,docs}.html`).

## Tarhon screensavers

After two idle minutes Bors plays **Ciorbă în Maramureș** silently. Choose **Carpații la apus**
in Gusturi → Animații → Peisaj. Calamares downloads both 1080p videos in `ciorba-screensavers`.
Use **Pornește economizorul de ecran** in the top-left Ciorba menu to start it immediately.
Offline installs and reduced motion use a still wallpaper. GNOME controls blanking and locking.

## Tarhon desktop

- **Super+K** opens GNOME search for apps, settings and results from installed search providers.
- The weather panel shows current conditions from Open-Meteo. Set your city and add clock, weather,
  recipe or radio widgets under **Gusturi → Obiceiuri**. Widgets appear on the desktop with apps out of the way.
- **Radio Ciorba** plays live manele on demand and switches stations when a stream drops.
  **Ciorba zilei** shows an offline recipe with ingredients and cooking steps.
- The lock screen uses Tarhon clock styling with GNOME's usual unlock controls.

## What's new in 0.7

* **Gusturi → Culoare** keeps the matching day and night wallpapers one click away. The Fundal page follows the current light or dark look.
* The dock uses rounded accent highlights and eases icons up on hover and keyboard focus when animations are enabled.
* **Oala** uses the GNOME window frame with its standard controls. The rest of the session stays on Wayland.
* The CPU gauge shows **Ciorbă arsă** above 90% load, or above 70% on Intel CPUs.
* Open the Bors bowl menu and choose **La foc mic** for a 5-, 15-, or 25-minute timer with a panel countdown and a notification at the end.
* **Mese de lucru** in the same menu opens a set of installed apps for **Programare**, **Birou** or **Lectură** using GNOME's existing workspaces.

The 0.7.1 splash shows startup times for device detection, networking and login services.
If a systemd startup unit fails, it displays **S-a ars ciorba!** before handing off to login or in the recovery console.
Press **Esc** for startup messages or run `journalctl -b -p err` for the current boot's errors.

## What shipped in Piper

* **Condimente → Sistem → Actualizări software** opens the same update page as Ciorba Store.
  **Actualizează tot** refreshes APT and updates CiorbaOS, Ubuntu packages and Flatpaks in both scopes.
  [Stable archive setup and verification](build/updates/README.md) covers the release prerequisites.
* Bors grid captions explain app names. Terminal commands use English. The desktop stays Romanian.
* **Gusturi → Obiceiuri de bucătar** includes the 13:30–14:30 local soup break. It sends a notification
  and suspends the interval reminders without locking the screen.
* Wine is included on both architectures. The gaming preset adds RetroArch, Nestopia and mGBA,
  plus the Steam installer and 32-bit Wine on x86-64. ARM Wine alone cannot run x86 binaries.
* The developer and complete presets include a pinned Neovim with a LazyVim starter. First launch
  downloads plugins as the current user. Existing Neovim configurations are preserved.
* The installer suggests `ciorba` as the editable hostname. Extra applications have individual checkboxes.

* In **Gusturi → Aspect → Rețete**, apply a desktop preset. **Fundal** has four new seasonal landscapes.
  Turn on **Clocot în bara de sus** under **Animații** for bubbles when the CPU gauge runs hot.
* **Ciorba Store → Meniul zilei** picks three local recommendations each day, even offline.
* **Ciorba Connect** lets you enable GSConnect and pair a phone running KDE Connect on the same network.
* **Curățenie** opens a terminal to review thumbnail caches, trash or unused user Flatpak packages.
  Emptying trash permanently removes its contents, including folders.
* **Despre CiorbaOS** shows hardware and credits. Triple-click the crest for the Ministry.
* The Ciorba sound theme adds login, message, power connection and error cues.
* Run `ciorba` for a random soup recipe. On the desktop, bare `ciorbafetch` also opens
  https://gov.ciorba.me in your default browser. Use `ciorbafetch --backend ascii` for terminal-only
  output. The automatic shell greeting uses `--short` and never opens a browser.

## A look around

<table>
<tr>
<td width="50%"><img src="docs/img/grub.png" alt="GRUB boot menu in Romanian over the dark wallpaper"><br><sub><b>Boot menu.</b> Romanian entries over the Ciorbă de Seară wallpaper.</sub></td>
<td width="50%"><img src="docs/img/welcome.png" alt="Bun venit window with the Instalează CiorbaOS banner"><br><sub><b>Bun venit.</b> Install, pick dark or light, jump to the basics.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/store.png" alt="Ciorba Store showing Flathub apps with their logos"><br><sub><b>Ciorba Store.</b> Ubuntu's archive and all of Flathub, with real logos, categories and search. Zero snaps, extra smântână.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/icons.png" alt="The hand-drawn app icons: Cuptor, Oala, Abac, Frigider, Gustă, Rețetar, Borcan, ..."><br><sub><b>Every default app has a drawn icon</b> (Cuptor, Oala, Abac, Frigider, Gustă, Rețetar, Borcan, Cămara, Gusturi, Lingura, Televizorul, Vitrina, Mirodenii, ...). Drawn from code, no stock art.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/wallpapers.jpg" alt="The two wallpapers: Ciorbă de Seară (dark) and Smântână (light)"><br><sub><b>Two wallpapers:</b> <i>Ciorbă de Seară</i> (dark, the default) and <i>Smântână</i> (light).</sub></td>
</tr>
</table>

## What you get

| Thing | CiorbaOS name | What it really is |
|---|---|---|
| Desktop | **Bors Desktop** | GNOME 46 session (`bors`) with Ubuntu's dock, a themed top bar and a Bors menu |
| App store | **Ciorba Store** | apt + Flathub front-end (GTK4/libadwaita), **no snaps** |
| First-run window | **Bun venit** | pick dark/light, shortcuts, "Install CiorbaOS" on the live ISO |
| Installer | **Instalează CiorbaOS** | [Calamares](https://calamares.io), BIOS + UEFI |
| Files / Terminal / Text editor | Cămara / Oala / Lingura | Nautilus / kitty / Text Editor |
| Settings / System monitor | Condimente / Cuptor | GNOME Settings / System Monitor |
| Polonic Desktop apps (2.0) | Cămara, Oala, Lingura, Vitrina, Cuptor, Abac, Televizorul, Condimente, Tava, Poză la oală, Volum, Bluetooth | Thunar, xfce4-terminal, Mousepad, Ristretto, task manager, Galculator, mpv, XFCE settings, Clipman, screenshooter, PulseAudio volume, Blueman |
| Quick settings (ours) | Gusturi | look, accent, wallpaper, dock |
| Browser / Calculator | Gustă / Abac | Epiphany / Calculator |
| Disks / Archives / Videos | Frigider / Borcan / Televizorul | Disks / File Roller / Totem |
| Terminal (shows images) | **Oala** | kitty on Bors Desktop (xfce4-terminal on Polonic); `ciorbafetch` prints system info next to a photo of ciorbă |

Renamed apps keep their real function as a search keyword ("Terminal" still finds Oala).

**The computer is a pot of soup.** The top bar shows the *ciorba temperature*: CPU load and (where the
hardware has sensors) temperature decide whether the soup is too hot, frozen or perfect, with a plain-language
line underneath explaining what it means.

**Look & motion.** Dark "Ciorbă caldă" by default, light "Smântână" one click away in *Bun venit*. Animations
are tuned a little faster than stock GNOME (details below) and always honour the system "reduce animations" setting.

## Works out of the box (0.4)

* **Apps:** Ciorba Store browses Ubuntu's archive and *all* of Flathub (categories, search, real logos, detail pages).
  The installer lets you pick a preset (*Ciorbă simplă, de birou, creativă, de programator, de gamer, cu de toate*) and
  extra apps; if the network is down during install, the rest installs fine and Bun venit offers a retry.
* **Media:** GStreamer good/bad/ugly + libav codecs and video thumbnails, no extra step.
* **Printing and scanning:** CUPS with Gutenprint, HPLIP, Brother and PDF printers, network printers via Avahi,
  driverless scanners (`sane-airscan`), Bluetooth file sending.
* **Graphics and Wi-Fi drivers:** the **Drivere** launcher (Additional Drivers) and an installer option that runs
  `ubuntu-drivers install` for NVIDIA and proprietary Wi-Fi chips.
* **VMs:** open-vm-tools (plus the `/mnt/hgfs` shared-folders mount), VirtualBox guest tools, QEMU/SPICE agents.
* **New in 0.4:** pick your own accent colour in Bun venit (the top bar and dock stay tomato, and the app says so),
  Romanian spell-check, hyphenation and thesaurus, LibreOffice's Romanian pack, **Murături** (Déjà Dup backups),
  per-user Flatpaks removable without a password prompt, and optional panel habits: soup events ("Cămara e plină",
  "Focul se stinge", "Oala dă pe dinafară" when memory is nearly full), a "Pauza de ciorbă" break reminder and an
  automatic day/night look. Friendlier defaults: tap-to-click, battery percentage and weekday in the top bar, and a
  warmer screen in the evening (night light, automatic, easy to turn off).
* **Updates:** security updates install themselves (never an automatic reboot); everything else shows up in
  Ciorba Store, and the top bar tells you once a day when updates are "ready to cook".

## Get it

Grab the ISO from the **[Releases page](../../releases)**: `ciorbaos-<version>-amd64.iso` for ordinary PCs and VMs,
`ciorbaos-<version>-arm64.iso` for ARM (see below), each with a `.sha256`. From 2.0 on, the Polonic Desktop
edition is `ciorbaos-polonic-<version>-<arch>.iso`, next to the Bors Desktop one. Releases are made by the workflows
(**Actions → "Build CiorbaOS ISO"**), which also keep every build as an artifact. When an ISO is bigger than
GitHub's 2 GiB file limit it comes in `.partNN` pieces:

```sh
cat ciorbaos-0.4.0-amd64.iso.part* > ciorbaos-0.4.0-amd64.iso
sha256sum -c ciorbaos-0.4.0-amd64.iso.sha256
```

Write it to a USB stick with balenaEtcher, Fedora Media Writer or `dd`. A virtual machine works too
(give it 4 GB RAM and at least 10 GB of disk space; enable EFI if you want to test UEFI).

## Install

1. Boot the stick. The menu entries are in Romanian; the first one starts the live session.
2. *Bun venit* opens by itself: **Instalează CiorbaOS** (there is also an icon on the desktop).
3. Follow Calamares: language, region, keyboard, **disk** (choose explicitly and check the summary before confirming), user, summary. Reboot when asked.

**Erase disk** deletes all partitions on the selected disk. If the option is missing, unmount the target
partitions in Frigider and restart the installer. Calamares hides it on mounted disks and inactive RAID.
Leave the installation media mounted. For a copy failure, check `/var/log/ciorba-rsync.log` in the live session.

Minimum: 10 GB disk, 64-bit PC, BIOS or UEFI (amd64). The installer refuses to run with less than 1.7 GB of memory (a
2 GB PC passes). Bors Desktop is meant for 4 GB of memory or more. Secure Boot uses Ubuntu's signed shim and GRUB.

## arm64 (ARM computers and VMs)

There is a second, separate build for 64-bit ARM: **Actions → "Build CiorbaOS ISO (arm64)" → Run workflow**
(artifacts `ciorbaos-iso-arm64-bors` and `ciorbaos-iso-arm64-polonic`; releases carry every ISO, e.g. `ciorbaos-0.4.0-arm64.iso`). It uses the same scripts
(`ARCH=arm64`) on GitHub's native arm runner and is **UEFI only**: there is no BIOS on arm64, and the
Secure Boot path is the same signed shim + GRUB but is not boot-tested. It is meant for ARM VMs, for example
UTM, VMware Fusion or Parallels on an Apple Silicon Mac, or QEMU's `virt` machine, and for ARM PCs/boards that
boot standard UEFI ISOs.

**Status:** both arm64 editions are built, and their UEFI boot tests pass in CI. The boot test runs under emulation
(the arm runners have no KVM, so it is slow: up to 20 minutes per attempt, one retry) and it is required: a release
waits for it. The package lists are `build/packages.list`, `build/packages-arm64.list` and the edition's list
(`build/packages-bors.list` or `build/packages-polonic.list`). **Untested:** installing on arm64 (the real installer
has only run on amd64), and real arm hardware.
Some apps (for example proprietary builds on Flathub) may not have arm64 versions.

## Raspberry Pi 5

The manual **Build CiorbaOS USB installer (Raspberry Pi 5)** workflow produces a `.img.xz` with
the native Pi 5 kernel and device trees. Once the workflow is on the default branch, a collaborator
with write access can run it from Actions and download the `ciorbaos-raspi5-usb` artifact.

1. Extract the GitHub artifact and write its `.img.xz` to a USB drive with Raspberry Pi Imager
   using **Use custom**.
2. Boot the Pi 5 from USB with the target microSD card inserted and open **Instalează CiorbaOS**.
3. Select the **microSD card**, choose **Erase disk**, and create your account in Calamares.
   The installer creates the FAT boot partition and the Linux system partition.
4. Shut down, remove the USB drive, and boot from the microSD card.

The first USB boot and microSD install still need a test on a physical Pi 5.

## Build it yourself (CI)

The workflow `.github/workflows/build-iso.yml` runs `build/build.sh` on an Ubuntu 24.04 runner for each edition
(`DESKTOP=bors` and `DESKTOP=polonic`), then boots each ISO in QEMU (BIOS, UEFI, UEFI + Secure Boot; the Polonic BIOS test
gets 2 GB of memory), saving screenshots and the serial log as artifacts. `.github/workflows/checks.yml` runs the local tests
first, and no release is published before every build and boot test passes (see [tests/README.md](tests/README.md)).
Releases are made by the workflows, never by hand: **every push to the `deploy` branch** builds the ISO(s), boot-tests
them and publishes a release whose title and description are the commit message. Tags count up per minor version
(`v0.2.0`, `v0.2.1`, ...; the minor comes from `OS_VERSION` in `build/config.env`). The amd64 and arm64 workflows attach
their ISOs to the same release (`build/ci/release.sh`). You can also tick **release** when running a workflow by hand.

Pipeline (`build/stages/`): `deps → art → bootstrap → customize → squashfs → iso`.

* `art`: `artwork/generate.py` renders icons, wallpapers, GRUB/Plymouth/installer images from the supplied
  brand images in `assets/` (and hand-written SVG for everything else).
* `bootstrap`: `debootstrap` Ubuntu noble, minimal.
* `customize`: art, then `overlay/` (a tree that mirrors `/`), then `build/chroot/setup.sh` inside the chroot, which runs
  `build/chroot/desktop-<edition>.sh` for the edition.
* `iso`: hybrid BIOS + UEFI image with `xorriso`, casper live boot, md5/sha256 sums.

Package lists: `build/packages.list` (common), `build/packages-<edition>.list` and `build/packages-<arch>.list`. They are
installed with `--no-install-recommends`: no snapd, no Firefox snap, no cloud-init.

## License

Our own code and artwork: **PolyForm Strict License 1.0.0** (see [LICENSE](LICENSE)). You can read it, run it and copy it
for personal / non-commercial use; you may not distribute it or make changes or new works based on it. This is
"source-available", not open source. The GNOME Shell extensions (`bors-shell@ciorba.os` and `tarhon-lock@ciorba.os`)
are licensed separately under **GPL-2.0-or-later** (see [NOTICE.md](NOTICE.md) and each extension's `LICENSE` file).
The software CiorbaOS is built on (Ubuntu, GNOME, Calamares, Yaru, ...) keeps its own licenses: see [NOTICE.md](NOTICE.md).
The license is also installed with the system in `/usr/share/doc/ciorbaos/`.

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

**Covered by CI on every push (amd64 and arm64):** the whole build, GRUB menu, casper live boot, GDM auto-login, the
Bors session reaching a desktop (screenshots are saved as artifacts), BIOS + UEFI + Secure Boot on amd64 and UEFI on arm64.

**Covered by CI for both 2.0 editions:** the boot tests above, and the manual `install-test.yml` (a real install through the
installer in QEMU, amd64, five scenarios, then the installed system is booted and checked) and `upgrade-test.yml` (a real APT
upgrade of the 1.0.0 release to the 2.0 packages). They found an accounts-daemon ordering problem (fixed in the unit, not yet proven on a boot)
and a black boot background (a workaround only; its cause is unknown).

**Still not tested:** installing on arm64, real hardware, Wi-Fi, disks that already hold another system, manual
partitioning, encryption, booting an upgraded 1.0.0 system, printing, VMware/VirtualBox guest integration, the update
notification inside a real GNOME Shell, the Plymouth logo position on VMware, and installing apps from Ciorba Store
(apt through pkexec, Flatpak through Flathub).

## Repo map

```
assets/     supplied brand images (logo, wallpapers, photo, avatar)
artwork/    generate.py (build-time rendering), prepare_assets.py (one-off import of the supplied images)
build/      host-side pipeline (ARCH=amd64|arm64, DESKTOP=bors|polonic); chroot/setup.sh and chroot/desktop-<edition>.sh run inside the image; packages-<edition>.list per desktop; ci/boot-test.py is the QEMU smoke test
overlay/    files copied into the image (mirrors the root filesystem), including all app code
tests/      quick local checks (see tests/README.md)
AGENTS.md   handoff log + style guide for whoever continues the work (human or AI)
```

License: [PolyForm Strict 1.0.0](LICENSE), see [NOTICE.md](NOTICE.md).

---

CiorbaOS is an independent project based on Ubuntu 24.04 LTS. It is not an official Ubuntu or Canonical product. See [NOTICE.md](NOTICE.md) for trademarks and where to get the source of the GPL parts.
