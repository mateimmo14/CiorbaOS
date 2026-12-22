#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Checks for artwork/appicons.py: every icon is well-formed SVG, the XFCE icon names are present,
aliases reuse one drawing, and no two different drawings share an SVG id (the contact sheet puts
them all in one document).

  python3 tests/appicons-test.py
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "artwork"))
import appicons  # noqa: E402

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)
        print("FAIL:", msg)


# Icon= values of the packaged .desktop files in Ubuntu 24.04 (noble), checked by hand from the debs.
XFCE_ICON_NAMES = {
    "org.xfce.thunar": "thunar",
    "org.xfce.terminal": "xfce4-terminal",
    "org.xfce.mousepad": "mousepad",
    "org.xfce.ristretto": "ristretto",
    "org.xfce.taskmanager": "xfce4-taskmanager",
    "org.xfce.screenshooter": "xfce4-screenshooter",
    "org.xfce.settings.manager": "xfce4-settings",
    "galculator": "galculator",
    "mpv": "mpv",
    "blueman": "blueman",
    "multimedia-volume-control": "pavucontrol",
    "xfce4-clipman-plugin": "xfce4-clipman-plugin",
}
for name in XFCE_ICON_NAMES:
    check(name in appicons.APP_ICONS, f"XFCE icon name {name} missing from APP_ICONS")

# New glyphs: each must be a distinct drawing, not an alias.
NEW = ("screenshot", "tray", "volume", "bluetooth")
new_fns = [getattr(appicons, n) for n in NEW]
check(len({f for f in new_fns}) == len(NEW), "new glyphs are not distinct functions")
for name in ("org.xfce.screenshooter", "xfce4-clipman-plugin", "multimedia-volume-control", "blueman"):
    check(appicons.APP_ICONS.get(name) in new_fns, f"{name} should use its own new glyph")

# Aliases: the reused glyphs point at the existing drawing, so mpv shares the Totem tile.
check(appicons.APP_ICONS["mpv"] is appicons.APP_ICONS["org.gnome.Totem"], "mpv must reuse the Televizorul glyph")
check(appicons.APP_ICONS["org.xfce.thunar"] is appicons.APP_ICONS["org.gnome.Nautilus"], "thunar must reuse Cămara")
check(appicons.APP_ICONS["galculator"] is appicons.APP_ICONS["org.gnome.Calculator"], "galculator must reuse Abac")

# Our own launchers in the app grid use a tile of the family, by their own icon name.
import glob  # noqa: E402

for path in glob.glob(os.path.join(ROOT, "overlay/usr/share/applications/os.ciorba.*.desktop")):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    ident = os.path.basename(path)[:-len(".desktop")]
    if "NoDisplay=true" in text or ident in ("os.ciorba.Store", "os.ciorba.Welcome", "os.ciorba.Radio"):
        continue  # logo badges made by generate.py / Radio's own PNGs
    check(f"\nIcon={ident}\n" in text, f"{ident}: Icon= must be {ident}")
    check(ident == "os.ciorba.About" or ident in appicons.APP_ICONS, f"{ident}: no drawing in APP_ICONS")
ET.fromstring(appicons.brand_badge("about", "0 0 1 1", ""))

# Every drawing is a standalone, well-formed SVG with unique ids inside itself.
SVG_NS = "{http://www.w3.org/2000/svg}"
ids_by_fn = {}
for name, fn in appicons.APP_ICONS.items():
    svg = fn()
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        check(False, f"{name}: not well-formed XML ({e})")
        continue
    check(root.tag == SVG_NS + "svg", f"{name}: root element is not svg")
    ids = re.findall(r'\bid="([^"]+)"', svg)
    check(len(ids) == len(set(ids)), f"{name}: duplicate ids inside one icon")
    ids_by_fn.setdefault(fn, set()).update(ids)

# Different drawings must not share an id: the contact sheet is one document.
fns = list(ids_by_fn)
for i, a in enumerate(fns):
    for b in fns[i + 1:]:
        clash = ids_by_fn[a] & ids_by_fn[b]
        check(not clash, f"{a.__name__} and {b.__name__} share SVG ids {sorted(clash)}")

# The sheet builds and holds one tile per icon name.
sheet = appicons.sheet_svg(64)
check(sheet.count('viewBox="0 0 512 512"') == len(appicons.APP_ICONS), "sheet does not hold every icon once")
ET.fromstring(sheet)

if fails:
    print(f"{len(fails)} failure(s)")
    sys.exit(1)
print(f"appicons: {len(appicons.APP_ICONS)} icons ok")
