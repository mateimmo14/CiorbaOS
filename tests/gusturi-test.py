#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Checks for Gusturi (ciorba-gusturi), the shared module ciorba_look.py and their packaging.

Pure logic first, then a scripted run of the real windows (Gusturi and Bun venit) under a virtual display with
an in-memory gsettings backend, so nothing ever touches the real dconf or ~/.config.

  xvfb-run -a /usr/bin/python3.12 -I tests/gusturi-test.py

Optional environment:
  CIORBA_TEST_SCHEMAS=/dir/with/*.gschema.xml   real GNOME schemas (desktop, dash-to-dock, ...); without it the
                                                test compiles small stand-ins with the same key names and types
  CIORBA_TEST_PREVIEWS=/dir                     Welcome's previews/ (default-dark.jpg, default-light.jpg) for screenshots
  CIORBA_TEST_SHOTS=/dir                        write screenshots of the pages (dark + light + narrow) there
"""
import contextlib
import glob
import importlib.machinery
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "overlay/usr/lib/ciorba")
BIN = os.path.join(ROOT, "overlay/usr/bin")
BORS_SCHEMAS = os.path.join(ROOT, "overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas")
REDUCED = "--reduced" in sys.argv  # child run: no dock/touchpad/colour/extension schemas at all
SHOTS = "--shots" in sys.argv  # child run: only the screenshots, in a process whose settings were never touched

# ---- environment: set up BEFORE gi is imported so no real settings or files are ever touched --------------
TMP = tempfile.mkdtemp(prefix="gusturi-test-")
SCHEMA_DIR = os.path.join(TMP, "schemas")
os.makedirs(SCHEMA_DIR)
HOME_CFG = os.path.join(TMP, "gtk-4.0")
GTK3_CFG = os.path.join(TMP, "gtk-3.0")
KITTY_CFG = os.path.join(TMP, "kitty")
WALLS = os.path.join(TMP, "walls")
os.makedirs(WALLS)
os.environ.update({
    "DESKTOP_SESSION": "bors",  # polonic_session() switches it for the Polonic Desktop cases
    "GSETTINGS_BACKEND": "memory",
    "GSETTINGS_SCHEMA_DIR": SCHEMA_DIR,
    "CIORBA_LIB_DIR": LIB,
    "CIORBA_UI_CSS": os.path.join(ROOT, "overlay/usr/share/ciorba/ciorba-ui.css"),
    "CIORBA_GTK4_CONFIG_DIR": HOME_CFG,
    "CIORBA_GTK3_CONFIG_DIR": GTK3_CFG,
    "CIORBA_KITTY_CONFIG_DIR": KITTY_CFG,
    "CIORBA_KITTY_RELOAD": "0",  # never signal a real kitty from a test
    "CIORBA_SKEL_GTK4_DIR": os.path.join(ROOT, "overlay/etc/skel/.config/gtk-4.0"),
    "CIORBA_BORS_SCHEMA_DIR": os.path.join(TMP, "no-extension-dir"),  # the default schema source is used instead
    "CIORBA_WALLPAPER_DIR": WALLS,
    "CIORBA_STATE_DIR": os.path.join(TMP, "state"),
    # no session bus: every window of the test is its own local, non-unique app (with a bus, xvfb-run's X11
    # autolaunch starts one and the second GusturiApp of the run fails with "already exported")
    "DBUS_SESSION_BUS_ADDRESS": "unix:path=" + os.path.join(TMP, "no-session-bus"),
    "GTK_A11Y": "none",
    "GSK_RENDERER": "cairo",
    "GDK_BACKEND": "x11",
    "XDG_CONFIG_HOME": os.path.join(TMP, "config"),
    "XDG_DATA_HOME": os.path.join(TMP, "data"),
})
if REDUCED:  # hide the system's own schemas too (a dev box may have the dock / touchpad ones installed)
    os.environ["XDG_DATA_DIRS"] = os.path.join(TMP, "no-system-data") + os.pathsep + "/usr/share/icons-none"
if os.environ.get("CIORBA_TEST_PREVIEWS"):
    os.environ["CIORBA_PREVIEW_DIR"] = os.environ["CIORBA_TEST_PREVIEWS"]
else:
    os.environ["CIORBA_PREVIEW_DIR"] = os.path.join(TMP, "previews")  # missing: pictures stay blank
os.environ["PATH"] = os.path.join(TMP, "bin") + os.pathsep + os.environ.get("PATH", "")


def _stub(schema_id, path, keys, enums=""):
    body = "".join(keys)
    return (f'<schemalist>{enums}<schema id="{schema_id}" path="{path}">{body}</schema></schemalist>')


def _key(name, typ, default, extra=""):
    return f'<key name="{name}" type="{typ}"><default>{default}</default>{extra}<summary>x</summary></key>'


# keys the extension agent adds in 0.5 (exact names/types agreed); added here when the real schema lacks them yet
BORS_ANIM_KEYS = {
    "app-grid-animations": '<key name="app-grid-animations" type="b"><default>true</default><summary>a</summary></key>',
    "animation-speed": ('<key name="animation-speed" type="d"><range min="0.5" max="2.0"/><default>1.0</default>'
                        '<summary>s</summary></key>'),
}


def copy_bors_schema(directory):
    with open(os.path.join(BORS_SCHEMAS, "org.gnome.shell.extensions.bors.gschema.xml"), encoding="utf-8") as f:
        xml = f.read()
    for name, key in BORS_ANIM_KEYS.items():
        if f'name="{name}"' not in xml:
            xml = xml.replace("</schema>", key + "</schema>", 1)
    with open(os.path.join(directory, "org.gnome.shell.extensions.bors.gschema.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def write_stub_schemas(directory, with_desktop_extras=True):
    """Small stand-ins for the GNOME schemas (same key names and types as the real ones)."""
    files = {
        "org.gnome.desktop.interface.gschema.xml": _stub(
            "org.gnome.desktop.interface", "/org/gnome/desktop/interface/", [
                _key("color-scheme", "s", "'default'"), _key("gtk-theme", "s", "'Yaru'"), _key("icon-theme", "s", "'Yaru'"),
                _key("clock-show-weekday", "b", "false"), _key("show-battery-percentage", "b", "false"),
                _key("enable-hot-corners", "b", "true"), _key("enable-animations", "b", "true")]),
        "org.gnome.desktop.background.gschema.xml": _stub(
            "org.gnome.desktop.background", "/org/gnome/desktop/background/", [
                _key("picture-uri", "s", "'file:///usr/share/backgrounds/warty-final-ubuntu.png'"),
                _key("picture-uri-dark", "s", "'file:///usr/share/backgrounds/warty-final-ubuntu.png'"),
                _key("picture-options", "s", "'zoom'")]),
    }
    if with_desktop_extras:
        enums = ('<enum id="org.gnome.shell.extensions.dash-to-dock.position"><value value="0" nick="TOP"/>'
                 '<value value="1" nick="RIGHT"/><value value="2" nick="BOTTOM"/><value value="3" nick="LEFT"/></enum>')
        files["org.gnome.shell.extensions.dash-to-dock.gschema.xml"] = _stub(
            "org.gnome.shell.extensions.dash-to-dock", "/org/gnome/shell/extensions/dash-to-dock/", [
                '<key name="dock-position" enum="org.gnome.shell.extensions.dash-to-dock.position"><default>\'BOTTOM\'</default></key>',
                _key("dash-max-icon-size", "i", "48"), _key("intellihide", "b", "true"), _key("dock-fixed", "b", "false"),
                _key("extend-height", "b", "false"), _key("show-trash", "b", "true")], enums)
        files["org.gnome.desktop.peripherals.gschema.xml"] = _stub(
            "org.gnome.desktop.peripherals.touchpad", "/org/gnome/desktop/peripherals/touchpad/", [_key("tap-to-click", "b", "false")])
        files["org.gnome.settings-daemon.plugins.color.gschema.xml"] = _stub(
            "org.gnome.settings-daemon.plugins.color", "/org/gnome/settings-daemon/plugins/color/", [_key("night-light-enabled", "b", "false")])
        copy_bors_schema(directory)
    for name, xml in files.items():
        with open(os.path.join(directory, name), "w", encoding="utf-8") as f:
            f.write(xml)


real = os.environ.get("CIORBA_TEST_SCHEMAS")
if real and not REDUCED:
    for f in glob.glob(os.path.join(real, "*.xml")):
        shutil.copy(f, SCHEMA_DIR)
    copy_bors_schema(SCHEMA_DIR)
else:
    write_stub_schemas(SCHEMA_DIR, with_desktop_extras=not REDUCED)
subprocess.run(["glib-compile-schemas", SCHEMA_DIR], check=True)

os.makedirs(os.path.join(TMP, "bin"))
FAKE_MARK = os.path.join(TMP, "control-center-started")
fake = os.path.join(TMP, "bin", "gnome-control-center")
with open(fake, "w", encoding="utf-8") as f:
    f.write(f"#!/bin/sh\ntouch '{FAKE_MARK}'\n")
os.chmod(fake, os.stat(fake).st_mode | stat.S_IXUSR)

# Polonic Desktop: a small xfconf-query (list, get, set) over a JSON file, one monitor, and the settings manager
XFCONF_STATE = os.path.join(TMP, "xfconf.json")
SETTINGS_MARK = os.path.join(TMP, "settings-manager-started")
FAKE_XFCONF = f"""#!{sys.executable} -I
import json, sys
args = sys.argv[1:]
state = json.load(open({XFCONF_STATE!r}))
channel = state.setdefault(args[1], {{}})
if args[2:] == ["-l"]:
    print("\\n".join(channel))
elif "-s" in args:
    channel[args[3]] = args[-1]
    json.dump(state, open({XFCONF_STATE!r}, "w"))
else:
    print(channel[args[3]])
"""
for _name, _body in (("xfconf-query", FAKE_XFCONF),
                     ("xrandr", "#!/bin/sh\necho ' 0: +*HDMI-1 1920/510x1080/290+0+0  HDMI-1'\n"),
                     ("xfce4-settings-manager", f"#!/bin/sh\ntouch '{SETTINGS_MARK}'\n")):
    fake = os.path.join(TMP, "bin", _name)
    with open(fake, "w", encoding="utf-8") as f:
        f.write(_body)
    os.chmod(fake, 0o755)


def xfconf():
    with open(XFCONF_STATE, encoding="utf-8") as f:
        return json.load(f)


def desktop_shows(path):
    return set(xfconf()["xfce4-desktop"].values()) == {path}


@contextlib.contextmanager
def polonic_session():
    """A fresh Polonic profile; the Bors and dock schemas stay installed, as with both desktops on one system."""
    with open(XFCONF_STATE, "w", encoding="utf-8") as f:
        json.dump({"xfce4-desktop": {"/backdrop/screen0/monitor0/image-path": os.path.join(WALLS, "default-dark.jpg")}}, f)
    os.environ["DESKTOP_SESSION"] = "polonic"
    try:
        yield
    finally:
        os.environ["DESKTOP_SESSION"] = "bors"


sys.path.insert(0, LIB)
import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, Gtk  # noqa: E402

import ciorba_look as look  # noqa: E402


def load_script(name):
    path = os.path.join(BIN, name)
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


gusturi = load_script("ciorba-gusturi")
welcome = load_script("ciorba-welcome")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def pump(ms=60):
    ctx = GLib.MainContext.default()
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        while ctx.pending():
            ctx.iteration(False)
        time.sleep(0.004)


def make_jpeg(path, rgb):
    pix = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 64, 36)
    pix.fill(rgb)
    pix.savev(path, "jpeg", [], [])


make_jpeg(os.path.join(WALLS, "ciorba-de-seara.jpg"), 0x2B1810FF)
make_jpeg(os.path.join(WALLS, "smantana.jpg"), 0xFFF4DEFF)
# Like artwork/generate.py: default-*.jpg are symlinks to the newest release pair, here the classic one.
for _link, _target in (("default-dark.jpg", "ciorba-de-seara.jpg"), ("default-light.jpg", "smantana.jpg")):
    if not os.path.lexists(os.path.join(WALLS, _link)):
        os.symlink(_target, os.path.join(WALLS, _link))
for _name, _rgb in (
    ("patrunjel-de-seara.jpg", 0x1E3A1EFF),
    ("patrunjel-de-zi.jpg", 0xDCEFD4FF),
    ("lamaie-de-seara.jpg", 0x3D3212FF),
    ("lamaie-de-zi.jpg", 0xFFF3C4FF),
    ("sfecla-de-seara.jpg", 0x3A1628FF),
    ("sfecla-de-zi.jpg", 0xF5D6E4FF),
):
    make_jpeg(os.path.join(WALLS, _name), _rgb)
OWN_PICTURE = os.path.join(TMP, "my picture.jpg")
make_jpeg(OWN_PICTURE, 0x5B9A3CFF)

def bors():
    return look.bors_settings()


def iface():
    return look.interface_settings()


def descendants(widget):
    child = widget.get_first_child()
    while child is not None:
        yield child
        yield from descendants(child)
        child = child.get_next_sibling()


def find_rows(widget, title):
    return [w for w in descendants(widget) if isinstance(w, Adw.PreferencesRow) and w.get_title() == title]


# ------------------------------------------------------------------------------------------------------------
# pure logic and packaging (nothing here needs the dock/extension schemas)
# ------------------------------------------------------------------------------------------------------------
@test
def module_is_shared_and_welcome_has_no_copy():
    src = read(os.path.join(BIN, "ciorba-welcome"))
    assert "import ciorba_look" in src and "def write_accent" not in src and "def bors_settings" not in src
    gsrc = read(os.path.join(BIN, "ciorba-gusturi"))
    assert "import ciorba_look as look" in gsrc and "CIORBA_LIB_DIR" in gsrc and "/usr/lib/ciorba" in gsrc
    assert os.access(os.path.join(BIN, "ciorba-gusturi"), os.X_OK)


@test
def romanian_text_has_no_cedilla():
    for path in (os.path.join(BIN, "ciorba-gusturi"), os.path.join(LIB, "ciorba_look.py"),
                 os.path.join(LIB, "ciorba_theme.py"), os.path.join(ROOT, "artwork/generate.py"),
                 os.path.join(ROOT, "overlay/usr/share/applications/os.ciorba.Gusturi.desktop")):
        text = read(path)
        for bad in "şŞţŢ":
            assert bad not in text, (path, bad)


@test
def desktop_file_and_launcher_wiring():
    desktop = os.path.join(ROOT, "overlay/usr/share/applications/os.ciorba.Gusturi.desktop")
    text = read(desktop)
    for want in ("Name=Gusturi", "GenericName=Teme și aspect", "Exec=ciorba-gusturi", "Icon=os.ciorba.Gusturi",
                 "StartupWMClass=os.ciorba.Gusturi"):
        assert want in text, want
    keywords = [l for l in text.splitlines() if l.startswith("Keywords=")][0]
    for k in ("temă", "tema", "aspect", "culoare", "accent", "fundal", "dock", "bară", "întunecat", "luminos", "dark", "light",
              "theme", "appearance", "settings"):
        assert f"{k};" in keywords, k
    if shutil.which("desktop-file-validate"):
        r = subprocess.run(["desktop-file-validate", desktop], capture_output=True, text=True)
        assert r.returncode == 0 and not r.stdout.strip(), r.stdout + r.stderr
    favs = [l for l in read(os.path.join(ROOT, "overlay/usr/share/glib-2.0/schemas/90_ciorba.gschema.override")).splitlines()
            if l.startswith("favorite-apps=")][0]
    assert "'org.gnome.Settings.desktop', 'os.ciorba.Gusturi.desktop'" in favs, favs
    rename = read(os.path.join(ROOT, "overlay/usr/lib/ciorba/rename-apps.py"))
    row = [l for l in rename.splitlines() if '"org.gnome.Settings.desktop"' in l][0]
    assert '("Condimente", "Setări de sistem"' in row, row
    sys.path.insert(0, os.path.join(ROOT, "artwork"))
    import appicons
    assert "os.ciorba.Gusturi" in appicons.APP_ICONS and appicons.APP_ICONS["os.ciorba.Gusturi"]().startswith("<svg")


@test
def settings_helpers_tolerate_missing_schemas():
    assert look.schema_settings("org.example.NoSuchSchema") is None
    assert look.has_key(None, "x") is False
    assert gusturi.switch_row(None, "x", "t") is None and gusturi.spin_row(None, "x", "t", None, 0, 1) is None
    assert gusturi.combo_row_enum(None, "x", "t", None, [("A", "a")]) is None
    assert look.set_bors_accent(None, "parsley") is False
    look.apply_look(None, "prefer-dark", "Ciorba-dark")  # must not raise
    assert look.set_wallpaper(None, "/x.jpg") is False and look.current_wallpaper_path(None, True) is None


@test
def apply_look_writes_the_welcome_values():
    s = iface()
    look.apply_look(s, "prefer-dark", "Ciorba-dark")
    assert (s.get_string("color-scheme"), s.get_string("gtk-theme"), s.get_string("icon-theme")) == ("prefer-dark", "Ciorba-dark", "Ciorba")
    look.apply_look(s, "prefer-light", "Ciorba")
    assert (s.get_string("color-scheme"), s.get_string("gtk-theme"), s.get_string("icon-theme")) == ("prefer-light", "Ciorba", "Ciorba")
    assert [(l[2], l[3]) for l in look.LOOKS] == [("prefer-dark", "Ciorba-dark"), ("prefer-light", "Ciorba")]


@test
def wallpaper_helpers():
    shown = look.wallpapers()
    assert [t for t, _p, _n in shown] == [
        "Ciorbă de Seară", "Smântână",
        "Pătrunjel de Seară", "Pătrunjel de Zi",
        "Lămâie de Seară", "Lămâie de Zi",
        "Sfeclă de Seară", "Sfeclă de Zi",
    ], shown
    for accent_id, (light_name, dark_name) in look.ACCENT_WALLPAPERS.items():
        assert look.accent_wallpaper_pair(accent_id) == (
            os.path.join(WALLS, light_name), os.path.join(WALLS, dark_name)
        ), accent_id
    assert look.accent_wallpaper_pair("nope") is None
    bg = look.background_settings()
    assert look.set_wallpaper(bg, OWN_PICTURE)
    uri = Gio.File.new_for_path(OWN_PICTURE).get_uri()
    assert "%20" in uri and bg.get_string("picture-uri") == uri and bg.get_string("picture-uri-dark") == uri
    assert look.current_wallpaper_path(bg, True) == OWN_PICTURE and look.current_wallpaper_path(bg, False) == OWN_PICTURE
    light_p, dark_p = look.accent_wallpaper_pair("parsley")
    assert look.set_wallpaper_pair(bg, light_p, dark_p)
    assert look.current_wallpaper_path(bg, False) == light_p and look.current_wallpaper_path(bg, True) == dark_p
    assert look.set_wallpaper_pair(None, light_p, dark_p) is False
    # single-key fallback (no picture-uri-dark) must respect the current dark/light look
    single_dir = tempfile.mkdtemp(dir=TMP)
    with open(os.path.join(single_dir, "org.gnome.desktop.background.gschema.xml"), "w", encoding="utf-8") as f:
        f.write(_stub("org.gnome.desktop.background", "/org/gnome/desktop/background/",
                      [_key("picture-uri", "s", "'file:///default.png'")]))
    subprocess.run(["glib-compile-schemas", single_dir], check=True)
    src = Gio.SettingsSchemaSource.new_from_directory(single_dir, None, False)
    single_bg = Gio.Settings.new_full(src.lookup("org.gnome.desktop.background", False), None, None)
    assert look.set_wallpaper_pair(single_bg, light_p, dark_p, dark=True)
    assert look.current_wallpaper_path(single_bg, False) == dark_p
    assert look.set_wallpaper_pair(single_bg, light_p, dark_p, dark=False)
    assert look.current_wallpaper_path(single_bg, False) == light_p
    bg.set_string("picture-uri-dark", "")
    assert look.current_wallpaper_path(bg, True) is None


@test
def bors_accent_key_only_when_present():
    b = bors()
    assert b is not None
    if look.has_key(b, "accent-color"):  # the extension agent's key
        assert look.set_bors_accent(b, "parsley") and b.get_string("accent-color") == "#5b9a3c"
        assert look.set_bors_accent(b, "nope") is False
    else:  # key not in the schema yet: skipped silently
        assert look.set_bors_accent(b, "parsley") is False


@test
def accent_key_with_a_schema_that_has_it():
    """The extension schema gains `accent-color` (string, #rrggbb): prove the writer against such a schema."""
    d = tempfile.mkdtemp(dir=TMP)
    xml = read(os.path.join(BORS_SCHEMAS, "org.gnome.shell.extensions.bors.gschema.xml"))
    if 'name="accent-color"' not in xml:
        xml = xml.replace("</schema>", '<key name="accent-color" type="s"><default>\'#e2552b\'</default>'
                                         '<summary>a</summary></key></schema>')
    open(os.path.join(d, "org.gnome.shell.extensions.bors.gschema.xml"), "w", encoding="utf-8").write(xml)
    subprocess.run(["glib-compile-schemas", d], check=True)
    old = os.environ["CIORBA_BORS_SCHEMA_DIR"]
    os.environ["CIORBA_BORS_SCHEMA_DIR"] = d
    try:
        s = look.bors_settings()
        for accent_id, _n, bg, *_ in look.ACCENTS:
            assert look.set_bors_accent(s, accent_id) and s.get_string("accent-color") == bg.lower()
    finally:
        os.environ["CIORBA_BORS_SCHEMA_DIR"] = old


# ------------------------------------------------------------------------------------------------------------
# windows
# ------------------------------------------------------------------------------------------------------------
def gusturi_window(page=None, width=None):
    app = gusturi.GusturiApp(page)
    app.register(None)
    app.do_startup()
    win = gusturi.GusturiWindow(app, page)
    if width:
        win.set_default_size(width, 640)
    win.present()
    pump(150)
    return app, win


@test
def look_cards_apply_and_follow():
    app, win = gusturi_window()
    s, b = iface(), bors()
    picker = [w for w in descendants(win) if isinstance(w, look.LookPicker)][0]
    assert sorted(picker.buttons) == ["auto", "dark", "light"], sorted(picker.buttons)
    picker.buttons["light"].set_active(True)
    assert (s.get_string("color-scheme"), s.get_string("gtk-theme"), s.get_string("icon-theme")) == ("prefer-light", "Ciorba", "Ciorba")
    assert b.get_boolean("auto-theme-enabled") is False
    picker.buttons["dark"].set_active(True)
    assert (s.get_string("color-scheme"), s.get_string("gtk-theme")) == ("prefer-dark", "Ciorba-dark")
    kitty = os.path.join(KITTY_CFG, "ciorba-current.conf")
    assert "ciorba-look: dark" in read(kitty) and "include" not in read(kitty).split("ciorba-accent")[1]
    picker.buttons["light"].set_active(True)
    assert "include /etc/xdg/kitty/ciorba-light.conf" in read(kitty), "Oala follows the light look"
    picker.buttons["dark"].set_active(True)
    assert "ciorba-look: dark" in read(kitty)
    # "Automat": only the extension switch; the two interface keys are left to the extension
    picker.buttons["auto"].set_active(True)
    assert b.get_boolean("auto-theme-enabled") is True and s.get_string("color-scheme") == "prefer-dark"
    assert picker.current() == "auto"
    # the extension (or Settings) changing things from outside moves the cards
    b.set_boolean("auto-theme-enabled", False)
    s.set_string("color-scheme", "prefer-light")
    pump()
    assert picker.buttons["light"].get_active() and picker.current() == "light"
    s.set_string("color-scheme", "prefer-dark")
    pump()
    assert picker.buttons["dark"].get_active()
    # the hour rows follow the switch and write the extension keys
    hours = [g for g in descendants(win) if isinstance(g, Adw.PreferencesGroup) and g.get_title() == "Zi și noapte"][0]
    assert hours.get_sensitive() is False
    b.set_boolean("auto-theme-enabled", True)
    pump()
    assert hours.get_sensitive() is True and picker.buttons["auto"].get_active()
    day = find_rows(hours, "Ziua începe la")[0]
    night = find_rows(hours, "Seara începe la")[0]
    day.set_value(8)
    night.set_value(21)
    assert (b.get_uint("day-starts-hour"), b.get_uint("night-starts-hour")) == (8, 21)
    b.set_boolean("auto-theme-enabled", False)
    win.close()


@test
def accent_swatches_write_files_and_bors_key():
    app, win = gusturi_window("culoare")
    picker = win.accent_picker
    assert picker._saved_accent == "tomato"
    picker._accent_buttons["parsley"].set_active(True)
    assert look.read_accent(HOME_CFG) == "parsley"
    assert "ciorba-accent: parsley" in read(os.path.join(HOME_CFG, "gtk-dark.css"))
    if look.has_key(bors(), "accent-color"):
        assert bors().get_string("accent-color") == "#5b9a3c"
    note = picker.note.get_label()
    assert "roșii-tomată" in note and "Bara de sus" in note and "GTK3" in note and "Oala" in note, note  # honest limits
    # GTK3 apps and Oala follow (dark look: the in-memory default after the look test is prefer-dark)
    gtk3 = read(os.path.join(GTK3_CFG, "gtk.css"))
    assert "ciorba-accent: parsley" in gtk3 and "@define-color theme_selected_bg_color #5B9A3C;" in gtk3
    kitty = read(os.path.join(KITTY_CFG, "ciorba-current.conf"))
    assert "selection_background #5B9A3C" in kitty and "ciorba-accent: parsley" in kitty
    # the preview recolours on the spot
    prev = win.accent_preview.preview
    assert "#5B9A3C" in prev.term_lines[1].get_label(), prev.term_lines[1].get_label()
    assert look._PREVIEW_STATE["accent"] == "parsley"
    picker._accent_buttons["lemon"].set_active(True)
    assert "selection_foreground #2B1810" in read(os.path.join(KITTY_CFG, "ciorba-current.conf")), "dark text on lemon"
    picker._accent_buttons["tomato"].set_active(True)
    assert look.read_accent(HOME_CFG) == "tomato"
    assert "CiorbaOS accent" not in read(os.path.join(GTK3_CFG, "gtk.css")), "tomato removes the GTK3 block"
    assert "#E2552B" in prev.term_lines[1].get_label()
    win.close()


@test
def welcome_accent_picker_also_writes_the_key():
    app = welcome.WelcomeApp(False)
    app.register(None)
    app.do_startup()
    win = welcome.WelcomeWindow(app, False)
    win.present()
    pump(100)
    picker = [w for w in descendants(win) if isinstance(w, look.AccentPicker)][0]
    picker._accent_buttons["beet"].set_active(True)
    assert look.read_accent(HOME_CFG) == "beet"
    if look.has_key(bors(), "accent-color"):
        assert bors().get_string("accent-color") == "#a8366e"
    looks = [w for w in descendants(win) if isinstance(w, look.LookPicker)]
    if os.path.isdir(look.PREVIEW_DIR):  # Bun venit only shows the look picker when the previews are installed
        assert len(looks) == 1 and sorted(looks[0].buttons) == ["dark", "light"], "Bun venit keeps its two cards"
    look.write_accent("tomato")
    win.close()


@test
def wallpaper_cards_and_custom_picture():
    app, win = gusturi_window("fundal")
    bg = look.background_settings()
    pick = win.wallpaper_picker
    assert len(pick.buttons) == 8, len(pick.buttons)
    second = os.path.join(WALLS, "smantana.jpg")
    pick.buttons[second].set_active(True)
    assert look.current_wallpaper_path(bg, False) == second and look.current_wallpaper_path(bg, True) == second
    assert bg.get_string("picture-uri") == bg.get_string("picture-uri-dark") and bg.get_string("picture-uri").startswith("file:///")
    first = os.path.join(WALLS, "ciorba-de-seara.jpg")
    pick.buttons[first].set_active(True)
    assert look.current_wallpaper_path(bg, True) == first
    assert win.use_wallpaper(OWN_PICTURE) is True  # what the "Alege altă imagine…" dialog calls with the chosen file
    assert look.current_wallpaper_path(bg, False) == OWN_PICTURE and look.current_wallpaper_path(bg, True) == OWN_PICTURE
    assert not any(b.get_active() for b in pick.buttons.values()), "a picture of the user's own checks no card"
    assert "my picture.jpg" in win.custom_row.get_subtitle()
    assert win.use_wallpaper(None) is False
    # changed from outside: the cards follow
    bg.set_string("picture-uri", Gio.File.new_for_path(first).get_uri())
    bg.set_string("picture-uri-dark", Gio.File.new_for_path(first).get_uri())
    pump()
    assert pick.buttons[first].get_active()
    win.close()


@test
def default_symlinks_check_the_matching_card():
    bg = look.background_settings()
    look.apply_look(iface(), "prefer-dark", "Ciorba-dark")
    # Fresh install: the desktop holds default-*.jpg, which is the classic pair here; the card with the real file checks.
    look.set_wallpaper_pair(bg, os.path.join(WALLS, "default-light.jpg"), os.path.join(WALLS, "default-dark.jpg"))
    app, win = gusturi_window("fundal")
    pick = win.wallpaper_picker
    assert pick.buttons[os.path.join(WALLS, "ciorba-de-seara.jpg")].get_active()
    assert not pick.buttons[os.path.join(WALLS, "smantana.jpg")].get_active()
    assert look.same_file(None, None) is False and look.same_file("", os.path.join(WALLS, "smantana.jpg")) is False
    # Upgraded system: the setting names the classic file directly and still checks the classic card.
    look.set_wallpaper_pair(bg, os.path.join(WALLS, "smantana.jpg"), os.path.join(WALLS, "ciorba-de-seara.jpg"))
    pump()
    assert pick.buttons[os.path.join(WALLS, "ciorba-de-seara.jpg")].get_active()
    # A picture that is not in the list checks no card.
    assert win.use_wallpaper(OWN_PICTURE) is True
    assert not any(b.get_active() for b in pick.buttons.values())
    win.close()


@test
def accent_picker_applies_the_current_matching_wallpaper_pair():
    s = iface()
    bg = look.background_settings()
    default_light = os.path.join(WALLS, "default-light.jpg")
    default_dark = os.path.join(WALLS, "default-dark.jpg")
    look.set_wallpaper_pair(bg, default_light, default_dark)
    look.apply_look(s, "prefer-dark", "Ciorba-dark")
    look.write_accent("tomato")

    # Colors leave the wallpaper alone until the user applies the current pair.
    app, win = gusturi_window("culoare")
    picker = win.accent_picker
    picker._accent_buttons["lemon"].set_active(True)
    picker._accent_buttons["parsley"].set_active(True)
    assert look.current_wallpaper_path(bg, False) == default_light
    assert look.current_wallpaper_path(bg, True) == default_dark
    assert picker.wallpaper_button.get_sensitive()
    assert "Pătrunjel" in picker.wallpaper_row.get_subtitle()
    picker.wallpaper_button.emit("clicked")
    pump()
    p_light, p_dark = look.accent_wallpaper_pair("parsley")
    assert look.current_wallpaper_path(bg, False) == p_light
    assert look.current_wallpaper_path(bg, True) == p_dark
    assert not picker.wallpaper_button.get_sensitive()
    assert win.wallpaper_picker.buttons[p_dark].get_active()
    look.apply_look(s, "prefer-light", "Ciorba")
    pump()
    assert win.wallpaper_picker.buttons[p_light].get_active()
    assert not look.set_wallpaper_pair(bg, default_light, "/missing-wallpaper.png")
    assert look.current_wallpaper_path(bg, False) == p_light
    assert win.use_wallpaper(OWN_PICTURE)
    assert picker.wallpaper_button.get_sensitive()
    picker.wallpaper_button.emit("clicked")
    pump()
    win.close()

    # Bun venit uses the same action and settings.
    wapp = welcome.WelcomeApp(False)
    wapp.register(None)
    wapp.do_startup()
    wwin = welcome.WelcomeWindow(wapp, False)
    wwin.present()
    pump(100)
    wpicker = [w for w in descendants(wwin) if isinstance(w, look.AccentPicker)][0]
    wpicker._accent_buttons["lemon"].set_active(True)
    assert look.current_wallpaper_path(bg, False) == p_light
    assert look.current_wallpaper_path(bg, True) == p_dark
    assert wpicker.wallpaper_button.get_sensitive()
    assert "Lămâie" in wpicker.wallpaper_row.get_subtitle()
    wpicker.wallpaper_button.emit("clicked")
    pump()
    l_light, l_dark = look.accent_wallpaper_pair("lemon")
    assert look.current_wallpaper_path(bg, False) == l_light
    assert look.current_wallpaper_path(bg, True) == l_dark
    wwin.close()

    look.apply_look(s, "prefer-dark", "Ciorba-dark")
    look.set_wallpaper_pair(bg, default_light, default_dark)
    look.write_accent("tomato")


@test
def desktop_recipe():
    path = os.path.join(WALLS, "iarna.jpg")
    make_jpeg(path, 0x334477FF)
    try:
        app, win = gusturi_window("aspect")
        win.iface.set_boolean("enable-animations", False)
        page = win.stack.get_child_by_name("aspect")
        dock = look.schema_settings(gusturi.DOCK_SCHEMA)
        for title, image, mode, accent, side, speed in [
            ("La munte", "iarna.jpg", "dark", "beet", "LEFT", 0.8),
            ("Lămâie de vară", "lamaie-de-zi.jpg", "light", "lemon", "BOTTOM", 1.0),
            ("Smântână cu verdeață", "patrunjel-de-zi.jpg", "light", "parsley", "LEFT", 0.8),
            ("Seară cu sfeclă", "sfecla-de-seara.jpg", "dark", "beet", "BOTTOM", 0.8),
        ]:
            row, = find_rows(page, title)
            row.emit("activated")
            pump()
            assert look.current_wallpaper_path(win.background, mode == "dark") == os.path.join(WALLS, image)
            assert win.iface.get_string("color-scheme") == f"prefer-{mode}"
            assert look.read_accent(HOME_CFG) == accent
            assert dock.get_string("dock-position") == side
            assert win.bors.get_double("animation-speed") == speed
            assert not win.iface.get_boolean("enable-animations")
        win.bors.reset("animation-speed")
        dock.reset("dock-position")
        win.iface.set_boolean("enable-animations", True)
        win.close()
    finally:
        os.unlink(path)


@test
def dock_page_rows_write_keys():
    app, win = gusturi_window("dock")
    dock = look.schema_settings(gusturi.DOCK_SCHEMA)
    assert dock is not None
    pos = find_rows(win, "Poziția dock-ului")[0]
    assert pos.get_selected() == 1, "BOTTOM is the default: 'Jos'"
    pos.set_selected(0)
    assert dock.get_string("dock-position") == "LEFT"
    pos.set_selected(2)
    assert dock.get_string("dock-position") == "RIGHT"
    dock.set_string("dock-position", "BOTTOM")  # from outside
    pump()
    assert pos.get_selected() == 1
    size = find_rows(win, "Mărimea pictogramelor")[0]
    assert size.get_value() == 48
    size.set_value(32)
    assert dock.get_int("dash-max-icon-size") == 32
    size.set_value(200)  # the spin row clamps to the range of the key
    assert 16 <= dock.get_int("dash-max-icon-size") <= 64
    row = find_rows(win, "Ascunde automat dock-ul")[0]
    start_hidden = not dock.get_boolean("dock-fixed")
    assert row.get_active() is start_hidden
    row.set_active(not start_hidden)
    assert dock.get_boolean("dock-fixed") is start_hidden and dock.get_boolean("intellihide") is (not start_hidden)
    dock.set_boolean("dock-fixed", not start_hidden)  # a change from outside moves the switch
    assert row.get_active() is start_hidden
    for title, key, start in (("Dock pe toată latura", "extend-height", False),
                              ("Arată coșul de gunoi", "show-trash", True)):
        row = find_rows(win, title)[0]
        assert row.get_active() is start and dock.get_boolean(key) is start
        row.set_active(not start)
        assert dock.get_boolean(key) is (not start), key
    for title, schema, key in (("Ziua săptămânii în ceas", "org.gnome.desktop.interface", "clock-show-weekday"),
                               ("Procentul bateriei", "org.gnome.desktop.interface", "show-battery-percentage"),
                               ("Atingere pentru click", "org.gnome.desktop.peripherals.touchpad", "tap-to-click"),
                               ("Lumină de noapte", "org.gnome.settings-daemon.plugins.color", "night-light-enabled"),
                               ("Colțul activ", "org.gnome.desktop.interface", "enable-hot-corners")):
        row = find_rows(win, title)[0]
        s = Gio.Settings.new(schema)
        before = s.get_boolean(key)
        assert row.get_active() is before, title
        row.set_active(not before)
        assert s.get_boolean(key) is (not before), title
    win.close()


@test
def habits_page_binds_the_extension_keys():
    app, win = gusturi_window("obiceiuri")
    b = bors()
    for title, key in (("Întâmplări din oală", "soup-events-enabled"), ("Pauza de ciorbă", "break-reminder-enabled"),
                       ("Zi și noapte", "auto-theme-enabled")):
        row = find_rows(win, title)[0]
        row.set_active(not b.get_boolean(key))
        assert row.get_active() == b.get_boolean(key), key
    mins = find_rows(win, "Între pauze")[0]
    mins.set_value(35)
    assert b.get_uint("break-minutes") == 35
    b.set_boolean("auto-theme-enabled", False)
    win.close()


@test
def navigation_and_all_settings_row():
    app, win = gusturi_window(width=900)
    assert [p[0] for p in win.pages] == gusturi.PAGES, win.pages
    assert win.split.get_collapsed() is False
    for pid, title, _icon in win.pages:
        win.show_page(pid)
        assert win.stack.get_visible_child_name() == pid and win.content_page.get_title() == title
    # a requested page opens first
    win.close()
    app2, win2 = gusturi_window("dock")
    assert win2.stack.get_visible_child_name() == "dock"
    # "Toate setările" launches GNOME Settings (here the fake gnome-control-center on PATH)
    if os.path.exists(FAKE_MARK):
        os.remove(FAKE_MARK)
    win2.open_system_settings()
    for _ in range(40):
        if os.path.exists(FAKE_MARK):
            break
        pump(50)
    assert os.path.exists(FAKE_MARK), "GNOME Settings was not launched"
    win2.close()


@test
def narrow_window_collapses():
    app, win = gusturi_window("culoare", width=360)
    win.split.set_show_content(True)
    pump(200)
    assert win.split.get_collapsed() is True, "at 360 px the sidebar and the page must not sit side by side"
    assert win.toasts.get_width() <= win.get_width(), "page must fit so the header's close button stays visible"
    win.show_page("aspect", reveal=True)
    pump(200)
    assert win.toasts.get_width() <= win.get_width(), "recipe thumbnails must fit in the narrow page"
    win.close()


@test
def animations_page_rows_write_keys():
    app, win = gusturi_window("animatii")
    s, b = iface(), bors()
    assert win.stack.get_visible_child_name() == "animatii"
    sw = find_rows(win, "Animații")[0]
    assert sw.get_active() is True
    sw.set_active(False)
    assert s.get_boolean("enable-animations") is False
    extra = [g for g in descendants(win) if isinstance(g, Adw.PreferencesGroup) and g.get_title() == "Cât de repede amesteci"][0]
    assert extra.get_sensitive() is False, "the extension's knobs grey out when animations are off"
    s.set_boolean("enable-animations", True)
    pump()
    assert sw.get_active() is True and extra.get_sensitive() is True
    saver = find_rows(win, "Economizor de ecran")[0]
    assert saver.get_active() is b.get_boolean("screensaver-enabled") is True
    video = find_rows(win, "Peisaj")[0]
    assert video.get_selected() == 0
    video.set_selected(1)
    assert b.get_string("screensaver-video") == "carpati"
    video.set_selected(0)
    saver.set_active(False)
    assert b.get_boolean("screensaver-enabled") is False
    saver.set_active(True)
    grid = find_rows(win, "Aplicații care intră pe rând")[0]
    assert grid.get_active() is b.get_boolean("app-grid-animations") is True
    grid.set_active(False)
    assert b.get_boolean("app-grid-animations") is False
    grid.set_active(True)
    speed = find_rows(win, "Viteza animațiilor")[0]
    adj = speed.scale.get_adjustment()
    assert (adj.get_lower(), adj.get_upper(), adj.get_value()) == (0.5, 2.0, 1.0)
    adj.set_value(1.5)
    assert abs(b.get_double("animation-speed") - 1.5) < 1e-9
    assert win.demo_duration() == round(gusturi.DEMO_MS / 1.5)
    adj.set_value(9)  # clamped by the adjustment
    assert b.get_double("animation-speed") == 2.0 and win.demo_duration() == gusturi.DEMO_MS // 2
    b.set_double("animation-speed", 0.5)  # from outside: the scale follows
    pump()
    assert adj.get_value() == 0.5 and win.demo_duration() == gusturi.DEMO_MS * 2
    win.play_demo()
    assert win.demo_anim.get_duration() == gusturi.DEMO_MS * 2
    pump(50)
    win.demo_anim.skip()
    b.reset("animation-speed")
    win.close()


@test
def previews_on_aspect_and_culoare():
    for page in ("aspect", "culoare"):
        app, win = gusturi_window(page)
        prevs = [w for w in descendants(win.stack.get_child_by_name(page)) if isinstance(w, look.AccentPreview)]
        assert len(prevs) == 1, (page, prevs)
        win.close()
    # the look switches the sample between the broth and the cream Oala
    app, win = gusturi_window("aspect")
    prev = [w for w in descendants(win) if isinstance(w, look.AccentPreview)][0]
    picker = [w for w in descendants(win) if isinstance(w, look.LookPicker)][0]
    picker.buttons["light"].set_active(True)
    assert look._PREVIEW_STATE["dark"] is False and "#3F7A2A" in prev.term_lines[0].get_label()
    picker.buttons["dark"].set_active(True)
    assert look._PREVIEW_STATE["dark"] is True and "#7BB661" in prev.term_lines[0].get_label()
    css = look._preview_css("lemon", False)
    assert look.dock_preview_colours("lemon", False)["dot"] in css and "rgba(255, 244, 222, 0.85)" in css
    win.close()


@test
def gtk3_block_parses_in_gtk3():
    """GTK3 cannot be loaded next to GTK4: parse every generated block in a child process."""
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import gi; gi.require_version('Gtk', '3.0');"
            "from gi.repository import Gtk; import ciorba_theme as t; errs = []\n"
            "for a in t.ACCENTS:\n for d in (True, False):\n"
            "  p = Gtk.CssProvider(); p.connect('parsing-error', lambda _p, s, e: errs.append((a[0], d, s.get_start_line(), e.message)))\n"
            "  p.load_from_data((t.gtk3_block(a[0], d) or '/* */').encode())\n"
            "print(errs); sys.exit(1 if errs else 0)")
    r = subprocess.run([sys.executable, "-I", "-c", code, LIB], capture_output=True, text=True)
    if "Namespace Gtk not available for version 3.0" in r.stderr:
        print("    (skipped: no GTK3 typelib)")
        return
    assert r.returncode == 0, r.stdout + r.stderr[-800:]


