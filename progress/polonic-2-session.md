# Task 2: Polonic session files (design section 11, task 2)

Status: key research done, now writing files under overlay/.

Owns (all under overlay/): usr/share/xsessions/polonic.desktop, etc/xdg/xdg-polonic/**,
etc/X11/Xsession.d/56ciorba-polonic, usr/share/lightdm/**,
usr/share/glib-2.0/schemas/91_ciorba-polonic.gschema.override, usr/lib/ciorba/polonic/**,
tests/polonic-config-test.py. Spec: design sections 3.1, 6.1-6.3, 6.6.

Next: write config files, update-notify, test; run test.

Facts (checked in noble .debs and sources from http://archive.ubuntu.com/ubuntu/pool/universe/):
- xfce4-terminal 1.1.3 uses xfconf channel xfce4-terminal; terminalrc is only a one-time import. Ship XML.
- Panel: xfce4/panel/default.xml in a non-/etc/xdg dir is applied without asking. configver 2.
  Bottom full width: position p=8;x=0;y=0, length 100.
- Whisker 2.8.3 reads one defaults.rc (first in XDG_CONFIG_DIRS); search actions are appended, not replaced.
- Super key tap: bind nothing to Super_L; Xubuntu uses xcape (Super_L=Alt_L|Pause). xcape must be added to
  package list and package Depends (not owned by this task).
- Keyboard defaults ship in libxfce4ui-common.

Untested: everything.
