#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""Static checks of the Polonic session files (stdlib only; runs on macOS and Linux)."""
import configparser
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "overlay"
XDG = OVERLAY / "etc/xdg/xdg-polonic"
CHANNELS = XDG / "xfce4/xfconf/xfce-perchannel-xml"
NOTIFIER = OVERLAY / "usr/lib/ciorba/polonic/update-notify"
OVERRIDE = OVERLAY / "usr/share/glib-2.0/schemas/91_ciorba-polonic.gschema.override"
SESSION = OVERLAY / "usr/share/xsessions/polonic.desktop"
XSESSION = OVERLAY / "etc/X11/Xsession.d/96ciorba-polonic"
LIGHTDM = OVERLAY / "usr/share/lightdm/lightdm.conf.d/60-ciorba-polonic.conf"
GREETER = OVERLAY / "usr/share/lightdm/lightdm-gtk-greeter.conf.d/50-ciorba.conf"
TOUCHPAD = OVERLAY / "usr/share/X11/xorg.conf.d/60-ciorba-polonic-touchpad.conf"
SEEDER = OVERLAY / "usr/lib/ciorba/polonic/touchpad-setup"
OWNED = [SESSION, XSESSION, LIGHTDM, GREETER, OVERRIDE, NOTIFIER, TOUCHPAD, SEEDER] + sorted(p for p in XDG.rglob("*") if p.is_file())

# Names that exist in the noble packages of packages-polonic.list or are built by CiorbaOS.
DESKTOP_IDS = {f"{n}.desktop" for n in (
    "thunar", "xfce4-terminal", "xfce-settings-manager", "mpv", "org.xfce.mousepad", "org.xfce.ristretto",
    "org.gnome.Epiphany", "org.gnome.Evince", "org.gnome.FileRoller",
    "os.ciorba.Store", "os.ciorba.Gusturi", "os.ciorba.Welcome")}
PLUGINS = {"whiskermenu", "launcher", "tasklist", "separator", "systray", "notification-plugin", "xkb",
           "pulseaudio", "power-manager-plugin", "clock"}
THEMES = {"Ciorba-dark", "Ciorba", "DMZ-White", "Default"}
ICONS = {"ciorba-logo", "utilities-terminal", "os.ciorba.Store"}

failures = []


def check(ok, message):
    if not ok:
        failures.append(message)


def ini(path, headerless=False):
    parser = configparser.ConfigParser(interpolation=None, delimiters=("=",), comment_prefixes=("#",))
    parser.optionxform = str
    text = path.read_text(encoding="utf-8")
    parser.read_string(("[top]\n" if headerless else "") + text, str(path))
    return parser


def props(element, prefix=""):
    """{'/a/b': value or [values]} for an xfconf XML tree."""
    out = {}
    for child in element.findall("property"):
        path = f"{prefix}/{child.get('name')}"
        if child.get("type") == "array":
            out[path] = [v.get("value") for v in child.findall("value")]
        elif child.get("type") != "empty":
            out[path] = child.get("value")
        out.update(props(child, path))
    return out


def channel(path):
    root = ET.parse(path).getroot()
    check(root.tag == "channel", f"{path.name}: not an xfconf channel")
    for el in root.iter():
        check("locked" not in el.attrib and "unlocked" not in el.attrib, f"{path.name}: locks a setting")
    return root.get("name"), props(root)


def test_files_parse():
    for path in OWNED:
        check(path.is_file(), f"missing {path}")
        text = path.read_text(encoding="utf-8")
        check("SPDX-License-Identifier: PolyForm-Strict-1.0.0" in text, f"{path.name}: no SPDX header")
        check(not set(text) & set("şţŞŢ"), f"{path.name}: cedilla instead of comma-below")
        if path.suffix == ".xml":
            ET.parse(path)
        elif path.suffix in (".desktop", ".conf", ".list") and path != TOUCHPAD:
            ini(path)
        elif path.suffix == ".rc":
            ini(path, headerless=True)
    check(os.access(NOTIFIER, os.X_OK), "update-notify is not executable")
    check(os.access(SEEDER, os.X_OK), "touchpad-setup is not executable")
    subprocess.run(["sh", "-n", str(XSESSION)], check=True)