@test
def look_sync_once_follows_the_scheme():
    helper = os.path.join(LIB, "look-sync")
    env = dict(os.environ)
    s = iface()
    look.write_accent("beet")
    for scheme, want in (("prefer-light", "ciorba-look: light"), ("prefer-dark", "ciorba-look: dark")):
        # the memory backend is per process: give the child the scheme through a keyfile-free route, a tiny schema default
        d = tempfile.mkdtemp(dir=TMP)
        for f in glob.glob(os.path.join(SCHEMA_DIR, "*.xml")):
            shutil.copy(f, d)
        xml_path = [p for p in glob.glob(os.path.join(d, "*.xml")) if "desktop.interface" in p or "org.gnome.desktop.interface" in read(p)][0]
        xml = read(xml_path).replace("<key name=\"color-scheme\" type=\"s\"><default>'default'</default>",
                                     f"<key name=\"color-scheme\" type=\"s\"><default>'{scheme}'</default>")
        if f"'{scheme}'" not in xml:
            print("    (skipped: real schemas in use, cannot preset the scheme)")
            look.write_accent("tomato")
            return
        open(xml_path, "w", encoding="utf-8").write(xml)
        subprocess.run(["glib-compile-schemas", d], check=True)
        env["GSETTINGS_SCHEMA_DIR"] = d
        r = subprocess.run([sys.executable, "-I", helper, "--once"], capture_output=True, text=True, env=env, timeout=30)
        assert r.returncode == 0, r.stderr
        assert want in read(os.path.join(KITTY_CFG, "ciorba-current.conf")), (scheme, r.stderr)
        assert "ciorba-accent: beet" in read(os.path.join(GTK3_CFG, "gtk.css"))
    look.write_accent("tomato")
    look.sync_followers(True, "tomato")


