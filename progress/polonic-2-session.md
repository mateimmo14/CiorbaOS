# Task 2: Polonic session files (design section 11, task 2)

Status: DONE (uncommitted, in the owner's local feature/polonic checkout). Static checks pass; nothing booted.

Files: overlay/usr/share/xsessions/polonic.desktop, overlay/etc/xdg/xdg-polonic/** (xfconf XML, panel,
whisker defaults.rc, helpers.rc, Thunar uca.xml, mimeapps.list, 2 autostart entries),
overlay/etc/X11/Xsession.d/56ciorba-polonic, overlay/usr/share/lightdm/** (2),
overlay/usr/share/glib-2.0/schemas/91_ciorba-polonic.gschema.override,
overlay/usr/lib/ciorba/polonic/update-notify, tests/polonic-config-test.py (passes on macOS).

Follow-ups for other tasks:
- Add `xcape` to build/packages-polonic.list and ciorba-desktop-polonic Depends (Super tap opens the menu).
- Depends should also name xfce4-xkb-plugin, xfce4-screenshooter, xfce4-appfinder, thunar-volman.
- Terminal colours are in xfconf channel xfce4-terminal (look-sync must write there, not terminalrc).
- packages.py still takes usr/share/xsessions whole (design 3.1).
- Whisker ro catalog lacks "Search the Web" and "Search for Files" (translations task).

Untested until a booted system: panel layout, theme, wallpaper, shortcuts, xcape, LightDM, notification.
