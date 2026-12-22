#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""Checks for ciorba_session: session and edition detection, and the xfconf adapter against a fake
xfconf-query and xrandr. Stdlib only; runs on macOS and Linux, needs no XFCE."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "overlay/usr/lib/ciorba"))
import ciorba_session as cs  # noqa: E402

# Behaves like xfconf-query 4.18 for list, get and set; state and the call log are files next to it.
FAKE_XFCONF = r'''
import json, sys, time
from pathlib import Path
here = Path(__file__).resolve().parent
args = sys.argv[1:]
with open(here / "calls", "a") as log:
    log.write(json.dumps(args) + "\n")
state = json.loads((here / "state").read_text())
mode = state.get("mode", "ok")
if mode == "hang":
    time.sleep(30)
if mode == "error":
    sys.exit("Failed to init libxfconf")
opts, i, create = {}, 0, False
while i < len(args):
    if args[i] == "-n":
        create = True
    elif args[i] == "-l":
        opts["-l"] = True
    else:
        opts[args[i]] = args[i + 1]
        i += 1
    i += 1
channel = state["channels"].setdefault(opts["-c"], {})
if "-l" in opts:
    print("\n".join(sorted(channel)) if channel else 'Channel "%s" contains no properties.' % opts["-c"])
    sys.exit(0)
prop = opts["-p"]
if "-s" not in opts:
    if prop not in channel:
        sys.exit("Property does not exist")
    print(channel[prop])
    sys.exit(0)
if prop == state.get("readonly"):
    sys.exit("Failed to set property")
if prop not in channel and not (create and opts.get("-t")):
    sys.exit("Property does not exist. Use the --create option")
channel[prop] = opts["-s"]
(here / "state").write_text(json.dumps(state))
'''

tmp = tempfile.TemporaryDirectory()
base = Path(tmp.name)
bindir = base / "bin"
bindir.mkdir()


def fake(name, body):
    script = bindir / name
    script.write_text(f"#!{sys.executable} -I\n{body}")
    script.chmod(0o755)


def reset(channels=None, **extra):
    (bindir / "state").write_text(json.dumps({"channels": channels or {}, **extra}))
    (bindir / "calls").write_text("")


def channel(name):
    return json.loads((bindir / "state").read_text())["channels"].get(name, {})


def calls():
    return [json.loads(line) for line in (bindir / "calls").read_text().splitlines()]


def monitors(*names):
    lines = [f"Monitors: {len(names)}"]
    lines += [f" {i}: +{'*' if i == 0 else ''}{n} 1920/510x1080/290+{1920 * i}+0  {n}" for i, n in enumerate(names)]
    fake("xrandr", f"import sys\nassert sys.argv[1:] == ['--listmonitors']\nprint({chr(10).join(lines)!r})\n")


def env(desktop_session=None, current=None):
    for key, value in (("DESKTOP_SESSION", desktop_session), ("XDG_CURRENT_DESKTOP", current)):
        os.environ.pop(key, None)
        if value is not None:
            os.environ[key] = value


# --- session ---------------------------------------------------------------------------------------------
for desktop_session, current, expected in (
        ("bors", "Bors:ubuntu:GNOME", "bors"), ("bors-xorg", None, "bors"), ("polonic", "XFCE", "polonic"),
        ("polonic", "Bors:ubuntu:GNOME", "polonic"), ("bors", "XFCE", "bors"),  # DESKTOP_SESSION wins
        (None, "Bors:ubuntu:GNOME", "bors"), (None, "XFCE", "polonic"), ("xfce", "XFCE", "polonic"),
        ("ubuntu", "ubuntu:GNOME", "other"), (None, "KDE", "other"), (None, "NOTXFCE", "other"),
        (None, None, "other"), ("", "", "other")):
    env(desktop_session, current)
    assert cs.session() == expected, (desktop_session, current, cs.session())

# --- edition ---------------------------------------------------------------------------------------------
edition_file = base / "edition"
assert cs.edition(edition_file) == "bors"  # missing
for content, expected in (("DESKTOP=polonic\n", "polonic"), ("# x\n DESKTOP=polonic \r\n", "polonic"),
                          ("DESKTOP=bors\n", "bors"), ("DESKTOP=kde\n", "bors"), ("polonic\n", "bors"),
                          ("DESKTOP=polonicx\n", "bors"), ("", "bors")):
    edition_file.write_text(content)
    assert cs.edition(edition_file) == expected, content
edition_file.write_bytes(b"\xff\xfe\x00")
assert cs.edition(edition_file) == "bors"
assert cs.edition(base) == "bors"  # a directory: unreadable

env("polonic")
assert cs.desktop_name() == "Polonic Desktop"
env("bors")
assert cs.desktop_name() == "Bors Desktop"
env()
assert cs.desktop_name() == {"bors": "Bors Desktop", "polonic": "Polonic Desktop"}[cs.edition()]

# --- xfconf adapter --------------------------------------------------------------------------------------
os.environ["PATH"] = str(bindir)
image = base / "Fundal de seară.jpg"
image.write_bytes(b"x")
picture = str(image)

# nothing installed
assert cs.apply_theme("Ciorba", "Ciorba", False) is False
assert cs.apply_wallpaper(picture) is False
assert cs.current_wallpaper() is None and cs.current_theme() is None

