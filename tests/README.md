# Local checks

Nothing here boots the OS (only CI can). These are the quick checks that catch most slips:

```sh
node tests/gauge-logic.test.mjs                       # panel gauge thresholds/messages
/usr/bin/python3.12 -I tests/store-protected-test.py   # Store never removes system packages (helper + GUI lock)
/usr/bin/python3.12 -I tests/store-extras-test.py       # per-user Flatpak scope/jobs + Romanian apt extras (Store + helper)
node tests/update-logic.test.mjs                      # "updates are ready" notification text + 24 h rule
/usr/bin/python3.12 -I tests/welcome-accent-test.py # Bun venit: accent block in gtk.css/gtk-dark.css, contrast, light Oala palette, extension switches loader
for t in soup break theme; do node tests/$t-logic.test.mjs; done   # Bors extension: soup events, Pauza de ciorbă, day/night look
glib-compile-schemas --strict --dry-run overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas   # extension settings schema
python3 -I -m py_compile overlay/usr/bin/ciorba-store overlay/usr/bin/ciorba-welcome \
        overlay/usr/lib/ciorba/*.py artwork/*.py build/ci/boot-test.py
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
CIORBA_WELCOME_LIVE=1 CIORBA_PREVIEW_DIR=/tmp/art/usr/share/ciorba-welcome/previews \
  xvfb-run -a /usr/bin/python3.12 overlay/usr/bin/ciorba-welcome
```