# ------------------------------------------------------------------------------------------------------------
# Polonic Desktop
# ------------------------------------------------------------------------------------------------------------
@test
def polonic_look_and_wallpaper_reach_xfconf():
    s, bg = iface(), look.background_settings()
    light, dark = os.path.join(WALLS, "default-light.jpg"), os.path.join(WALLS, "default-dark.jpg")
    look.set_wallpaper_pair(bg, light, dark)
    look.apply_look(s, "prefer-dark", "Ciorba-dark")
    assert bors() is not None and not os.path.exists(XFCONF_STATE), "a Bors session never touches xfconf"
    with polonic_session():
        assert look.bors_settings() is None and look.set_bors_accent(look.bors_settings(), "beet") is False
        look.apply_look(s, "prefer-light", "Ciorba")
        assert (s.get_string("color-scheme"), s.get_string("gtk-theme")) == ("prefer-light", "Ciorba")
        assert xfconf()["xsettings"] == {"/Net/ThemeName": "Ciorba", "/Net/IconThemeName": "Ciorba"}
        assert xfconf()["xfwm4"] == {"/general/theme": "Ciorba"}
        assert desktop_shows(light), xfconf()
        # a pair: the image of the current look is shown, both are remembered for the next switch
        p_light, p_dark = look.accent_wallpaper_pair("parsley")
        assert look.set_wallpaper_pair(bg, p_light, p_dark) and desktop_shows(p_light)
        look.apply_look(s, "prefer-dark", "Ciorba-dark")
        assert desktop_shows(p_dark) and look.current_wallpaper_path(bg, True) == p_dark
        assert look.current_wallpaper_path(bg, False) == p_light
        # a picture chosen in the desktop's own settings survives a change of look
        state = xfconf()
        state["xfce4-desktop"] = dict.fromkeys(state["xfce4-desktop"], OWN_PICTURE)
        with open(XFCONF_STATE, "w", encoding="utf-8") as f:
            json.dump(state, f)
        assert look.current_wallpaper_path(bg, True) == OWN_PICTURE
        look.apply_look(s, "prefer-light", "Ciorba")
        assert desktop_shows(OWN_PICTURE)
        assert not look.set_wallpaper(bg, "/missing.jpg") and desktop_shows(OWN_PICTURE)
        # xfconf cannot be changed: say so, and leave the remembered pair alone
        os.unlink(XFCONF_STATE)
        assert look.set_wallpaper(bg, OWN_PICTURE) is False and look.current_wallpaper_path(bg, False) == p_light
    look.apply_look(s, "prefer-dark", "Ciorba-dark")
    look.set_wallpaper_pair(bg, light, dark)


