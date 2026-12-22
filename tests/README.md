# Local checks

Boot status fixtures run with `python3 -I tests/boot-status-test.py`.

Nothing here boots the OS (only CI can). These are the quick checks that catch most slips:

```sh
/usr/bin/python3 -I tests/piper-test.py              # menu, browser dispatch and safe cleanup fixtures
node tests/ocr-logic.test.mjs                         # Citește eticheta: languages, text cleanup, preview
node tests/calendar-logic.test.mjs                    # Easter, legal holidays, name days, fasting
python3 -I tests/calendar-test.py                     # ciorba_calendar.py matches the JS; Ciorba zilei picks (needs node)
python3 -I tests/bnr-test.py                          # BNR feed parser, cache, back-off (no network)
python3 -I tests/sounds-test.py                       # kitchen sound theme: format, length, peaks, determinism
node tests/gauge-logic.test.mjs                       # panel gauge thresholds/messages (reads /proc/stat: Linux only, fails on macOS)
/usr/bin/python3.12 -I tests/store-protected-test.py   # Store never removes system packages (helper + GUI lock)
/usr/bin/python3.12 -I tests/store-extras-test.py       # per-user Flatpak scope/jobs + Romanian apt extras (Store + helper)
/usr/bin/python3.12 -I tests/langpatch-test.py       # langpatch.py: our Romanian strings merged into .mo files (set CIORBA_TEST_MO=<real gnome-control-center-2.0.mo> for the real-catalog check)
python3 -I tests/app-grid-test.py                     # overview grid: renamed launchers, hidden calamares, app folders (dconf), every renamed app has a drawn icon (CIORBA_TEST_DESKTOP_DIR=<stock .desktop dir> also validates real launchers)
node tests/update-logic.test.mjs                      # "updates are ready" notification text + 24 h rule
/usr/bin/python3.12 -I tests/welcome-accent-test.py # Bun venit: accent block in gtk.css/gtk-dark.css, contrast, light Oala palette, extension switches loader
/usr/bin/python3.12 -I tests/welcome-accent-test.py # (above) now also checks Bun venit re-exports the shared ciorba_look module
xvfb-run -a /usr/bin/python3.12 -I tests/gusturi-test.py  # Gusturi + ciorba_look: pure logic, packaging, scripted windows (memory gsettings, nothing real touched)
#   optional: CIORBA_TEST_SCHEMAS=<dir with real GNOME *.gschema.xml> CIORBA_TEST_PREVIEWS=<previews dir> CIORBA_TEST_SHOTS=<dir for PNGs>
for t in soup break theme; do node tests/$t-logic.test.mjs; done   # Bors extension: soup events, Pauza de ciorbă, day/night look
node tests/look-logic.test.mjs                        # Bors extension: gtk-theme follows color-scheme, Yaru revert, dock colours
python3 -I tests/wallpaper-test.py                    # release wallpapers: 16:9 crop, folk border, size, default pair (needs python3-pil, skips without it)
python3 -I tests/lowend-test.py                       # Bun venit "Mod ușor" suggestion: disk/RAM detection on a fake /proc, /sys and /dev
python3 -I tests/memory-test.py                       # zram generator, its sysctls and the earlyoom options (stdlib only, macOS and Linux)
python3 -I tests/services-test.py                     # setup.sh service lines replayed in a model of systemd: CUPS on demand, avahi, earlyoom
glib-compile-schemas --strict --dry-run overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas   # extension settings schema
python3 -I -m py_compile overlay/usr/bin/ciorba-store overlay/usr/bin/ciorba-welcome \
        overlay/usr/bin/ciorba-gusturi overlay/usr/lib/ciorba/*.py artwork/*.py build/ci/boot-test.py
for f in build/*.sh build/stages/*.sh build/chroot/setup.sh; do bash -n "$f"; done
python3 -I artwork/generate.py /tmp/art && ls /tmp/art                # then LOOK at the PNGs
```

GTK apps under a virtual display (the Python that owns `gi` must be used; in the dev container that is
`/usr/bin/python3.12`, plain `python3` is a different interpreter without `gi`):

