# Task 3: session library (Polonic)
Status: researching upstream behaviour, no repo file written yet.

Scope (only these): overlay/usr/lib/ciorba/ciorba_session.py, tests/session-test.py (stdlib, fake xfconf-query).
API: session(), edition(path), desktop_name(), apply_theme(gtk, icons, dark), apply_wallpaper(path), current_wallpaper() reader for ciorba_look.

Key facts
- xfconf-query: new property needs -n -t TYPE -s V; -n -t also works on an existing one. Failure exits 1; `-c CH -l` lists names, exit 0 even if empty.
  https://gitlab.xfce.org/xfce/xfconf/-/raw/xfconf-4.18.3/xfconf-query/main.c
- xfdesktop: /backdrop/screen0/monitor<NAME>/workspace<N>/last-image, NAME = gdk_monitor_get_model() with spaces/tabs removed; monitor<index> if no model. Falls back to monitor<index>/image-path.
  https://gitlab.xfce.org/xfce/xfdesktop/-/raw/xfdesktop-4.18.1/src/xfce-workspace.c

Next: confirm GTK3 X11 model = xrandr output name; write module (discover monitors with `xrandr --query`) and tests.
Untested: everything.
