# Task 2: Polonic session files (design section 11, task 2)

Status: research in progress, no repo files written yet.

Owns (all under overlay/): usr/share/xsessions/polonic.desktop, etc/xdg/xdg-polonic/**,
etc/X11/Xsession.d/56ciorba-polonic, usr/share/lightdm/**,
usr/share/glib-2.0/schemas/91_ciorba-polonic.gschema.override, usr/lib/ciorba/polonic/**,
tests/polonic-config-test.py. Spec: design sections 3.1, 6.1-6.3, 6.6.

Done: read design; noble .debs unpacked locally (xfce4 4.18.x, whisker 2.8.3, terminal 1.1.3).
Next: fetch upstream sources from http://archive.ubuntu.com/ubuntu/pool/universe/ and check every
key name, then write files, then the test.

Facts:
- Packaged panel default is /etc/xdg/xfce4/panel/default.xml (xfce4-panel 4.18.4), channel xfce4-panel, configver 2.
- Keyboard shortcut defaults ship outside xfce4-panel/session (check libxfce4ui-common).
- Menu icon candidate: ciorba-logo (hicolor, from artwork/generate.py).

Untested: everything.
