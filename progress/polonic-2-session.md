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

## Follow-ups (done, uncommitted): touchpads and xcape
- New: overlay/usr/share/X11/xorg.conf.d/60-ciorba-polonic-touchpad.conf (tap, natural scroll, off while typing).
- New: overlay/usr/lib/ciorba/polonic/touchpad-setup + xdg-polonic/autostart/ciorba-polonic-touchpad.desktop.
  Why: xfce4-settings 4.18 cannot save "natural scrolling off" unless a value is already stored in the
  xfconf channel "pointers" (dialogs/mouse-settings/main.c, mouse_settings_device_save). Needs xinput.
- xcape added to build/packages-polonic.list. Both tests pass.
- For the package split: own usr/share/X11/xorg.conf.d/60-ciorba-polonic-touchpad.conf; Depends add xinput.
- Untested: everything on a real touchpad.
