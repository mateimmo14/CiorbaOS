#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""The overview grid: renamed launchers (rename-apps.py), app folders (dconf keyfile), drawn icons.

Runs rename-apps.py's main() against a temp SRC/DST, so nothing system-wide changes.
Optional: CIORBA_TEST_DESKTOP_DIR=<dir with the real stock .desktop files> renames those too and
runs desktop-file-validate on every result (when the tool exists).
Run:  python3 -I tests/app-grid-test.py
"""
import configparser
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("rename_apps", os.path.join(ROOT, "overlay/usr/lib/ciorba/rename-apps.py"))
ra = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ra)
sys.path.insert(0, os.path.join(ROOT, "artwork"))
import appicons  # noqa: E402

FOLDERS = os.path.join(ROOT, "overlay/etc/dconf/db/local.d/10-ciorba-app-folders")
DIRECTORY = os.path.join(ROOT, "overlay/usr/share/desktop-directories/X-GNOME-Utilities.directory")
OWN = {"os.ciorba.Store.desktop", "os.ciorba.Welcome.desktop", "os.ciorba.Gusturi.desktop", "ciorba-installer.desktop"}

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)
        print("FAIL:", msg)


def main_group(text):
    return text.split("\n[Desktop Action")[0]


SAMPLE_LANG = """[Desktop Entry]
Name=Language Support
Name[de]=Sprachen
Comment=Configure multiple and native language support on your system
Exec=/usr/bin/gnome-language-selector
Icon=preferences-desktop-locale
Terminal=false
Type=Application
Categories=GNOME;GTK;Settings;DesktopSettings;
X-Ubuntu-Gettext-Domain=language-selector
"""
SAMPLE_HTOP = """[Desktop Entry]
Type=Application
Version=1.0
Name=Htop
GenericName=Process Viewer
Comment=Show System Processes
Icon=htop
Exec=htop
Terminal=true
Categories=System;Monitor;ConsoleOnly;
Keywords=system;process;task
"""
SAMPLE_CALA = """[Desktop Entry]
Type=Application
Name=Install System
Name[ro]=Instalează sistemul
Exec=sh -c "pkexec calamares"
Icon=calamares
NoDisplay=false
Categories=Qt;System;

[Desktop Action foo]
Name=Foo
NoDisplay=false
"""

# --- convert / hide ---------------------------------------------------------------------------
out = ra.convert(SAMPLE_LANG, "Limba", "Limbi și metode de scriere", "language;limbă", "ciorba-limba")
check("Name=Limba\n" in out and "Name[de]" not in out, "language selector renamed, translated names dropped")
check("Icon=ciorba-limba\n" in out and "preferences-desktop-locale" not in out, "generic icon replaced by ours")
check("X-Ciorba-Original-Name=Language Support" in out, "original name kept as marker")
check("Keywords=language;limbă;" in out, "keywords added when the stock file has none")
out = ra.convert(SAMPLE_HTOP, "Termometrul", "Procese în terminal (htop)", "htop;procese")
check("Icon=htop\n" in out, "icon untouched when no override is given")
check("Keywords=system;process;task;htop;procese;" in out, "stock keywords kept, ours appended")
panel = """[Desktop Entry]
Name=Sound
Name[ro]=Sunet
Exec=gnome-control-center sound
NoDisplay=true
Keywords=Audio;
Keywords[ro]=Volum;Căști;
Keywords[ro_RO]=Audio;
Keywords[de]=Lautstärke;