def test_channels_and_names():
    found = {}
    for path in sorted(CHANNELS.glob("*.xml")):
        name, values = channel(path)
        check(name == path.stem, f"{path.name}: channel is called {name}")
        found[name] = values
    check(found["xsettings"]["/Net/ThemeName"] in THEMES, "unknown GTK theme")
    check(found["xsettings"]["/Net/IconThemeName"] in THEMES, "unknown icon theme")
    check(found["xsettings"]["/Gtk/CursorThemeName"] in THEMES, "unknown cursor theme")
    check(found["xfwm4"]["/general/theme"] in THEMES, "unknown window theme")
    check(found["xfce4-notifyd"]["/theme"] in THEMES, "unknown notification theme")
    check(found["xfwm4"]["/general/use_compositing"] == "false", "compositor must be off")
    check(found["xfwm4"]["/general/workspace_count"] == "1", "one workspace")
    placement = [found["xfwm4"].get(f"/general/placement_{key}") for key in ("mode", "ratio")]
    check(placement == ["center", "100"], f"new windows must open in the middle, not over the icons: {placement}")
    check(len(found["xfce4-terminal"]["/color-palette"].split(";")) == 16, "terminal palette needs 16 colours")

    kitty = dict(line.split(None, 1) for line in (OVERLAY / "etc/xdg/kitty/kitty.conf").read_text().splitlines()
                 if line.startswith(("color", "background ", "foreground ", "cursor ")))
    palette = found["xfce4-terminal"]["/color-palette"].split(";")
    check(palette == [kitty[f"color{i}"].strip() for i in range(16)], "palette differs from kitty.conf")
    for key, name in (("/color-background", "background"), ("/color-foreground", "foreground"), ("/color-cursor", "cursor")):
        check(found["xfce4-terminal"][key] == kitty[name].strip(), f"{key} differs from kitty.conf")

    for monitor in range(4):
        value = found["xfce4-desktop"][f"/backdrop/screen0/monitor{monitor}/image-path"]
        check(value == "/usr/share/backgrounds/ciorba/default-dark.jpg", f"monitor{monitor} wallpaper")

    keys = found["xfce4-keyboard-shortcuts"]
    for key, command in (("<Alt>Pause", "xfce4-popup-whiskermenu"), ("<Super>e", "thunar"), ("<Super>l", "xflock4"),
                         ("<Super>t", "exo-open --launch TerminalEmulator"), ("Print", "xfce4-screenshooter")):
        check(keys.get(f"/commands/default/{key}") == command, f"shortcut {key}")
    for arrow in ("Left", "Right", "Up", "Down"):
        check(keys.get(f"/xfwm4/default/<Super>{arrow}") == f"tile_{arrow.lower()}_key", f"tiling Super+{arrow}")
    check("/commands/default/Super_L" not in keys, "binding Super_L itself breaks Super+letter shortcuts")


def test_panel():
    name, panel = channel(XDG / "xfce4/panel/default.xml")
    check(name == "xfce4-panel" and panel["/configver"] == "2", "panel channel/configver")
    check(panel["/panels"] == ["1"], "exactly one panel")
    check(panel["/panels/panel-1/size"] == "36", "panel height")
    ids = panel["/panels/panel-1/plugin-ids"]
    defined = {k.rsplit("-", 1)[1] for k in panel if k.startswith("/plugins/plugin-") and k.count("/") == 2}
    check(len(ids) == len(set(ids)) and set(ids) == defined, f"plugin ids {ids} != definitions {sorted(defined)}")
    xkb = next((i for i in ids if panel.get(f"/plugins/plugin-{i}") == "xkb"), None)
    check(panel.get(f"/plugins/plugin-{xkb}/display-type") == "2", "the keyboard layout must be text, not a flag")
    launchers = []
    for i in ids:
        kind = panel.get(f"/plugins/plugin-{i}")
        check(kind in PLUGINS, f"unknown panel plugin {kind}")
        if kind == "launcher":
            launchers += panel[f"/plugins/plugin-{i}/items"]
    check(launchers == ["thunar.desktop", "org.gnome.Epiphany.desktop", "xfce4-terminal.desktop"], f"launchers {launchers}")