@test
def polonic_gusturi_shows_only_what_works_there():
    s, bg = iface(), look.background_settings()
    light, dark = os.path.join(WALLS, "default-light.jpg"), os.path.join(WALLS, "default-dark.jpg")
    look.set_wallpaper_pair(bg, light, dark)
    look.apply_look(s, "prefer-dark", "Ciorba-dark")
    dock = look.schema_settings(gusturi.DOCK_SCHEMA)
    assert dock is not None and bors() is not None, "the point of this test: both schemas are installed"
    b = bors()
    before = (dock.get_string("dock-position"), b.get_double("animation-speed"), b.get_string("accent-color"))
    with polonic_session():
        app, win = gusturi_window("dock")  # a page that does not exist here: the first one opens
        assert [p[0] for p in win.pages] == ["aspect", "culoare", "fundal"], win.pages
        assert win.stack.get_visible_child_name() == "aspect"
        for title in ("Mod ușor", "Ziua începe la", "Poziția dock-ului", "Lumină de noapte", "Atingere pentru click",
                      "Scalare fracționară (Wayland)", "Animații"):
            assert not find_rows(win, title), title
        texts = [w.get_label() for w in descendants(win) if isinstance(w, Gtk.Label) and w.get_label()]
        assert not [t for t in texts if "dock" in t.lower() or "Bors" in t or "XFCE" in t.upper()], texts
        assert sorted(win.look_picker.buttons) == ["dark", "light"]
        # a recipe: look, accent and wallpaper only
        row, = find_rows(win, "Lămâie de vară")
        assert row.get_subtitle() == "Luminos · lămâie", row.get_subtitle()
        row.emit("activated")
        pump()
        lemon = os.path.join(WALLS, "lamaie-de-zi.jpg")
        assert desktop_shows(lemon) and win.wallpaper_picker.buttons[lemon].get_active()
        assert look.read_accent(HOME_CFG) == "lemon" and xfconf()["xfwm4"]["/general/theme"] == "Ciorba"
        # the accent's pair, then the look: the desktop and the checked card follow
        win.accent_picker.wallpaper_button.emit("clicked")
        win.look_picker.buttons["dark"].set_active(True)
        pump()
        night = os.path.join(WALLS, "lamaie-de-seara.jpg")
        assert desktop_shows(night) and win.wallpaper_picker.buttons[night].get_active()
        assert not win.accent_picker.wallpaper_button.get_sensitive(), "the pair is applied"
        smantana = os.path.join(WALLS, "smantana.jpg")
        win.wallpaper_picker.buttons[smantana].set_active(True)
        pump()
        assert desktop_shows(smantana) and win.wallpaper_picker.buttons[smantana].get_active()
        win.open_system_settings()
        for _ in range(40):
            if os.path.exists(SETTINGS_MARK):
                break
            pump(50)
        assert os.path.exists(SETTINGS_MARK), "the settings manager was not launched"
        win.close()
        # look-sync at login, with a real Gio: a fresh process has no saved scheme (= light), xfconf has the dark theme
        look.ciorba_session.apply_theme("Ciorba-dark", "Ciorba", True)
        r = subprocess.run([sys.executable, "-I", os.path.join(LIB, "look-sync"), "--once"], capture_output=True, text=True,
                           timeout=30)
        assert r.returncode == 0 and xfconf()["xfwm4"]["/general/theme"] == "Ciorba", r.stderr
    assert before == (dock.get_string("dock-position"), b.get_double("animation-speed"), b.get_string("accent-color"))
    os.unlink(XFCONF_STATE)
    look.write_accent("tomato")
    look.sync_followers(True, "tomato")
    look.apply_look(s, "prefer-dark", "Ciorba-dark")
    look.set_wallpaper_pair(bg, light, dark)


