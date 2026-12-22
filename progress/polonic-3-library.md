# Task 3: session library (Polonic)
Status: DONE (not committed by this agent; files are in the working tree on feature/polonic).

Files: overlay/usr/lib/ciorba/ciorba_session.py (new), tests/session-test.py (new).

API
- session() -> "bors" | "polonic" | "other"
- edition(path="/etc/ciorba/edition") -> "bors" | "polonic"
- desktop_name() -> "Bors Desktop" | "Polonic Desktop" (outside both sessions: edition's name)
- apply_theme(gtk, icons, dark) -> bool (xfconf only; dark unused; caller writes gsettings)
- apply_wallpaper(path) -> bool
- current_wallpaper() -> path | None (for ciorba_look.current_wallpaper_path on Polonic)
No current_theme(): ciorba_look never reads the theme.

Check: `python3 tests/session-test.py` passes on macOS (fake xfconf-query and xrandr).

Key facts
- xfconf-query: -n -t string -s creates or updates; failure exit 1; -l exit 0 even if empty.
  https://gitlab.xfce.org/xfce/xfconf/-/raw/xfconf-4.18.3/xfconf-query/main.c
- xfdesktop property monitor<NAME> = GDK model minus spaces/tabs; fallback monitor<index>/image-path.
  https://gitlab.xfce.org/xfce/xfdesktop/-/raw/xfdesktop-4.18.1/src/xfce-workspace.c
- GTK3 model = RandR monitor name = what `xrandr --listmonitors` prints (x11-xserver-utils, a dependency of xorg).
  https://gitlab.gnome.org/GNOME/gtk/-/raw/3.24.41/gdk/x11/gdkscreen-x11.c
  https://gitlab.freedesktop.org/xorg/app/xrandr/-/raw/xrandr-1.5.2/xrandr.c

Next (other tasks): tasks 9/10 import it; the module must be shipped next to ciorba_look.py (task 8 packaging).
Untested: any real XFCE session, live redraw by xfdesktop/xfsettingsd, real monitor names.