def test_other_names():
    whisker = ini(XDG / "xfce4/whiskermenu/defaults.rc", headerless=True)["top"]
    for desktop in whisker["favorites"].split(","):
        check(desktop in DESKTOP_IDS, f"unknown favourite {desktop}")
    check(whisker["button-icon"] in ICONS, "unknown menu icon")
    check('"ciorba-logo"' in (ROOT / "artwork/generate.py").read_text(), "generate.py no longer makes ciorba-logo")
    for app in ini(XDG / "mimeapps.list")["Default Applications"].values():
        check(app in DESKTOP_IDS, f"unknown default app {app}")
    for icon in ET.parse(XDG / "Thunar/uca.xml").getroot().iter("icon"):
        check(icon.text in ICONS, f"unknown icon {icon.text}")

    greeter = ini(GREETER)["greeter"]
    for key in ("theme-name", "icon-theme-name", "cursor-theme-name"):
        check(greeter[key] in THEMES, f"greeter {key}")
    check(ini(LIGHTDM)["Seat:*"]["user-session"] == SESSION.stem, "LightDM session name")
    check(ini(XDG / "xdg-desktop-portal/portals.conf")["preferred"]["default"] == "gtk", "no portal for the dark look")
    check(ini(SESSION)["Desktop Entry"]["DesktopNames"] == "XFCE", "DesktopNames must stay XFCE")
    check(all(s.endswith(":XFCE") for s in ini(OVERRIDE).sections()), "override must only touch :XFCE sections")


def test_wallpaper_pair():
    """Without this pair a look change on Polonic has no picture to show (90_ciorba is only on Bors)."""
    pair = ini(OVERRIDE)["org.gnome.desktop.background:XFCE"]
    folder = "/usr/share/backgrounds/ciorba/"
    for key, name in (("picture-uri", "default-light.jpg"), ("picture-uri-dark", "default-dark.jpg")):
        check(pair[key] == f"'file://{folder}{name}'", f"{key} is {pair[key]}")
    shown = channel(CHANNELS / "xfce4-desktop.xml")[1]["/backdrop/screen0/monitor0/image-path"]
    check(shown == folder + "default-dark.jpg", f"a new profile shows {shown}, not the dark picture of the pair")


def test_no_visible_desktop_name():
    visible = []
    for path in OWNED:
        if path.suffix == ".desktop":
            entry = ini(path)["Desktop Entry"]
            visible += [entry[k] for k in ("Name", "Comment", "GenericName") if k in entry]
    uca = ET.parse(XDG / "Thunar/uca.xml").getroot()
    visible += [e.text for tag in ("name", "description") for e in uca.iter(tag)]
    visible.append(ini(XDG / "xfce4/whiskermenu/defaults.rc", headerless=True)["top"]["button-title"])
    visible.append(channel(CHANNELS / "xfce4-terminal.xml")[1]["/title-initial"])
    notifier = load_notifier()
    for n in (1, 2, 20):
        visible += notifier.text_for(n)
    for text in visible:
        check("xfce" not in text.lower(), f"user-visible desktop name: {text}")


def test_environment_snippet():
    for session, expected in (("polonic", "cairo"), ("bors", ""), ("", "")):
        env = {"PATH": os.environ["PATH"], "DESKTOP_SESSION": session}
        out = subprocess.run(["sh", "-c", f'. "$1"; printf %s "${{GSK_RENDERER:-}}"', "sh", str(XSESSION)],
                             env=env, capture_output=True, text=True, check=True).stdout
        check(out == expected, f"GSK_RENDERER for session {session!r}: {out!r}")