# ------------------------------------------------------------------------------------------------------------
# screenshots (optional)
# ------------------------------------------------------------------------------------------------------------
def save_shot(win, path):
    w, h = win.get_width(), win.get_height()
    snap = Gtk.Snapshot()
    Gtk.WidgetPaintable.new(win).snapshot(snap, w, h)
    node = snap.to_node()
    texture = win.get_native().get_renderer().render_texture(node, None)
    texture.save_to_png(path)


@test
def screenshots():
    out = os.environ.get("CIORBA_TEST_SHOTS")
    if not out:
        print("    (skipped: set CIORBA_TEST_SHOTS=/dir to write PNGs)")
        return
    os.makedirs(out, exist_ok=True)
    if not SHOTS:  # the other tests changed settings and the accent: take the pictures in a fresh process
        r = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--shots"], capture_output=True, text=True, env=os.environ)
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
        return
    sm = Adw.StyleManager.get_default()
    look.apply_look(iface(), "prefer-dark", "Ciorba-dark")
    for scheme, tag in ((Adw.ColorScheme.FORCE_DARK, "dark"), (Adw.ColorScheme.FORCE_LIGHT, "light")):
        sm.set_color_scheme(scheme)
        for page in gusturi.PAGES:
            app, win = gusturi_window(page, width=800)
            win.set_default_size(800, 620)
            pump(500)
            save_shot(win, os.path.join(out, f"gusturi-{page}-{tag}.png"))
            win.close()
        with polonic_session():
            for page in gusturi.POLONIC_PAGES:
                app, win = gusturi_window(page, width=800)
                pump(400)
                save_shot(win, os.path.join(out, f"gusturi-polonic-{page}-{tag}.png"))
                win.close()
        os.unlink(XFCONF_STATE)
    sm.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
    for page in ("aspect", "culoare", "animatii", "dock"):
        app, win = gusturi_window(page, width=360)
        win.set_default_size(360, 640)
        pump(400)
        save_shot(win, os.path.join(out, f"gusturi-{page}-narrow-sidebar.png"))
        win.split.set_show_content(True)
        pump(500)
        save_shot(win, os.path.join(out, f"gusturi-{page}-narrow.png"))
        win.close()
    sm.set_color_scheme(Adw.ColorScheme.DEFAULT)