```sh
export CIORBA_STORE_NO_PKEXEC=1 GSK_RENDERER=cairo GDK_BACKEND=x11 \
       CIORBA_UI_CSS=overlay/usr/share/ciorba/ciorba-ui.css \
       CIORBA_STORE_CATALOG=overlay/usr/share/ciorba-store/catalog.json \
       CIORBA_ICON_PATH=/tmp/art/usr/share/icons          # the dir that CONTAINS hicolor/, not hicolor itself
xvfb-run -a /usr/bin/python3.12 overlay/usr/bin/ciorba-store
CIORBA_LIB_DIR=overlay/usr/lib/ciorba CIORBA_WELCOME_LIVE=1 CIORBA_PREVIEW_DIR=/tmp/art/usr/share/ciorba-welcome/previews \
  xvfb-run -a /usr/bin/python3.12 overlay/usr/bin/ciorba-welcome
CIORBA_LIB_DIR=overlay/usr/lib/ciorba CIORBA_PREVIEW_DIR=/tmp/art/usr/share/ciorba-welcome/previews \
  xvfb-run -a /usr/bin/python3.12 overlay/usr/bin/ciorba-gusturi --page=aspect   # Welcome and Gusturi import ciorba_look from CIORBA_LIB_DIR
```

## The other tests

Everything in `tests/` that the list above does not show. Run from the repository root. The first group below ran
on a Mac (no GTK, no dpkg) with `python3 -I` on 2026-12-22 and all passed. The later groups say what they need.

Python, standard library only (`python3 -I`):

```sh
python3 -I tests/appicons-test.py          # artwork/appicons.py: every icon is valid SVG, names, no duplicate ids
python3 -I tests/boot-test-test.py         # build/ci/boot-test.py on sample serial logs, frames, --memory
python3 -I tests/custom-accent-test.py     # custom hex accents, WCAG contrast, managed CSS blocks (its header says /usr/bin/python3.12; plain python3 works too)
python3 -I tests/dex-test.py               # ciorba_dex: offline glossary, dexonline parser, cedilla fixer, AltGr table
python3 -I tests/display-manager-test.py   # set-display-manager and set-default-avatar on fake roots (every dpkg case)
python3 -I tests/diag-test.py              # ciorba_diag and ciorba-info diagnostics
python3 -I tests/hardware-test.py          # fingerprint support and the battery charge limit (packaging checks too)
python3 -I tests/image-build-test.py       # build/stages/40-customize.sh for both editions, with stand-ins for mount, chroot, dpkg-deb, lrelease (needs bash)
python3 -I tests/install-test-test.py      # build/ci/install-test.py without a virtual machine: scenarios, pages, screen geometry (needs bash)
python3 -I tests/look-followers-test.py    # GTK3 block, kitty palette, dock dot colour (compared with look-logic.js when node is there)
python3 -I tests/package-lists-test.py     # build/packages*.list: common + bors equals the old Bors list, no duplicates
python3 -I tests/packages-test.py          # which package owns which file (build/updates/packages.py), exclude lists (no dpkg)
python3 -I tests/pkg-install-test.py       # ciorba_pkg and the new store-helper subcommands (fake dpkg-deb and apt-get)
python3 -I tests/polonic-config-test.py    # Polonic session files: XML, ini, override compiles if glib-compile-schemas exists
python3 -I tests/radio-test.py             # Radio Ciorba data, config and lock-status file
python3 -I tests/session-test.py           # ciorba_session: session and edition detection, xfconf adapter (fake xfconf-query and xrandr)
python3 -I tests/snapshot-test.py          # ciorba-snapshot, the 80ciorba-snapshot apt hook, 42_ciorba_snapshots
python3 -I tests/startup-test.py           # ciorba-startup: autostart helpers and the desktop entry
python3 -I tests/store-desktop-test.py     # store-helper desktop-install on a fake system: no root, no apt, nothing installed
python3 -I tests/tools-session-test.py     # Bun venit and the small tools in a Bors and a Polonic session (GTK replaced by a stand-in)
python3 -I tests/upgrade-test.py           # ciorba_upgrade, ciorba-upgrade, os.ciorba.Upgrade.desktop
python3 -I tests/xfwm4-theme-test.py       # xfwm4 part of ciorba-theme-build.py on a small synthetic Yaru (made in a temp directory)
```

Python that needs more than the standard library (on macOS these stop with `ModuleNotFoundError`, or skip some checks):

