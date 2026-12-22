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

The Polonic Desktop apps are renamed only when that desktop is installed. With both desktops installed,
each launcher of a doubled app is also limited to its own session, so nobody sees two "Cămara".
A system with Bors Desktop alone gets no Polonic names; it only hides mpv, which plays the screensaver and the
radio there (Televizorul is Totem). Polonic keeps mpv as its Televizorul.
"""
import os
import re
import sys

SRC = "/usr/share/applications"
DST = "/usr/local/share/applications"
SYSROOT = "/"  # where the installed desktops are looked for
AUTOSTART = "/etc/xdg/autostart"

# a desktop is installed when both its session file and its core program are there
BORS_FILES = ("usr/share/wayland-sessions/bors.desktop", "usr/bin/gnome-shell")
POLONIC_FILES = ("usr/share/xsessions/polonic.desktop", "usr/bin/xfce4-session")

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

# Polonic Desktop apps, desktop file : (Name, GenericName, extra keywords, Comment). The stock comments
# are replaced too: several are English only or name the desktop underneath.
POLONIC = {
    "thunar.desktop":                  ("Cămara", "Fișiere", "files;folders;file manager;thunar;pantry;fișiere;foldere;dosare;manager de fișiere", "Fișierele și dosarele tale"),
    "xfce4-terminal.desktop":          ("Oala", "Terminal", "terminal;shell;console;command line;pot;consolă;linie de comandă", "Scrie comenzi în terminal"),
    "org.xfce.mousepad.desktop":       ("Lingura", "Editor de text", "text;editor;notepad;mousepad;spoon;notițe;scris", "Scrie și modifică texte"),
    "org.xfce.ristretto.desktop":      ("Vitrina", "Vizualizator de imagini", "images;photos;pictures;viewer;ristretto;display cabinet;imagini;fotografii;poze", "Privește poze și imagini"),
    "xfce4-taskmanager.desktop":       ("Cuptor", "Monitor de sistem", "task manager;processes;cpu;memory;oven;procese;procesor;memorie", "Vezi ce programe rulează și cât consumă"),
    "galculator.desktop":              ("Abac", "Calculator", "calculator;math;abacus;galculator;calcule;matematică", "Calcule simple și științifice"),
    "pavucontrol.desktop":             ("Volum", "Control volum sunet", "volume;sound;audio;mixer;microphone;volum;sunet;microfon;boxe;căști", "Reglează sunetul și microfonul"),
    "mpv.desktop":                     ("Televizorul", "Videoclipuri", "video;movies;player;media;mpv;television;filme;redare;muzică", "Redă filme și muzică"),
    "xfce-settings-manager.desktop":   ("Condimente", "Setări de sistem", "settings;preferences;control center;config;system settings;wifi;display;sound;setări;preferințe;configurare;condimente", "Toate setările calculatorului"),
    "xfce4-screenshooter.desktop":     ("Poză la oală", "Captură de ecran", "screenshot;screen capture;print screen;captură;ecran;poză", "Fă o poză ecranului"),
    "xfce4-clipman.desktop":           ("Tava", "Istoric clipboard", "clipboard;clipman;history;tray;copy;paste;copiere;lipire;istoric", "Ține minte ce ai copiat"),
    "blueman-manager.desktop":         ("Bluetooth", "Dispozitive Bluetooth", "bluetooth;blueman;headphones;speaker;căști;boxă;asociere;împerechere", "Conectează dispozitive Bluetooth"),
    # not doubles, but their stock names are English only or show the desktop underneath
    "thunar-settings.desktop":         ("Setările Cămării", "Setările managerului de fișiere", "thunar;files;settings;fișiere;setări", "Alege cum arată Cămara"),
    "org.xfce.mousepad-settings.desktop": ("Setările Lingurii", "Setările editorului de text", "mousepad;editor;settings;text;setări", "Alege cum arată Lingura"),
    "xfce4-terminal-settings.desktop": ("Setările Oalei", "Setările terminalului", "terminal;settings;setări;consolă", "Alege cum arată Oala"),
    "xfce4-clipman-settings.desktop":  ("Setările Tăvii", "Setările istoricului clipboard", "clipboard;clipman;settings;setări;istoric", "Alege ce ține minte Tava"),
    "xfce4-screensaver-preferences.desktop": ("Protector de ecran", "Protector de ecran și blocare", "screensaver;lock;blank;protector;blocare;ecran", "Alege când se stinge și se blochează ecranul"),
}

# stock comments that name the desktop underneath, on launchers that keep their name
COMMENTS = {
    "xfce4-power-manager-settings.desktop": "Baterie, curent și stingerea ecranului",
    "xfce4-session-logout.desktop":    "Ieșire, repornire sau oprire",
    # English only on noble
    "blueman-adapters.desktop":        "Setările adaptoarelor Bluetooth",
    "xfce-session-settings.desktop":   "Alege ce pornește odată cu desktopul",
    "xfce4-color-settings.desktop":    "Alege profilele de culoare",
    "xfce4-mime-settings.desktop":     "Alege cu ce aplicație se deschide fiecare fișier",
    "xfce4-settings-editor.desktop":   "Editează setările una câte una",
}

# with both desktops installed: these show only in Bors ...
BORS_ONLY = (
    "org.gnome.Nautilus.desktop", "kitty.desktop", "org.gnome.TextEditor.desktop", "org.gnome.Calculator.desktop",
    "org.gnome.SystemMonitor.desktop", "org.gnome.eog.desktop", "org.gnome.Totem.desktop",
    "org.gnome.Settings.desktop", "org.gnome.tweaks.desktop",
)
# ... and these (plus everything in POLONIC) only in Polonic
POLONIC_ONLY = ("thunar-bulk-rename.desktop", "thunar-volman-settings.desktop", "xfce4-appfinder.desktop")
# autostart entries without a desktop limit, which would add a second tray applet to Bors
POLONIC_AUTOSTART = ("blueman.desktop",)
AUTOSTART_MARK = "X-Ciorba-Session-Only=true\nOnlyShowIn=XFCE;\n"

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

# hidden when Bors is the only desktop (with Polonic too, mpv is limited to the Polonic session instead)
BORS_HIDE = ("mpv.desktop",)

GROUP = re.compile(r"^\[(.+)\]\s*$")
DROP = re.compile(r"^(Name|GenericName)(\[[^\]]*\])?=")
ICON = re.compile(r"^Icon=")
COMMENT = re.compile(r"^Comment(\[[^\]]*\])?=")
SHOW_IN = re.compile(r"^(OnlyShowIn|NotShowIn)=")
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


def convert(text, name, generic, extra, icon=None, comment=None):
    out, group = [], None
    for line in text.splitlines():
        m = GROUP.match(line)
        if m:
            group = m.group(1)
            out.append(line)
            if group == "Desktop Entry":
                out.append(f"Name={name}")
                out.append(f"GenericName={generic}")
                if comment:
                    out.append(f"Comment={comment}")
            continue
        if group == "Desktop Entry":
            if DROP.match(line):
                if line.startswith("Name=") and not any(l.startswith("X-Ciorba-Original-Name=") for l in out):
                    out.append("X-Ciorba-Original-Name=" + line.split("=", 1)[1])
                continue
            if comment and COMMENT.match(line):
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


def mark(text):
    """Add our ownership marker, so the copy is cleaned up when it is not needed any more."""
    if "X-Ciorba-Original-Name=" in text:
        return text
    return re.sub(r"(?m)^Name=(.*)$", r"Name=\1\nX-Ciorba-Original-Name=\1", text, count=1)


def set_comment(text, comment):
    out, group = [], None
    for line in text.splitlines():
        m = GROUP.match(line)
        if m:
            group = m.group(1)
            out.append(line)
            if group == "Desktop Entry":
                out.append(f"Comment={comment}")
            continue
        if not (group == "Desktop Entry" and COMMENT.match(line)):
            out.append(line)
    return mark("\n".join(out) + "\n")


def only_show_in(text, desktop):
    """Limit the launcher to one session (main group only)."""
    out, group = [], None
    for line in text.splitlines():
        m = GROUP.match(line)
        if m:
            group = m.group(1)
            out.append(line)
            if group == "Desktop Entry":
                out.append(f"OnlyShowIn={desktop};")
            continue
        if not (group == "Desktop Entry" and SHOW_IN.match(line)):
            out.append(line)
    return mark("\n".join(out) + "\n")


def polonic_convert(fname, text):
    name, generic, extra, comment = POLONIC[fname]
    text = convert(text, name, generic, extra, comment=comment)
    if fname == "mpv.desktop":  # hardware video decoding where it is safe: these are weak PCs
        text = re.sub(r"(?m)^Exec=mpv (?!--hwdec)", "Exec=mpv --hwdec=auto-safe ", text)
    return text


def installed():
    """(Bors Desktop installed, Polonic Desktop installed)"""
    def there(files):
        return all(os.path.isfile(os.path.join(SYSROOT, f)) for f in files)
    return there(BORS_FILES), there(POLONIC_FILES)


def jobs(bors=True, polonic=False):
    """(desktop file, function that turns the stock text into ours)"""
    for fname, (name, generic, extra) in RENAMES.items():
        yield fname, (lambda t, n=name, g=generic, e=extra, i=ICONS.get(fname): convert(t, n, g, e, i))
    for fname, extra in PANEL_KEYWORDS.items():
        yield fname, (lambda t, e=extra: add_panel_keywords(t, e))
    for fname in sorted(HIDE):
        yield fname, hide
    if not polonic:
        if bors:
            for fname in BORS_HIDE:
                yield fname, hide
        return
    for fname in POLONIC:
        yield fname, (lambda t, f=fname: polonic_convert(f, t))
    for fname, comment in COMMENTS.items():
        yield fname, (lambda t, c=comment: set_comment(t, c))


def all_jobs(bors, polonic):
    """jobs() plus the session limits, as {desktop file: function}; None means "no copy wanted"."""
    out = dict.fromkeys((*POLONIC, *COMMENTS, *BORS_ONLY, *POLONIC_ONLY))
    out.update(jobs(bors, polonic))
    if bors and polonic:
        for files, desktop in ((BORS_ONLY, "GNOME"), ((*POLONIC, *POLONIC_ONLY), "XFCE")):
            for fname in files:
                make = out[fname] or (lambda t: t)
                out[fname] = lambda t, m=make, d=desktop: only_show_in(m(t), d)
    return out


def limit_autostart(both):
    """Autostart files have no override folder that works in every session, so the packaged file is
    edited in place; our two lines are removed again when only one desktop is left."""
    for fname in POLONIC_AUTOSTART:
        path = os.path.join(AUTOSTART, fname)
        try:
            with open(path, encoding="utf-8") as f:
                old = f.read()
        except OSError:
            continue
        new = old.replace(AUTOSTART_MARK, "")
        if both and not re.search(r"(?m)^(OnlyShowIn|NotShowIn)=", new):
            new = new.replace("[Desktop Entry]\n", "[Desktop Entry]\n" + AUTOSTART_MARK, 1)
        if new != old:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)


def main():
    os.makedirs(DST, exist_ok=True)
    changed = 0
    bors, polonic = installed()
    limit_autostart(bors and polonic)
    for fname, make in all_jobs(bors, polonic).items():
        src = os.path.join(SRC, fname)
        if make is None or not os.path.isfile(src):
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