# ------------------------------------------------------------------------------------------------------------
# a build without the dock / touchpad / extension schemas: those controls just do not appear
# ------------------------------------------------------------------------------------------------------------
@test
def reduced_run_hides_missing_things():
    if REDUCED:
        app, win = gusturi_window()
        ids = [p[0] for p in win.pages]
        assert "obiceiuri" not in ids, ids  # no extension schema
        assert "aspect" in ids and "culoare" in ids and "fundal" in ids, ids
        picker = [w for w in descendants(win) if isinstance(w, look.LookPicker)][0]
        assert sorted(picker.buttons) == ["dark", "light"], "no automatic card without the extension schema"
        assert not find_rows(win, "Poziția dock-ului") and not find_rows(win, "Atingere pentru click")
        assert find_rows(win, "Colțul activ") or "dock" in ids  # plain interface keys still there
        assert "în dock" not in win.accent_picker.note.get_label() and "dock-ul" in win.accent_picker.note.get_label()
        assert "animatii" in ids and find_rows(win, "Animații"), "the system switch needs no extension"
        assert not find_rows(win, "Aplicații care intră pe rând") and not find_rows(win, "Viteza animațiilor")
        win.close()
        return
    r = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--reduced"], capture_output=True, text=True, env=os.environ)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    failed = 0
    ran = 0
    for fn in TESTS:
        if REDUCED and fn.__name__ != "reduced_run_hides_missing_things":
            continue
        if SHOTS and fn.__name__ != "screenshots":
            continue
        if only and fn.__name__ not in only:
            continue
        ran += 1
        try:
            fn()
            print(f"ok    {fn.__name__}")
        except Exception as exc:  # noqa: BLE001 - a test runner
            import traceback
            failed += 1
            print(f"FAIL  {fn.__name__}: {type(exc).__name__}: {exc}")
            traceback.print_exc()
    print(f"{ran - failed}/{ran} passed")
    shutil.rmtree(TMP, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
