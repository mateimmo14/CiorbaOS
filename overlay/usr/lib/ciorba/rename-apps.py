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
    "org.gnome.Settings.desktop":      ("Condimente", "Setări de sistem", "settings;preferences;control center;config;system settings;wifi;display;sound;setări;preferințe;configurare;condimente"),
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
    # 0.5: the rest of the grid (folders: /etc/dconf/db/local.d/10-ciorba-app-folders; icons: artwork/appicons.py)
    "yelp.desktop":                    ("Bunica", "Ajutor", "help;manual;documentation;docs;yelp;grandma;ajutor;manual;documentație;întrebări;cum fac"),
    "org.gnome.Extensions.desktop":    ("Ingrediente", "Extensii", "extensions;shell extensions;plugins;add-ons;ingredients;extensii;suplimente;module"),
    "software-properties-gtk.desktop": ("Piața", "Surse de programe și actualizări", "software;sources;updates;repositories;ppa;apt;mirror;market;surse;depozite;actualizări;programe;oglindă"),
    "gnome-language-selector.desktop": ("Limba", "Limbi și metode de scriere", "language;languages;language support;locale;input method;tongue;limbă;limbi;suport limbi;tastatură;diacritice"),
    "nm-connection-editor.desktop":    ("Robinetul", "Configurare avansată a rețelei", "network;connections;advanced network;vpn;wifi;ethernet;proxy;bridge;tap;rețea;conexiuni;avansat;rețea avansată"),
    "org.gnome.Characters.desktop":    ("Supă cu litere", "Caractere și emoji", "characters;emoji;symbols;unicode;special characters;alphabet soup;caractere;simboluri;diacritice"),
    "org.gnome.font-viewer.desktop":   ("Tăiței", "Fonturi", "fonts;font viewer;typeface;typography;noodles;fonturi;litere;scris"),
    "htop.desktop":                    ("Termometrul", "Procese în terminal (htop)", "htop;top;processes;task manager;terminal;thermometer;procese;procesor;memorie;terminal"),
}

# launchers whose stock icon name is a generic one other places use too (dialogs, panels): our copy
# points at a CiorbaOS-only icon name instead (drawn in artwork/appicons.py), so nothing else changes
ICONS = {
    "gnome-language-selector.desktop": "ciorba-limba",        # stock: preferences-desktop-locale
    "nm-connection-editor.desktop":    "ciorba-robinet",      # stock: preferences-system-network
}

# These stock Settings panels stay out of the grid and open directly from search.
PANEL_KEYWORDS = {
    "gnome-bluetooth-panel.desktop": "căști;boxă;asociere;împerechere",
    "gnome-sound-panel.desktop": "căști;boxă;difuzoare;microfon;ieșire audio;intrare audio",
}

# launchers hidden from the grid (copy with NoDisplay=true; the app itself keeps working)
HIDE = {
    # live session only: Calamares' own "Instalează sistemul" next to our "Instalează CiorbaOS",
    # which starts the same installer (ciorba-installer); one install button is enough
    "calamares.desktop",
}

GROUP = re.compile(r"^\[(.+)\]\s*$")
DROP = re.compile(r"^(Name|GenericName)(\[[^\]]*\])?=")
ICON = re.compile(r"^Icon=")
NODISPLAY = re.compile(r"^NoDisplay=")
KEYWORDS = re.compile(r"^(Keywords(?:\[ro(?:_RO)?\])?)=(.*)$")


def add_keywords(text, extra):
    """Append aliases to the default and Romanian keyword lists used by GNOME."""
    lines = text.splitlines()
    start = lines.index("[Desktop Entry]") + 1
    has_default = False
    for i in range(start, len(lines)):
        if GROUP.match(lines[i]):
            break
        match = KEYWORDS.match(lines[i])
        if match:
            key, existing = match.groups()
            has_default |= key == "Keywords"
            keywords = {}
            for keyword in filter(None, (existing + ";" + extra).split(";")):
                keywords.setdefault(keyword.casefold(), keyword)
            lines[i] = f"{key}=" + ";".join(keywords.values()) + ";"
    if not has_default:
        lines.insert(start, f"Keywords={extra};")
    return "\n".join(lines) + "\n"


def convert(text, name, generic, extra, icon=None):
    out, group = [], None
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
            if line == "Exec=gnome-control-center":
                line = "Exec=ciorba-settings"
            if icon and ICON.match(line):
                out.append(f"Icon={icon}")
                continue
        out.append(line)
    return add_keywords("\n".join(out), extra)


def add_panel_keywords(text, extra):
    # Use the same ownership marker as renamed launchers so uninstalls clean up the copy.
    text = add_keywords(text, extra)
    return re.sub(r"(?m)^Name=(.*)$", r"Name=\1\nX-Ciorba-Original-Name=\1", text, count=1)


def hide(text):
    """Same launcher with NoDisplay=true (main group only) and our marker, so it can be cleaned up."""
    out, group = [], None
    for line in text.splitlines():
        m = GROUP.match(line)
        if m:
            group = m.group(1)
            out.append(line)
            if group == "Desktop Entry":
                out.append("NoDisplay=true")
            continue
        if group == "Desktop Entry":
            if NODISPLAY.match(line):
                continue
            if line.startswith("Name=") and not any(l.startswith("X-Ciorba-Original-Name=") for l in out):
                out.append("X-Ciorba-Original-Name=" + line.split("=", 1)[1])
        out.append(line)
    return "\n".join(out) + "\n"


def jobs():
    """(desktop file, function that turns the stock text into ours)"""
    for fname, (name, generic, extra) in RENAMES.items():
        yield fname, (lambda t, n=name, g=generic, e=extra, i=ICONS.get(fname): convert(t, n, g, e, i))
    for fname, extra in PANEL_KEYWORDS.items():
        yield fname, (lambda t, e=extra: add_panel_keywords(t, e))
    for fname in sorted(HIDE):
        yield fname, hide


def main():
    os.makedirs(DST, exist_ok=True)
    changed = 0
    for fname, make in jobs():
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
            new = make(f.read())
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
