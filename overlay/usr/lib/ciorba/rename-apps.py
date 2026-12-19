#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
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
    "org.gnome.Nautilus.desktop":      ("Cămara", "Fișiere", "files;folders;file manager;nautilus;pantry;fișiere;foldere;dosare;manager de fișiere"),
    "org.gnome.TextEditor.desktop":    ("Lingura", "Editor de text", "text;editor;notepad;spoon;notițe;scris"),
    "org.gnome.Settings.desktop":      ("Setări de sistem", "Setări", "settings;preferences;control center;config;system settings;wifi;display;sound;setări;preferințe;configurare;condimente"),
    "org.gnome.SystemMonitor.desktop": ("Cuptor", "Monitor de sistem", "task manager;processes;cpu;memory;oven;procese;procesor;memorie;temperatură"),
    "org.gnome.Epiphany.desktop":      ("Gustă", "Browser web", "web;browser;internet;epiphany;taste;navigator;navigare"),
    "org.gnome.Calculator.desktop":    ("Abac", "Calculator", "calculator;math;abacus;calcule;matematică"),
    "org.gnome.Evince.desktop":        ("Rețetar", "Vizualizator de documente", "pdf;documents;reader;evince;recipe book;documente;citire"),
    "org.gnome.eog.desktop":           ("Vitrina", "Vizualizator de imagini", "images;photos;pictures;viewer;eog;display cabinet;imagini;fotografii;poze"),
    "org.gnome.DiskUtility.desktop":   ("Frigider", "Discuri", "disks;partitions;drives;usb;format;fridge;discuri;partiții;formatare"),
    "org.gnome.FileRoller.desktop":    ("Borcan", "Manager de arhive", "zip;tar;archive;compress;extract;jar;arhive;comprimare;extragere"),
    "org.gnome.Totem.desktop":         ("Televizorul", "Videoclipuri", "video;movies;player;media;totem;television;filme;redare"),
    "org.gnome.tweaks.desktop":        ("Mirodenii", "Ajustări", "tweaks;customize;appearance;fonts;spices;ajustări;personalizare;aspect;fonturi"),
    "kitty.desktop":                   ("Oala", "Terminal", "terminal;shell;console;command line;kitty;pot;consolă;linie de comandă;imagini"),
    "org.gnome.Logs.desktop":          ("Caiet de Bucătărie", "Jurnale", "logs;journal;system log;diagnostics;jurnale;diagnosticare"),
    "org.gnome.DejaDup.desktop":       ("Murături", "Copii de rezervă", "backup;backups;restore;deja dup;déjà dup;pickles;preserves;copie de rezervă;copii de rezervă;restaurare;salvare;arhivare;recuperare fișiere"),
    "software-properties-drivers.desktop": ("Drivere", "Drivere pentru placa video și Wi-Fi", "drivers;additional drivers;nvidia;amd;wifi;wi-fi;wireless;broadcom;realtek;graphics;gpu;proprietary;firmware;drivere;driver;placă video;placa video;rețea fără fir;wifi nu merge"),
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
            # the app was removed (Ciorba Store, apt): do not leave a launcher that points nowhere
            stale = os.path.join(DST, fname)
            try:
                with open(stale, encoding="utf-8") as f:
                    ours = "X-Ciorba-Original-Name=" in f.read()
                if ours:
                    os.remove(stale)
                    changed += 1
            except OSError:
                pass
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
            os.chmod(dst, 0o644)  # a strict root umask must not hide the launcher from normal users
            changed += 1
    if changed and os.path.exists("/usr/bin/update-desktop-database"):
        os.system("update-desktop-database -q /usr/local/share/applications 2>/dev/null")
    return 0


if __name__ == "__main__":
    sys.exit(main())