def test_bus_gets_the_config_dirs():
    """D-Bus starts xfconfd: without XDG_CONFIG_DIRS there, the desktop shows the stock settings."""
    check(XSESSION.name > "60x11-common_xdg_path", "must run after the script that sets XDG_CONFIG_DIRS")
    with tempfile.TemporaryDirectory() as tmp:
        fake, log = Path(tmp, "dbus-update-activation-environment"), Path(tmp, "log")
        fake.write_text(f'#!/bin/sh\n{{ echo "args=$*"; env; }} > "{log}"\n')
        fake.chmod(0o755)
        for session in ("polonic", "bors", "xfce", ""):
            log.unlink(missing_ok=True)
            env = {"PATH": f"{tmp}:{os.environ['PATH']}", "DESKTOP_SESSION": session, "XDG_SESSION_ID": "c1",
                   "XDG_CONFIG_DIRS": "/etc/xdg/xdg-polonic:/etc/xdg"}
            out = subprocess.run(["sh", "-c", '. "$1"; printf %s "$XDG_SESSION_ID"', "sh", str(XSESSION)],
                                 env=env, capture_output=True, text=True, check=True).stdout
            check(out == "c1", "the session itself lost XDG_SESSION_ID")
            check(log.exists() == (session == "polonic"), f"bus environment changed in session {session!r}")
        env["DESKTOP_SESSION"] = "polonic"
        subprocess.run(["sh", "-c", '. "$1"', "sh", str(XSESSION)], env=env, check=True)
        told = log.read_text().splitlines()
        check("args=--systemd --all" in told and "XDG_CONFIG_DIRS=/etc/xdg/xdg-polonic:/etc/xdg" in told,
              "the bus does not get XDG_CONFIG_DIRS")
        check(not any(line.startswith(("XDG_SESSION_ID=", "GSK_RENDERER=")) for line in told),
              "the bus gets a variable that must stay in the session")


def load_notifier():
    return load_script(NOTIFIER)