[Desktop Action Test]
Keywords=Test;
"""
out = dict(ra.jobs())["gnome-sound-panel.desktop"](panel)
check("Name[ro]=Sunet\n" in out and "NoDisplay=true\n" in out, "the panel keeps its name and stays hidden in the grid")
check("Exec=gnome-control-center sound\n" in out, "the panel opens directly")
check("Keywords=Audio;căști;" in out, "panel aliases appear in the default index")
check("Keywords[ro]=Volum;Căști;boxă;" in out, "Romanian locale keeps upstream keywords and gets aliases")
check("Keywords[ro_RO]=Audio;căști;" in out, "region-specific Romanian keywords also get aliases")
check("Keywords[de]=Lautstärke;\n" in out and out.endswith("Keywords=Test;\n"), "other languages and desktop actions are untouched")
check(ra.add_keywords(out, ra.PANEL_KEYWORDS["gnome-sound-panel.desktop"]) == out, "adding aliases twice does not duplicate entries")
hid = ra.hide(SAMPLE_CALA)
mg = main_group(hid)
check(mg.count("NoDisplay=") == 1 and "NoDisplay=true" in mg, "calamares hidden exactly once in the main group")
check("[Desktop Action foo]\nName=Foo\nNoDisplay=false" in hid, "actions are left alone")
check("X-Ciorba-Original-Name=Install System" in hid, "hidden copy carries the cleanup marker")
check(ra.hide(hid).count("NoDisplay=true") == 1, "hide() is idempotent")

# --- main() in a temp tree: write, idempotent, stale cleanup -----------------------------------
with tempfile.TemporaryDirectory() as tmp:
    src, dst = os.path.join(tmp, "src"), os.path.join(tmp, "dst")
    os.makedirs(src)
    real = os.environ.get("CIORBA_TEST_DESKTOP_DIR")
    if real:
        for f in os.listdir(real):
            if f.endswith(".desktop"):
                shutil.copy(os.path.join(real, f), src)
    for name, text in (("gnome-language-selector.desktop", SAMPLE_LANG), ("htop.desktop", SAMPLE_HTOP),
                       ("calamares.desktop", SAMPLE_CALA), ("gnome-sound-panel.desktop", panel)):
        if not os.path.exists(os.path.join(src, name)):
            open(os.path.join(src, name), "w", encoding="utf-8").write(text)
    ra.SRC, ra.DST = src, dst
    ra.main()
    first = {f: open(os.path.join(dst, f), encoding="utf-8").read() for f in os.listdir(dst)}
    ra.main()
    second = {f: open(os.path.join(dst, f), encoding="utf-8").read() for f in os.listdir(dst)}
    check(first == second, "rename-apps is idempotent")
    check("Name=Termometrul" in first.get("htop.desktop", ""), "htop renamed in the temp tree")
    check("NoDisplay=true" in first.get("calamares.desktop", ""), "calamares hidden in the temp tree")
    if real and shutil.which("desktop-file-validate"):
        for f in sorted(first):
            def errs(path):
                r = subprocess.run(["desktop-file-validate", path], capture_output=True, text=True)
                return {l.split(": ", 1)[1] for l in r.stdout.splitlines() if "error:" in l}
            errors = errs(os.path.join(dst, f)) - errs(os.path.join(src, f))   # stock bugs (Totem's "mute") are not ours
            check(not errors, f"desktop-file-validate {f}: {errors}")
        print(f"validated {len(first)} renamed launchers from {real}")
    os.remove(os.path.join(src, "calamares.desktop"))   # installer purged after install
    os.remove(os.path.join(src, "gnome-sound-panel.desktop"))
    ra.main()
    check(not os.path.exists(os.path.join(dst, "calamares.desktop")), "hidden copy removed with its app")
    check(not os.path.exists(os.path.join(dst, "gnome-sound-panel.desktop")), "search panel copy removed with its app")

# --- three states: Bors only, Polonic only, both desktops ------------------------------------------
BLUEMAN = "[Desktop Entry]\nName=Blueman Applet\nExec=blueman-applet\nType=Application\n"


def sample(fname):
    return ("[Desktop Entry]\nType=Application\nName=Stock %s\nName[ro]=Original\nComment=Made for Xfce\n"
            "Comment[ro]=Pentru Xfce\nExec=%s\nNotShowIn=KDE;\n\n[Desktop Action a]\nName=A\n"
            % (fname.replace("xfce", "x"), "mpv --player-operation-mode=pseudo-gui -- %U" if fname == "mpv.desktop" else "app"))


every = sorted({*ra.RENAMES, *ra.PANEL_KEYWORDS, *ra.HIDE, *ra.POLONIC, *ra.COMMENTS, *ra.BORS_ONLY, *ra.POLONIC_ONLY})


def read(folder):
    return {f: open(os.path.join(folder, f), encoding="utf-8").read() for f in os.listdir(folder)}


def keys(text, key):
    return re.findall(r"(?m)^%s=(.*)$" % re.escape(key), main_group(text))


def run_state(tmp, desktops):
    """main() in a fresh system root where `desktops` are installed; returns what each launcher looks like."""
    root = os.path.join(tmp, "root")
    shutil.rmtree(root, ignore_errors=True)
    for installed, files in (("bors", ra.BORS_FILES), ("polonic", ra.POLONIC_FILES)):
        if installed in desktops:
            for f in files:
                os.makedirs(os.path.dirname(os.path.join(root, f)), exist_ok=True)
                open(os.path.join(root, f), "w").close()
    ra.SYSROOT = root
    ra.main()
    return read(ra.DST)


def shown(launchers, desktop):
    """Names visible in the menu of a session whose XDG_CURRENT_DESKTOP contains `desktop`."""
    names = []
    for text in launchers.values():
        only, never = keys(text, "OnlyShowIn"), keys(text, "NotShowIn")
        if keys(text, "NoDisplay") == ["true"] or (only and desktop not in only[0].split(";")) \
                or (never and desktop in never[0].split(";")):
            continue
        names += keys(text, "Name")[:1]
    return names


with tempfile.TemporaryDirectory() as tmp:
    ra.SRC, ra.DST = os.path.join(tmp, "src"), os.path.join(tmp, "dst")
    ra.AUTOSTART = os.path.join(tmp, "autostart")
    os.makedirs(ra.SRC)
    os.makedirs(ra.AUTOSTART)
    for f in every:
        open(os.path.join(ra.SRC, f), "w", encoding="utf-8").write(sample(f))
    applet = os.path.join(ra.AUTOSTART, "blueman.desktop")
    open(applet, "w", encoding="utf-8").write(BLUEMAN)
    today = {f: make(sample(f)) for f, make in ra.jobs()}  # RENAMES, panels and HIDE: what Bors always got

    bors = run_state(tmp, {"bors"})
    check(bors == today, "Bors only: the copies differ from the plain Bors renames")
    check(not any(f in bors for f in ra.POLONIC if f not in ra.BORS_HIDE), "Bors only: a Polonic app was renamed")
    check(keys(bors["mpv.desktop"], "NoDisplay") == ["true"] and "Televizorul" not in bors["mpv.desktop"],
          "Bors only: mpv must be hidden (Televizorul is Totem there)")
    check(open(applet, encoding="utf-8").read() == BLUEMAN, "Bors only: the Bluetooth autostart was touched")

    both = run_state(tmp, {"bors", "polonic"})
    for f in ra.BORS_ONLY:
        check(keys(both[f], "OnlyShowIn") == ["GNOME;"] and not keys(both[f], "NotShowIn"), f"both: {f} must show only in Bors")
    for f in (*ra.POLONIC, *ra.POLONIC_ONLY):
        check(keys(both[f], "OnlyShowIn") == ["XFCE;"] and not keys(both[f], "NotShowIn"), f"both: {f} must show only in Polonic")
        check("X-Ciorba-Original-Name=" in both[f], f"both: {f} has no cleanup marker")
    for desktop in ("GNOME", "XFCE"):
        names = shown(both, desktop)
        twice = sorted({n for n in names if names.count(n) > 1})
        check(not twice, f"both: {desktop} menu shows {twice} twice")
    for desktop in ("GNOME", "XFCE"):
        check("Televizorul" in shown(both, desktop), f"both: {desktop} has its own Televizorul")
    check("Cămara" in shown(both, "GNOME") and "Cămara" in shown(both, "XFCE"), "both: each session keeps its Cămara")
    text = open(applet, encoding="utf-8").read()
    check(keys(text, "OnlyShowIn") == ["XFCE;"], "both: the Blueman applet must not start in Bors")
    again = run_state(tmp, {"bors", "polonic"})
    check(again == both and open(applet, encoding="utf-8").read() == text, "both: running again changes something")

    polonic = run_state(tmp, {"polonic"})
    check(open(applet, encoding="utf-8").read() == BLUEMAN, "Polonic only: the Bluetooth autostart is restored")
    check(not any(keys(polonic[f], "OnlyShowIn") for f in polonic), "Polonic only: no session limits needed")
    check(not any(f in polonic for f in ra.POLONIC_ONLY), "Polonic only: copies made just for the limit are removed")
    check(keys(polonic["thunar.desktop"], "Name") == ["Cămara"], "Polonic only: Thunar is Cămara")
    check("Televizorul" in shown(polonic, "XFCE") and keys(polonic["mpv.desktop"], "Name") == ["Televizorul"],
          "Polonic only: mpv is the visible Televizorul")
    check(keys(polonic["mpv.desktop"], "Exec") == ["mpv --hwdec=auto-safe --player-operation-mode=pseudo-gui -- %U"],
          "Polonic: mpv decodes in hardware")
    for f in (*ra.POLONIC, *ra.COMMENTS):
        comment = keys(polonic[f], "Comment")
        check(len(comment) == 1 and "Comment[" not in main_group(polonic[f]), f"{f}: one Romanian comment, stock ones dropped")
        visible = " ".join(keys(polonic[f], "Name") + keys(polonic[f], "GenericName") + comment)
        check("xfce" not in visible.lower() and not re.search("[şţŞŢ]", visible), f"{f} shows: {visible}")

    back = run_state(tmp, {"bors"})
    check(back == today, "after Polonic is gone, Bors gets the same files as before")

# --- names: Romanian, no cedilla, no duplicates ------------------------------------------------
names = [v[0] for v in ra.RENAMES.values()]
check(len(names) == len(set(names)), f"duplicate CiorbaOS names: {sorted(n for n in names if names.count(n) > 1)}")
for n, g, _ in ra.RENAMES.values():
    check(not re.search("[şţŞŢ]", n + g), f"cedilla in {n} / {g}")
for f in ra.ICONS:
    check(f in ra.RENAMES, f"icon override for a launcher that is not renamed: {f}")
check(not set(ra.HIDE) & set(ra.RENAMES), "a launcher is both renamed and hidden")

# --- icons: every renamed app and every icon override has a drawn tile ---------------------------
STOCK_ICON = {  # desktop file -> Icon= of the stock launcher (read from the noble packages)
    "org.gnome.Nautilus.desktop": "org.gnome.Nautilus", "org.gnome.TextEditor.desktop": "org.gnome.TextEditor",
    "org.gnome.Settings.desktop": "org.gnome.Settings", "org.gnome.SystemMonitor.desktop": "org.gnome.SystemMonitor",
    "org.gnome.Epiphany.desktop": "org.gnome.Epiphany", "org.gnome.Calculator.desktop": "org.gnome.Calculator",
    "org.gnome.Evince.desktop": "org.gnome.Evince", "org.gnome.eog.desktop": "org.gnome.eog",
    "org.gnome.DiskUtility.desktop": "org.gnome.DiskUtility", "org.gnome.FileRoller.desktop": "org.gnome.FileRoller",
    "org.gnome.Totem.desktop": "org.gnome.Totem", "org.gnome.tweaks.desktop": "org.gnome.tweaks", "kitty.desktop": "kitty",
    "org.gnome.Logs.desktop": "org.gnome.Logs", "org.gnome.DejaDup.desktop": "org.gnome.DejaDup",
    "software-properties-drivers.desktop": "jockey", "yelp.desktop": "org.gnome.Yelp",
    "org.gnome.Extensions.desktop": "org.gnome.Extensions", "software-properties-gtk.desktop": "software-properties",
    "gnome-language-selector.desktop": "preferences-desktop-locale", "nm-connection-editor.desktop": "preferences-system-network",
    "org.gnome.Characters.desktop": "org.gnome.Characters", "org.gnome.font-viewer.desktop": "org.gnome.font-viewer",
    "htop.desktop": "htop",
}
for f in ra.RENAMES:
    icon = ra.ICONS.get(f, STOCK_ICON.get(f))
    check(icon is not None, f"no known stock icon for {f} (add it to STOCK_ICON)")
    check(icon in appicons.APP_ICONS, f"{f} still uses a stock icon ({icon})")
for icon in ("org.xfce.thunar", "org.xfce.terminal", "org.xfce.mousepad", "org.xfce.ristretto", "org.xfce.taskmanager",
             "org.xfce.screenshooter", "org.xfce.settings.manager", "xfce4-clipman-plugin", "galculator", "mpv",
             "blueman", "multimedia-volume-control"):  # stock Icon= of the renamed Polonic apps
    check(icon in appicons.APP_ICONS, f"a Polonic app still uses a stock icon ({icon})")
for name, fn in appicons.APP_ICONS.items():
    svg = fn()
    check(svg.startswith("<svg") and svg.endswith("</svg>"), f"icon {name} is not an SVG")

# --- folders --------------------------------------------------------------------------------------
c = configparser.ConfigParser(interpolation=None)
c.optionxform = str
c.read(FOLDERS, encoding="utf-8")


def strv(v):
    return re.findall(r"'([^']*)'", v)


children = strv(c["org/gnome/desktop/app-folders"]["folder-children"])
check(children, "folder-children is not empty (else GNOME writes its default folders)")
seen = {}
for ch in children:
    sec = c[f"org/gnome/desktop/app-folders/folders/{ch}"]
    name = sec["name"].strip("'")
    check(sec.get("translate") == "false", f"folder {ch}: translate=false so the name is shown as written")
    check(name and ".directory" not in name and not re.search("[şţ]", name), f"folder {ch}: plain Romanian name ({name})")
    for app in strv(sec.get("apps", "[]")):
        check(app not in seen, f"{app} is in two folders ({seen.get(app)} and {ch})")
        seen[app] = ch
        check(app in ra.RENAMES or app in OWN, f"folder app {app} is not one we name (typo?)")
excluded = strv(c["org/gnome/desktop/app-folders/folders/ciorba-sertar"].get("excluded-apps", "[]"))
for app, ch in seen.items():
    if ch != "ciorba-sertar":
        cats_in_sertar = app == "nm-connection-editor.desktop"   # the only other-folder app with X-GNOME-Utilities
        if cats_in_sertar:
            check(app in excluded, f"{app} would also land in the drawer through its category")

d = configparser.ConfigParser(interpolation=None)
d.read(DIRECTORY, encoding="utf-8")
check(d["Desktop Entry"]["Name"] == "Sertarul cu unelte", "stock Utilities folder gets the same Romanian name")

if fails:
    print(f"{len(fails)} failure(s)")
    sys.exit(1)
print("app grid: OK")