```sh
xvfb-run -a /usr/bin/python3.12 -I tests/clean-test.py          # pure parts anywhere; the GUI part needs a display, PyGObject with Gtk 4 and Adw
python3 -I tests/convert-test.py                                  # Pipeta and converter; the D-Bus provider checks print SKIP without gi
/usr/bin/python3.12 -I tests/profile-test.py                      # Pachet la pachet; 6 of 7 pass on macOS, the GSettings check needs gi (Ubuntu: python3-gi)
/usr/bin/python3.12 -I tests/store-flathub-test.py                # Ciorba Store's Flathub helpers; imports the Store, so needs gi (no network)
/usr/bin/python3.12 -I tests/store-session-test.py                # what the Store shows in a Bors and a Polonic session; needs gi (no display, no apt)
python3 -I tests/target-test.py                                   # installer target job; needs PyYAML (Ubuntu: python3-yaml)
/usr/bin/python3.12 -I tests/calamares-apps-test.py               # installer app choices; needs PyYAML and apt lists for noble (apt-cache policy)
```

Node, pure logic (`node`, any system; the Bors extension modules are plain JavaScript):

```sh
for t in caffeine-logic clipboard-logic layout-logic notification-mute-logic search-logic shell-look-logic tiling-logic timer-logic; do
  node tests/$t.test.mjs
done
node tests/screensaver.test.mjs            # Bors screensaver: idle and manual start timings, video path, mpv arguments
node tests/workspace-presets.test.mjs      # Mese de lucru: app sets for Programare, Birou, Lectură
```

Shell and QML (checks.yml runs these; they need Debian or Ubuntu tools):

```sh
bash tests/apt-smoke.sh "$RUNNER_TEMP/art" # packages, repository and signing, upgrade and install, simulated. Needs dpkg-dev, apt-utils,
                                           # gnupg and fakeroot (unless root); render the art first: python3 -I artwork/generate.py <dir>
bash tests/release-test.sh                 # build/ci/release.sh with a fake gh: two editions, split limit, tag numbers. Needs git and jq; no network
QT_QPA_PLATFORM=offscreen /usr/lib/qt5/bin/qmltestrunner -input tests/tst_extras.qml   # installer extras page. Needs qml-module-qttest, qtdeclarative5-dev-tools
```

### Manual CI workflows (never run on a push)

- **`.github/workflows/install-test.yml`** (Actions → "Install Test (QEMU)" → Run workflow, amd64 only). It installs
  CiorbaOS from a finished ISO onto an empty virtual disk through the real installer (`build/ci/install-test.py`), then
  boots the installed disk and checks it with `build/ci/install-check.sh`: failed units (also ones that come and go),
  login, automatic login, DNS and apt. Inputs: `run_id` (a `build-iso` run of this repository, whose artifacts
  `ciorbaos-iso-bors` and `ciorbaos-iso-polonic` are tested) or `iso_url`, plus `scenario`: `all`, `bors`, `polonic`,
  `bors-polonic`, `polonic-bors` or `polonic-autologin`. It uploads screenshots, serial logs and the journal, and it
  publishes nothing. Locally: `python3 -I build/ci/install-test.py --iso ISO --scenario NAME --out DIR --dry-run` lists
  the steps without a virtual machine (`tests/install-test-test.py` covers the parts that need no machine).
- **`.github/workflows/upgrade-test.yml`** (Actions → "Upgrade test" → Run workflow). It upgrades a published release
  (`from_tag`, default `v1.0.0`) to the `ciorba-debs` packages of a `build-iso` run (`run_id`) in a chroot, maintainer
  scripts included (`build/ci/upgrade-test.sh`). It needs root, so it runs only on GitHub Actions.

### What CI runs

`.github/workflows/checks.yml` is called by both ISO workflows, and a release waits for it (`needs: [checks, build, boot-test]`).
It runs `apt-smoke.sh` in one job. In a second job it runs every `tests/*.py` under `xvfb-run` with `/usr/bin/python3`, every
`tests/*.mjs` with node, `release-test.sh` and `tst_extras.qml`, then writes the result to the job summary. No check here
builds an image, installs packages into a chroot or boots anything; those are the ISO workflows' jobs (build, boot-test).