def load_script(path):
    sys.dont_write_bytecode = True  # do not leave __pycache__ in the overlay
    loader = importlib.machinery.SourceFileLoader(path.name.replace("-", "_"), str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


def test_notifier():
    notifier = load_notifier()
    day = 24 * 60 * 60 * 1000
    now = 1_800_000_000_000
    with tempfile.TemporaryDirectory() as tmp:
        count = Path(tmp, "updates-count")
        state = Path(tmp, "state/ciorba/update-notified")
        shown = []

        def run(at, ok=True):
            return notifier.check(str(count), str(state), at, lambda *text: shown.append(text) or ok)

        check(not run(now), "notified without a count file")
        for garbage in ("", "0\n", "-1", "two", "1234567"):
            count.write_text(garbage)
            check(not run(now), f"notified for {garbage!r}")
        check(not state.exists(), "state written without a notification")

        count.write_text("1\n")
        run(now, ok=False)
        check(not state.exists(), "state written after a failed notification")
        shown.clear()
        check(run(now) and shown[-1][0] == "E o actualizare gata de gătit", "count 1")
        check(state.read_text() == str(now), "time not saved")
        check(not run(now + day - 1), "notified again inside 24 h")
        count.write_text("2\n")
        check(run(now + day) and shown[-1][1].startswith("2 actualizări te așteaptă."), "count 2")
        count.write_text("20\n")
        check(run(now + 2 * day) and shown[-1][1].startswith("20 de actualizări te așteaptă."), "count 20")
        check(run(now), "a time in the future must count as never")
        for n, phrase in ((19, "19 actualizări"), (100, "100 de actualizări"), (101, "101 actualizări")):
            check(notifier.text_for(n)[1].startswith(phrase), f"plural for {n}")

        old = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = tmp
        check(notifier.state_file() == os.path.join(tmp, "ciorba", "update-notified"), "state path differs from Bors")
        if old is None:
            del os.environ["XDG_STATE_HOME"]
        else:
            os.environ["XDG_STATE_HOME"] = old


def test_touchpad_snippet():
    check(TOUCHPAD.name > "40-libinput.conf", "snippet must sort after the packaged libinput file")
    lines = [l.split() for l in TOUCHPAD.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    check(lines[0] == ["Section", '"InputClass"'] and lines[-1] == ["EndSection"], "one InputClass section")
    check(sum(l[0] == "Section" for l in lines) == 1, "exactly one section")
    text = [" ".join(l) for l in lines]
    for wanted in ('MatchIsTouchpad "on"', 'MatchDriver "libinput"', 'Option "Tapping" "on"',
                   'Option "NaturalScrolling" "true"', 'Option "DisableWhileTyping" "true"'):
        check(wanted in text, f"touchpad snippet lacks {wanted}")
    check(not any(l.startswith("Driver ") for l in text), "snippet must not pick a driver")


def test_touchpad_setup():
    seeder = load_script(SEEDER)
    names = {"9": "SynPS/2 Synaptics TouchPad", "10": "USB Mouse", "11": "ELAN0001:00 04F3:3140 Touchpad"}
    saved = {"/ELAN000100_04F33140_Touchpad/ReverseScrolling": "false"}

    def fake(*command):
        if command[:3] == ("xinput", "list", "--id-only"):
            return "9\n10\n11\n"
        if command[:2] == ("xinput", "list-props"):
            return "Device Enabled (1):\t1\n" + ("" if command[2] == "10" else "libinput Tapping Enabled (300):\t1\n")
        if command[:3] == ("xinput", "list", "--name-only"):
            return names[command[3]] + "\n"
        prop = command[command.index("-p") + 1]
        if "--create" in command:
            saved[prop] = command[-1]
            return ""
        return saved.get(prop)

    added = seeder.seed(fake)
    check(added == ["/SynPS2_Synaptics_TouchPad/ReverseScrolling"], f"seeded {added}")
    check(saved["/ELAN000100_04F33140_Touchpad/ReverseScrolling"] == "false", "overwrote the user's choice")
    check(seeder.seed(fake) == [], "second run changed something")
    check(seeder.seed(lambda *command: None) == [], "missing tools must be harmless")


def test_override_compiles():
    compiler = shutil.which("glib-compile-schemas")
    if not compiler:
        print("SKIP: glib-compile-schemas not found")
        return
    stub = ['<schemalist>']
    for schema, keys in (("interface", {"gtk-theme": "s", "icon-theme": "s", "cursor-theme": "s", "color-scheme": "s",
                                        "font-name": "s", "monospace-font-name": "s", "enable-animations": "b"}),
                         ("sound", {"theme-name": "s"}),
                         ("background", {"picture-uri": "s", "picture-uri-dark": "s", "picture-options": "s",
                                         "primary-color": "s"})):
        stub.append(f'<schema id="org.gnome.desktop.{schema}" path="/org/gnome/desktop/{schema}/">')
        for key, kind in keys.items():
            default = "false" if kind == "b" else "''"
            stub.append(f'<key name="{key}" type="{kind}"><default>{default}</default></key>')
        stub.append("</schema>")
    stub.append("</schemalist>")
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "stub.gschema.xml").write_text("".join(stub))
        shutil.copy(OVERRIDE, tmp)
        result = subprocess.run([compiler, "--strict", "--dry-run", tmp], capture_output=True, text=True)
        check(result.returncode == 0, f"override does not compile: {result.stderr}")


for name, test in list(globals().items()):
    if name.startswith("test_"):
        before = len(failures)
        try:
            test()
        except Exception as error:  # report and keep checking
            failures.append(f"{name}: {type(error).__name__}: {error}")
        print(("ok  " if len(failures) == before else "FAIL"), name)
if failures:
    print("\n".join(failures))
    sys.exit(1)
print("polonic config: all checks passed")
