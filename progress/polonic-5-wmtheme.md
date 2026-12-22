# Polonic task 5: xfwm4 theme (design 6.3 + task 5)
Status: in progress (research done, no code yet). Branch feature/polonic.
Owned files: overlay/usr/lib/ciorba/ciorba-theme-build.py, NOTICE.md, tests/xfwm4-theme-test.py (new). Nothing else.

Done:
- Studied noble yaru-theme-gtk 24.04.2-0ubuntu1 (https://archive.ubuntu.com/ubuntu/pool/main/y/yaru-theme/yaru-theme-gtk_24.04.2-0ubuntu1_all.deb).

Key facts:
- Only Yaru and Yaru-dark have xfwm4/ (themerc + PNGs, no XPM/SVG); Yaru-red(-dark) has none, so copy from Yaru(-dark).
- PNGs are 8-bit, non-interlaced, colour types 0 (grey), 3 (palette+tRNS), 6 (RGBA).
- themerc: active/inactive_text_color and *_text_shadow_color differ light/dark.
- License GPL-3.0+ (package copyright, Files: *).
- ciorba-themes deps (python3, yaru-theme-gtk, gnome-session-canberra) do NOT pull gir1.2-gdkpixbuf-2.0 or python3-gi
  (checked in noble/noble-updates Packages). So: pure-Python PNG recolour with zlib. (The existing script's
  `from gi.repository import Gio` also has no declared python3-gi dep; installed via ciorba-gusturi normally.)

Next: implement PNG recolour + themerc rewrite, test, run on real Yaru files, look at mock title bars, NOTICE.md line.
Untested: everything (never on real xfwm4).
