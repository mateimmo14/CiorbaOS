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
node tests/gauge-logic.test.mjs                       # panel gauge thresholds/messages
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
