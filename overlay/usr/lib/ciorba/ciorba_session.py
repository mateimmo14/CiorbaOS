# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Which desktop this is, and how to tell XFCE about the theme and the wallpaper. Stdlib only.

Decide what to show by session(), never by "is the Bors schema installed": with both desktops installed the
schemas also exist inside a Polonic session.

XFCE does not mirror gsettings, so on Polonic a look change is written to gsettings (by the caller) AND to
xfconf (here). Nothing in this module raises; the writers return False when xfconf could not be changed.
"""
import os
import re
import subprocess

EDITION_FILE = "/etc/ciorba/edition"  # one line, DESKTOP=polonic; no file means bors
TIMEOUT = 3  # seconds per command
_NAMES = {"bors": "Bors Desktop", "polonic": "Polonic Desktop"}
_DESKTOP = "xfce4-desktop"
# Properties of xfdesktop 4.18 that hold a wallpaper: one per monitor and workspace, and the per-monitor fallback.
_WALLPAPER_PROPERTY = re.compile(r"/backdrop/screen0/monitor[^/]+/(workspace\d+/last-image|image-path)")
# `xrandr --listmonitors`: " 0: +*HDMI-1 1920/510x1080/290+0+0  HDMI-1"
_MONITOR_LINE = re.compile(r"\s*(\d+):\s+\+?\*?(.+?)\s+\d+/\d+x\d+/\d+\+-?\d+\+-?\d+")


def session():
    """"bors", "polonic" or "other": the running session, not what is installed."""
    name = os.environ.get("DESKTOP_SESSION", "")
    if name in ("bors", "bors-xorg"):
        return "bors"
    if name == "polonic":
        return "polonic"
    current = os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")
    if "Bors" in current:
        return "bors"
    if "XFCE" in current:
        return "polonic"
    return "other"


def edition(path=EDITION_FILE):
    """"bors" or "polonic": what the ISO was. Anything missing, unreadable or unknown is "bors"."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read(4096).splitlines()
    except (OSError, UnicodeError, ValueError):
        return "bors"
    return "polonic" if "DESKTOP=polonic" in (line.strip() for line in lines) else "bors"


def desktop_name():
    """"Bors Desktop" or "Polonic Desktop" for headers; outside both sessions, the edition's name."""
    current = session()
    return _NAMES[current if current in _NAMES else edition()]


def _run(*argv):
    """stdout of a command, or None when it is missing, fails or hangs."""
    try:
        done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
                              errors="surrogateescape", timeout=TIMEOUT)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def _set(channel, prop, value):
    # -n -t string creates a missing property and is accepted for an existing one.
    return _run("xfconf-query", "-c", channel, "-p", prop, "-n", "-t", "string", "-s", value) is not None


def apply_theme(gtk, icons, dark):
    """Set the GTK theme, icon theme and xfwm4 theme (same name as `gtk`) in xfconf; True when all were set.

    `dark` changes nothing here: XFCE has no colour-scheme setting and the theme name ("Ciorba-dark") already
    says it. The caller writes color-scheme to gsettings for libadwaita apps."""
    if not (gtk and icons):
        return False
    return (_set("xsettings", "/Net/ThemeName", gtk)
            and _set("xsettings", "/Net/IconThemeName", icons)
            and _set("xfwm4", "/general/theme", gtk))


def current_theme():
    """The GTK theme name xfconf has, or None when unknown."""
    return (_run("xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName") or "").strip() or None


def _monitors():
    """[(index, name as xfdesktop spells it)] of the active monitors; [] when xrandr cannot say."""
    out = []
    for line in (_run("xrandr", "--listmonitors") or "").splitlines():
        found = _MONITOR_LINE.match(line)
        if found:
            # xfdesktop uses GDK's monitor model (the RandR monitor name) without spaces or tabs.
            out.append((int(found[1]), "".join(found[2].split())))
    return out


def _wallpaper_properties():
    """The wallpaper properties that already exist, or None when xfconf cannot be read."""
    listing = _run("xfconf-query", "-c", _DESKTOP, "-l")
    if listing is None:
        return None
    return [line for line in listing.splitlines() if _WALLPAPER_PROPERTY.fullmatch(line)]


def apply_wallpaper(path):
    """Show the local image `path` on every monitor and workspace; True when every value was written."""
    try:
        path = os.fspath(path)
        if not (isinstance(path, str) and os.path.isabs(path) and os.path.isfile(path)):
            return False
    except (TypeError, ValueError):
        return False
    existing = _wallpaper_properties()
    if existing is None:
        return False
    wanted = dict.fromkeys(existing)  # ordered, without duplicates
    wanted["/backdrop/screen0/monitor0/image-path"] = None
    for index, name in _monitors():  # a fresh profile has no per-monitor values yet
        wanted[f"/backdrop/screen0/monitor{index}/image-path"] = None
        wanted[f"/backdrop/screen0/monitor{name}/workspace0/last-image"] = None
    return all(_set(_DESKTOP, prop, path) for prop in wanted)


def current_wallpaper():
    """The image the first monitor shows, or None when unknown."""
    existing = _wallpaper_properties()
    if existing is None:
        return None
    candidates = [f"/backdrop/screen0/monitor{name}/workspace0/last-image" for _index, name in _monitors()]
    candidates += sorted(p for p in existing if p.endswith("/last-image"))
    candidates.append("/backdrop/screen0/monitor0/image-path")
    for prop in candidates:
        if prop in existing:
            value = _run("xfconf-query", "-c", _DESKTOP, "-p", prop)
            value = value.removesuffix("\n") if value else ""
            return value if os.path.isabs(value) else None
    return None


def same_file(a, b):
    """True when two paths name the same file, following symlinks (default-*.jpg -> the release pair).
    None on either side never matches."""
    if not a or not b:
        return False
    return os.path.realpath(a) == os.path.realpath(b)


def apply_wallpaper_of_look(dark, light_path, dark_path, defaults=()):
    """Polonic shows a single wallpaper and gsettings remembers a light/dark pair: show the one for `dark`.
    A picture that is neither in the pair nor in `defaults` (what a new profile shows) was chosen in the
    desktop's own settings, and stays."""
    shown = current_wallpaper()
    if shown is not None and not any(same_file(shown, path) for path in (light_path, dark_path, *defaults)):
        return False
    return apply_wallpaper(dark_path if dark else light_path)