fake("xfconf-query", FAKE_XFCONF)

# theme: one property exists, two are missing and must be created
reset({"xsettings": {"/Net/ThemeName": "Greybird"}})
assert cs.apply_theme("Ciorba-dark", "Ciorba", True) is True
assert channel("xsettings") == {"/Net/ThemeName": "Ciorba-dark", "/Net/IconThemeName": "Ciorba"}
assert channel("xfwm4") == {"/general/theme": "Ciorba-dark"}
assert cs.current_theme() == "Ciorba-dark"
assert calls()[0] == ["-c", "xsettings", "-p", "/Net/ThemeName", "-n", "-t", "string", "-s", "Ciorba-dark"]
assert cs.apply_theme("", "Ciorba", True) is False and cs.apply_theme("Ciorba", None, False) is False
reset(readonly="/general/theme")
assert cs.apply_theme("Ciorba", "Ciorba", False) is False

# wallpaper on a fresh profile with two monitors
monitors("eDP-1", "HDMI-1")
prefix = "/backdrop/screen0/"
reset()
assert cs.apply_wallpaper(image) is True  # a Path works too
fresh = {prefix + p: picture for p in ("monitor0/image-path", "monitor1/image-path",
                                       "monitoreDP-1/workspace0/last-image", "monitorHDMI-1/workspace0/last-image")}
assert channel("xfce4-desktop") == fresh
assert cs.current_wallpaper() == picture

# existing values (also for unplugged monitors and other workspaces) change; other properties do not
old = {prefix + p: "/old.jpg" for p in ("monitor3/image-path", "monitorDP-2/workspace0/last-image",
                                        "monitoreDP-1/workspace1/last-image")}
other = {prefix + "monitoreDP-1/workspace0/image-style": "5", "/desktop-icons/style": "2"}
reset({"xfce4-desktop": {**old, **other}})
assert cs.apply_wallpaper(picture) is True
result = channel("xfce4-desktop")
assert all(result[p] == picture for p in [*old, *fresh])
assert all(result[p] == value for p, value in other.items())
written = [c[3] for c in calls() if "-s" in c]
assert len(written) == len(set(written))

# monitor names lose their spaces, as in xfdesktop
monitors("My Screen")
reset()
assert cs.apply_wallpaper(picture) is True
assert prefix + "monitorMyScreen/workspace0/last-image" in channel("xfce4-desktop")

# no xrandr: existing values and the monitor0 fallback are still written
(bindir / "xrandr").unlink()
reset({"xfce4-desktop": {prefix + "monitorVirtual-1/workspace0/last-image": "/old.jpg"}})
assert cs.apply_wallpaper(picture) is True
assert set(channel("xfce4-desktop").values()) == {picture} and len(channel("xfce4-desktop")) == 2
assert cs.current_wallpaper() == picture

# readers
reset()
assert cs.current_wallpaper() is None
reset({"xfce4-desktop": {prefix + "monitor0/image-path": "/a.jpg"}})
assert cs.current_wallpaper() == "/a.jpg"
monitors("eDP-1", "HDMI-1")
reset({"xfce4-desktop": {prefix + "monitorHDMI-1/workspace0/last-image": "/b.jpg",
                         prefix + "monitorDP-9/workspace0/last-image": "/c.jpg"}})
assert cs.current_wallpaper() == "/b.jpg"

# the wallpaper of a look: from the saved pair, unless the desktop shows a picture of the user's own
light, dark, default, link = (base / name for name in ("zi.jpg", "seara.jpg", "implicit.jpg", "legatura.jpg"))
for path in (light, dark, default):
    path.write_bytes(b"x")
link.symlink_to(dark)
for shown, want_dark, expected in ((dark, False, light), (light, True, dark), (link, False, light),
                                   (default, True, dark), (image, True, image)):
    reset({"xfce4-desktop": {prefix + "monitor0/image-path": str(shown)}})
    assert cs.apply_wallpaper_of_look(want_dark, str(light), str(dark), [str(default)]) is (expected != image)
    assert set(channel("xfce4-desktop").values()) == {str(expected)}, shown
assert cs.apply_wallpaper_of_look(True, None, None) is False
assert cs.same_file(link, dark) and not cs.same_file(None, None)

# only absolute paths of existing files; nothing is run otherwise
reset()
os.chdir(base)
for bad in (image.name, image.as_uri(), str(base), str(base / "missing.jpg"), "", None, 7, b"/etc/hosts",
            "/a\0b"):
    assert cs.apply_wallpaper(bad) is False, bad
assert calls() == []

# failures
reset(mode="error")
assert cs.apply_wallpaper(picture) is False and cs.apply_theme("Ciorba", "Ciorba", False) is False
assert cs.current_wallpaper() is None
reset(readonly=prefix + "monitor0/image-path")
assert cs.apply_wallpaper(picture) is False

# a hang is cut off and nothing else is tried
reset(mode="hang")
cs.TIMEOUT = 1
for operation in (lambda: cs.apply_theme("Ciorba", "Ciorba", False), lambda: cs.apply_wallpaper(picture)):
    (bindir / "calls").write_text("")
    started = time.monotonic()
    assert operation() is False
    assert time.monotonic() - started < 10 and len(calls()) == 1

os.chdir(ROOT)
tmp.cleanup()
print("session tests passed")
