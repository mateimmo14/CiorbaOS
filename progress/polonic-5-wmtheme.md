# Polonic task 5: xfwm4 theme (design 6.3 + task 5)
Status: DONE, not committed (branch feature/polonic, working tree).
Files: overlay/usr/lib/ciorba/ciorba-theme-build.py (xfwm4 section added), NOTICE.md (one bullet),
tests/xfwm4-theme-test.py (new, passes).

What it does: Yaru[-dark]/xfwm4 -> Ciorba[-dark]/xfwm4. Title grey mapped to the GTK3 headerbar colours read from
gtk-extra-3.0-{light,dark}.css; themerc text colours (>=4.5:1); close hover = tomato, pressed = paprika.
Pure-Python PNG (no GdkPixbuf). All-or-nothing fallback to plain Yaru; no Yaru xfwm4 -> silent skip.

Facts: noble yaru-theme-gtk 24.04.2-0ubuntu1; only Yaru/Yaru-dark have xfwm4; PNG only; Yaru uses NO accent there;
GPL-3.0+. ciorba-themes deps do not pull gir1.2-gdkpixbuf-2.0 or python3-gi.
Source: https://archive.ubuntu.com/ubuntu/pool/main/y/yaru-theme/yaru-theme-gtk_24.04.2-0ubuntu1_all.deb
Verified: run on real Yaru files, mock title bars looked at, two runs byte-identical.
Untested: real xfwm4 session, the chroot build and the postinst.
Noticed, not fixed: on package upgrade the script re-copies Yaru-red's index.theme over the one setup.sh writes.
Next: nothing for this task.
