#!/usr/bin/env python3
"""Give stock GNOME apps their CiorbaOS names without touching package files.

For each app below we copy its .desktop file to /usr/local/share/applications
(which comes *before* /usr/share/applications in XDG_DATA_DIRS, so it wins),
and replace Name / GenericName. The old name is kept as a keyword, so searching
for "Files" or "Terminal" in the overview still finds Cămara and Oala.

Safe to run any number of times; it runs after every apt/dpkg operation so the
copies follow package updates.
"""
import os
import re
import sys

SRC = "/usr/share/applications"
DST = "/usr/local/share/applications"

# desktop file : (Name, GenericName, extra keywords)
RENAMES = {
    "org.gnome.Nautilus.desktop":      ("Cămara", "Files", "files;folders;file manager;nautilus;pantry"),
    "org.gnome.Terminal.desktop":      ("Oala", "Terminal", "terminal;shell;console;command line;pot"),
    "org.gnome.TextEditor.desktop":    ("Lingura", "Text Editor", "text;editor;notepad;spoon"),
    "org.gnome.Settings.desktop":      ("Condimente", "Settings", "settings;preferences;control center;config;seasoning"),
    "org.gnome.SystemMonitor.desktop": ("Cuptor", "System Monitor", "task manager;processes;cpu;memory;oven"),
    "org.gnome.Epiphany.desktop":      ("Gustă", "Web Browser", "web;browser;internet;epiphany;taste"),
    "org.gnome.Calculator.desktop":    ("Abac", "Calculator", "calculator;math;abacus"),
    "org.gnome.Evince.desktop":        ("Rețetar", "Document Viewer", "pdf;documents;reader;evince;recipe book"),
    "org.gnome.eog.desktop":           ("Vitrina", "Image Viewer", "images;photos;pictures;viewer;eog;display cabinet"),
    "org.gnome.DiskUtility.desktop":   ("Frigider", "Disks", "disks;partitions;drives;usb;format;fridge"),
    "org.gnome.FileRoller.desktop":    ("Borcan", "Archive Manager", "zip;tar;archive;compress;extract;jar"),
    "org.gnome.Totem.desktop":         ("Televizorul", "Videos", "video;movies;player;media;totem;television"),
    "org.gnome.tweaks.desktop":        ("Mirodenii", "Tweaks", "tweaks;customize;appearance;fonts;spices"),
    "kitty.desktop":                   ("Oala Deluxe", "Terminal (shows images)", "terminal;kitty;images;gpu;shell;pot"),
    "org.gnome.Logs.desktop":          ("Caiet de Bucătărie", "Logs", "logs;journal;system log;diagnostics"),
}

GROUP = re.compile(r"^\[(.+)\]\s*$")
DROP = re.compile(r"^(Name|GenericName)(\[[^\]]*\])?=")
KEYWORDS = re.compile(r"^Keywords=(.*)$")


def convert(text, name, generic, extra):
    out, group, seen_kw = [], None, False
    for line in text.splitlines():
        m = GROUP.match(line)
        if m:
            group = m.group(1)
            out.append(line)
            if group == "Desktop Entry":
                out.append(f"Name={name}")
                out.append(f"GenericName={generic}")
            continue
        if group == "Desktop Entry":
            if DROP.match(line):
                if line.startswith("Name=") and not any(l.startswith("X-Ciorba-Original-Name=") for l in out):
                    out.append("X-Ciorba-Original-Name=" + line.split("=", 1)[1])
                continue
            k = KEYWORDS.match(line)
            if k:
                seen_kw = True
                existing = k.group(1).rstrip(";")
                out.append("Keywords=" + (existing + ";" if existing else "") + extra + ";")
                continue
        out.append(line)
    if not seen_kw:
        # add Keywords inside the main group (right after the header block we created)
        for i, l in enumerate(out):
            if l.startswith("GenericName="):
                out.insert(i + 1, f"Keywords={extra};")
                break
    return "\n".join(out) + "\n"


def main():
    os.makedirs(DST, exist_ok=True)
    changed = 0
    for fname, (name, generic, extra) in RENAMES.items():
        src = os.path.join(SRC, fname)
        if not os.path.isfile(src):
            continue
        with open(src, encoding="utf-8") as f:
            new = convert(f.read(), name, generic, extra)
        dst = os.path.join(DST, fname)
        old = None
        if os.path.exists(dst):
            with open(dst, encoding="utf-8") as f:
                old = f.read()
        if old != new:
            with open(dst, "w", encoding="utf-8") as f:
                f.write(new)
            changed += 1
    if changed and os.path.exists("/usr/bin/update-desktop-database"):
        os.system("update-desktop-database -q /usr/local/share/applications 2>/dev/null")
    return 0


if __name__ == "__main__":
    sys.exit(main())
