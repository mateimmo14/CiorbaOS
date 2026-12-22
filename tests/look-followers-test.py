#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Checks for ciorba_theme.py, the stdlib-only part of the look that reaches outside our own windows:

* the GTK3 managed block in ~/.config/gtk-3.0/gtk.css (idempotent, keeps the user's CSS, removed for tomato,
  readable colours, only Yaru colour names Yaru 24.04 really exports);
* Oala (kitty): the generated ciorba-current.conf (dark / light, accent), the include line in the system
  kitty.conf, the "which processes are kitty windows" rule and the reload switch;
* the dock-dot colour twin of the Bors extension's dotsColor() (compared with the real JS when node is there);
* sync_followers() writing only when something changed;
* the look-sync helper and its autostart file, and the xfce4-terminal colours it writes on Polonic Desktop
  (against a fake xfconf-query).

No display, no gi needed:  python3 -I tests/look-followers-test.py
"""
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "overlay/usr/lib/ciorba")
KITTY = os.path.join(ROOT, "overlay/etc/xdg/kitty")
EXT = os.path.join(ROOT, "overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os")
os.environ["CIORBA_KITTY_RELOAD"] = "0"  # never signal a real kitty from a test
sys.path.insert(0, LIB)
import ciorba_theme as t  # noqa: E402

# Named colours yaru-theme-gtk 24.04.2 defines in Yaru-red{,-dark}/gtk-3.0 (read from gtk.gresource,
# `gresource extract ... /com/ubuntu/themes/Yaru-red/3.0/gtk.css | grep @define-color`).
YARU_GTK3_NAMES = {
    "theme_fg_color", "theme_text_color", "theme_bg_color", "theme_base_color", "theme_selected_bg_color",
    "theme_selected_fg_color", "insensitive_bg_color", "insensitive_fg_color", "insensitive_base_color",
    "theme_unfocused_fg_color", "theme_unfocused_text_color", "theme_unfocused_bg_color", "theme_unfocused_base_color",
    "theme_unfocused_selected_bg_color", "theme_unfocused_selected_fg_color", "unfocused_insensitive_color", "borders",
    "unfocused_borders", "warning_color", "error_color", "success_color", "content_view_bg", "text_view_bg",
}

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def kitty_options(text):
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            key, _, value = line.partition(" ")
            out.setdefault(key, []).append(value.strip())
    return out


# --- GTK3 ---------------------------------------------------------------------------------------------------
@test
def gtk3_block_uses_only_yaru_names_and_the_accent():
    for accent_id, _n, bg, fg, text_light, text_dark in t.ACCENTS:
        for dark in (False, True):
            css = t.gtk3_css(accent_id, dark)
            names = set(re.findall(r"@define-color (\w+)", css))
            assert names and names <= YARU_GTK3_NAMES, names - YARU_GTK3_NAMES
            assert f"@define-color theme_selected_bg_color {bg};" in css and f"theme_selected_fg_color {fg};" in css
            assert (text_dark if dark else text_light) in css, "links use the readable text shade"
            assert css.count("{") == css.count("}"), "unbalanced braces"
            assert "#DA3450" not in css.upper()
            for needed in ("selection", "button.suggested-action", "switch:checked", "check:checked", "progressbar",
                           "entry:focus", "tab:checked", "*:link"):
                assert needed in css, (accent_id, needed)


@test
def gtk3_block_idempotent_keeps_user_css_and_is_removable():
    user = "/* my own */\nwindow { font-size: 12px; }\n"
    once = t.apply_gtk3_block(user, "parsley", True)
    assert once.startswith(user.rstrip("\n")) and t.GTK3_START in once and t.ACCENT_END in once
    assert t.apply_gtk3_block(once, "parsley", True) == once, "not idempotent"
    lemon = t.apply_gtk3_block(once, "lemon", False)
    assert lemon.count(t.GTK3_START) == 1 and "ciorba-accent: lemon (light)" in lemon and "parsley" not in lemon
    gone = t.apply_gtk3_block(lemon, "tomato", False)
    assert gone == user, repr(gone)  # tomato = what the Ciorba themes already carry: the block goes away
    assert t.apply_gtk3_block("", "tomato", True) == "" and t.gtk3_block("nope", True) == ""
    # user text after the block survives a removal, blank lines collapse
    sandwich = t.apply_gtk3_block(user, "beet", True) + "\n\nlabel { color: red; }\n"
    out = t.apply_gtk3_block(sandwich, "tomato", True)
    assert "label { color: red; }" in out and "window { font-size" in out and t.GTK3_START not in out and "\n\n\n" not in out
    # duplicated blocks collapse into one
    dup = t.apply_gtk3_block(user, "beet", True) + t.gtk3_block("lemon", True)
    assert t.apply_gtk3_block(dup, "parsley", True).count(t.GTK3_START) == 1


@test
def gtk3_text_on_light_accents_stays_dark():
    for accent_id, _n, bg, fg, *_ in t.ACCENTS:
        assert t.contrast(bg, fg) >= 3.5, accent_id
        if t.luminance(bg) > 0.4:  # lemon: dark text, never white
            assert t.luminance(fg) < 0.1, (accent_id, fg)
            assert f"color: {fg};" in t.gtk3_css(accent_id, True)


@test
def gtk3_file_writer():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "gtk.css")
        assert t.write_gtk3_accent("tomato", True, tmp) is False and not os.path.exists(path), "tomato needs no file"
        assert t.write_gtk3_accent("lemon", True, tmp) is True
        assert t.write_gtk3_accent("lemon", True, tmp) is False, "unchanged: no rewrite"
        assert t.write_gtk3_accent("lemon", False, tmp) is True and "(light)" in read(path)
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n/* mine */\n")
        assert t.write_gtk3_accent("tomato", False, tmp) is True
        assert read(path).strip() == "/* mine */"


# --- Oala ---------------------------------------------------------------------------------------------------
@test
def kitty_conf_dark_and_light():
    system = kitty_options(read(os.path.join(KITTY, "kitty.conf")))
    for accent_id, _n, bg, fg, text_light, _td in t.ACCENTS:
        dark = kitty_options(t.kitty_look_conf(accent_id, True))
        light = kitty_options(t.kitty_look_conf(accent_id, False))
        assert "include" not in dark, "the dark palette is the system default"
        assert light["include"] == ["/etc/xdg/kitty/ciorba-light.conf"]
        assert os.path.exists(os.path.join(KITTY, "ciorba-light.conf"))
        for opts, is_dark in ((dark, True), (light, False)):
            for key in opts:
                if key != "include":
                    assert key in system, f"{key} is not an option the system kitty.conf uses"
            assert opts["selection_background"] == [bg] and opts["selection_foreground"] == [fg]
            assert opts["active_tab_background"] == [bg] and opts["active_border_color"] == [bg]
            cursor = opts["cursor"][0]
            back = "#1B100C" if is_dark else "#FFF4DE"
            assert opts["cursor_text_color"] == [back]
            assert t.contrast(cursor, back) >= 3.0, (accent_id, is_dark, cursor)  # the beam must be seen
            assert t.contrast(bg, fg) >= 3.5
        assert f"ciorba-accent: {accent_id}" in t.kitty_look_conf(accent_id, True)
    assert t.kitty_look_conf("nope", True) == t.kitty_look_conf("tomato", True)
    assert kitty_options(t.kitty_look_conf("tomato", False, "/x/y/"))["include"] == ["/x/y/ciorba-light.conf"]


@test
def system_kitty_conf_includes_the_managed_file_last():
    lines = [ln.strip() for ln in read(os.path.join(KITTY, "kitty.conf")).splitlines() if ln.strip() and not ln.strip().startswith("#")]
    assert lines[-1] == "include ~/.config/kitty/ciorba-current.conf", lines[-1]
    # globinclude would need a relative pattern (kitty 0.32 runs Path(base).glob(), which rejects absolute ones)
    assert not any(ln.startswith("globinclude") for ln in lines)


@test
def kitty_writer_and_reload_switch():
    with tempfile.TemporaryDirectory() as tmp:
        assert t.write_kitty_look("beet", False, tmp) is True
        assert t.write_kitty_look("beet", False, tmp) is False
        assert "ciorba-look: light" in read(os.path.join(tmp, t.KITTY_CURRENT))
        assert t.write_kitty_look("beet", True, tmp) is True
    assert t.reload_kitty() == 0, "CIORBA_KITTY_RELOAD=0 must stop any signal"


@test
def kitty_process_rule():
    assert t.is_kitty_gui_cmdline(["kitty"]) and t.is_kitty_gui_cmdline(["/usr/bin/kitty", "--directory", "/x"])
    assert not t.is_kitty_gui_cmdline(["kitty", "@", "ls"]) and not t.is_kitty_gui_cmdline(["kitty", "+kitten", "icat"])
    assert t.is_kitty_gui_cmdline(["kitty", "+", "open", "x"]) and not t.is_kitty_gui_cmdline(["kitten", "icat"])
    assert not t.is_kitty_gui_cmdline(["bash"]) and not t.is_kitty_gui_cmdline([])
    with tempfile.TemporaryDirectory() as proc:
        for pid, argv in (("101", b"kitty\0"), ("102", b"kitty\0@\0ls\0"), ("103", b"/usr/bin/kitty\0--single-instance\0"),
                          ("104", b"bash\0"), ("self", b"kitty\0")):
            os.makedirs(os.path.join(proc, pid))
            with open(os.path.join(proc, pid, "cmdline"), "wb") as f:
                f.write(argv)
        os.makedirs(os.path.join(proc, "105"))  # a process that vanished: no cmdline
        assert t.kitty_gui_pids(proc) == [101, 103]
        assert t.kitty_gui_pids(proc, uid=os.getuid() + 12345) == [], "other users' processes are never touched"
    assert t.kitty_gui_pids("/nonexistent-proc") == []


# --- dock dots --------------------------------------------------------------------------------------------------
@test
def dock_dots_match_the_extension():
    ours = {(a[0], d): t.dock_dots_colour(a[2], d) for a in t.ACCENTS for d in (True, False)}
    assert ours[("lemon", True)] == "#F2C14E" and ours[("lemon", False)] != "#F2C14E"
    assert t.luminance(ours[("lemon", False)]) <= 0.35
    node = shutil.which("node")
    logic = os.path.join(EXT, "look-logic.js")
    if not node or not os.path.exists(logic):
        print("    (JS comparison skipped: no node or no look-logic.js)")
        return
    script = ("const m = await import(process.argv[1]); const out = {};"
              "for (const [id, hex] of JSON.parse(process.argv[2])) for (const look of ['dark', 'light'])"
              " out[id + ':' + look] = m.dotsColor(look, hex); console.log(JSON.stringify(out));")
    r = subprocess.run([node, "--input-type=module", "-e", script, "file://" + logic,
                        json.dumps([(a[0], a[2]) for a in t.ACCENTS])], capture_output=True, text=True)
    if r.returncode != 0 or "dotsColor" in r.stderr:
        print(f"    (JS comparison skipped: {r.stderr.strip()[:200]})")
        return
    js = json.loads(r.stdout)
    for (accent_id, dark), colour in ours.items():
        assert js[f"{accent_id}:{'dark' if dark else 'light'}"] == colour, (accent_id, dark, colour, js)


@test
def preview_colours_match_the_kitty_files():
    dark_sys = kitty_options(read(os.path.join(KITTY, "kitty.conf")))
    light_sys = kitty_options(read(os.path.join(KITTY, "ciorba-light.conf")))
    for accent_id, *_ in t.ACCENTS:
        for dark, sysopts in ((True, dark_sys), (False, light_sys)):
            c = t.kitty_preview_colours(accent_id, dark)
            conf = kitty_options(t.kitty_look_conf(accent_id, dark))
            assert c["background"] == sysopts["background"][0] and c["foreground"] == sysopts["foreground"][0]
            assert c["green"] == sysopts["color2"][0] and c["blue"] == sysopts["color4"][0]
            for key in ("selection_background", "selection_foreground", "cursor", "cursor_text_color"):
                assert c[key] == conf[key][0], (accent_id, dark, key)


# --- sync + helper ----------------------------------------------------------------------------------------------
@test
def sync_followers_writes_only_changes():
    with tempfile.TemporaryDirectory() as tmp:
        env = {"CIORBA_GTK4_CONFIG_DIR": os.path.join(tmp, "g4"), "CIORBA_GTK3_CONFIG_DIR": os.path.join(tmp, "g3"),
               "CIORBA_KITTY_CONFIG_DIR": os.path.join(tmp, "k"), "CIORBA_SKEL_GTK4_DIR": os.path.join(tmp, "noskel")}
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            assert t.sync_followers(True) == ["kitty"], "no accent saved = tomato: no GTK3 block, kitty file created"
            assert t.sync_followers(True) == []
            t.write_accent("lemon")
            assert t.sync_followers(True) == ["gtk3", "kitty"]
            assert t.sync_followers(False) == ["gtk3", "kitty"]
            assert "include /etc/xdg/kitty/ciorba-light.conf" in read(os.path.join(tmp, "k", t.KITTY_CURRENT))
            assert t.sync_followers(False, "tomato") == ["gtk3", "kitty"]
            assert read(os.path.join(tmp, "g3", "gtk.css")) == ""
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


@test
def look_sync_helper_and_autostart():
    helper = os.path.join(LIB, "look-sync")
    assert os.access(helper, os.X_OK)
    src = read(helper)
    assert "import ciorba_theme" in src and "Gtk" not in src.split('"""', 2)[2], "look-sync must not load GTK"
    desktop = os.path.join(ROOT, "overlay/etc/xdg/autostart/ciorba-look-sync.desktop")
    text = read(desktop)
    assert "Exec=/usr/lib/ciorba/look-sync" in text and "NoDisplay=true" in text
    for bad in "şŞţŢ":
        assert bad not in text and bad not in read(os.path.join(LIB, "ciorba_theme.py"))
    if shutil.which("desktop-file-validate"):
        r = subprocess.run(["desktop-file-validate", desktop], capture_output=True, text=True)
        assert r.returncode == 0 and not r.stdout.strip(), r.stdout + r.stderr


# Lists like `xfconf-query -l -v` 4.18 (padded names) and sets; the state is a JSON file next to it.
FAKE_XFCONF = r"""
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
assert args[:2] == ["-c", "xfce4-terminal"], args
with open(os.path.join(here, "state")) as f:
    state = json.load(f)
if args[2:] == ["-l", "-v"]:
    width = max(map(len, state), default=0) + 2
    print("\n".join(k.ljust(width) + v for k, v in sorted(state.items())) or 'Channel "xfce4-terminal" contains no properties.')
    sys.exit(0)
flag, prop, create, type_flag, kind, set_flag, value = args[2:]
assert (flag, create, type_flag, set_flag) == ("-p", "-n", "-t", "-s"), args
assert kind == ("bool" if prop.endswith("-use-default") else "string"), args
state[prop] = value
with open(os.path.join(here, "state"), "w") as f:
    json.dump(state, f)
"""


def load_look_sync():
    """The helper as a module, with an empty gi: these checks need no GLib."""
    gi = types.ModuleType("gi")
    gi.require_version = lambda *_: None
    repository = types.ModuleType("gi.repository")
    repository.Gio = repository.GLib = None
    loader = importlib.machinery.SourceFileLoader("look_sync", os.path.join(LIB, "look-sync"))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("look_sync", loader))
    with mock.patch.dict(sys.modules, {"gi": gi, "gi.repository": repository}), \
            mock.patch.dict(os.environ, {"CIORBA_LIB_DIR": LIB}), mock.patch.object(sys, "dont_write_bytecode", True):
        loader.exec_module(module)
    return module


@test
def polonic_terminal_follows_the_look():
    helper = load_look_sync()
    for dark, name in ((True, "kitty.conf"), (False, "ciorba-light.conf")):
        opts = kitty_options(read(os.path.join(KITTY, name)))
        assert helper.TERMINAL_PALETTE[dark].split(";") == [opts[f"color{i}"][0] for i in range(16)], name
    with tempfile.TemporaryDirectory() as tmp:
        fake, state = os.path.join(tmp, "xfconf-query"), os.path.join(tmp, "state")
        with open(fake, "w", encoding="utf-8") as f:
            f.write(f"#!{sys.executable} -I\n{FAKE_XFCONF}")
        os.chmod(fake, 0o755)

        def put(values):
            with open(state, "w", encoding="utf-8") as f:
                json.dump(values, f)

        def got():
            return json.loads(read(state))

        env = {"PATH": tmp, "DESKTOP_SESSION": "polonic", "CIORBA_GTK4_CONFIG_DIR": os.path.join(tmp, "g4"),
               "CIORBA_GTK3_CONFIG_DIR": os.path.join(tmp, "g3"), "CIORBA_KITTY_CONFIG_DIR": os.path.join(tmp, "k"),
               "CIORBA_SKEL_GTK4_DIR": os.path.join(tmp, "noskel")}
        with mock.patch.dict(os.environ, env):
            settings = types.SimpleNamespace(get_string=lambda _key: scheme)
            shipped = {"/font-name": "Ubuntu Sans Mono 12", "/color-background": "#1b100c"}
            t.write_accent("lemon")
            put(shipped)
            scheme = "prefer-light"
            assert helper.TERMINAL in helper.sync(settings)
            assert got() == {**shipped, **helper.terminal_colours("lemon", False)}
            assert got()["/color-background"] == "#FFF4DE" and got()["/color-selection"] == "#2B1810"
            assert helper.sync(settings) == [], "nothing changed: nothing written"
            scheme = "prefer-dark"
            assert helper.sync_terminal(True) is True and got()["/color-background"] == "#1B100C"
            # the user's own colours stay; a missing channel is not created (the terminal still imports terminalrc)
            for values in ({**shipped, "/color-background": "#002B36"}, {}):
                put(values)
                assert helper.sync_terminal(False) is False and got() == values
            put(shipped)
            for session in ("bors", "ubuntu"):
                os.environ["DESKTOP_SESSION"] = session
                assert helper.TERMINAL not in helper.sync(settings) and got() == shipped, session
            os.environ["DESKTOP_SESSION"] = "polonic"
            os.unlink(fake)
            assert helper.sync_terminal(False) is False, "no xfconf-query: no crash"


@test
def polonic_start_follows_the_saved_look():
    helper = load_look_sync()
    cs = helper.ciorba_session
    pair = ["/zi.jpg", "/seara.jpg"]

    def start(session, dark, xfconf_theme):
        with mock.patch.dict(os.environ, {"DESKTOP_SESSION": session}), \
                mock.patch.object(cs, "current_theme", return_value=xfconf_theme) as read_theme, \
                mock.patch.object(helper, "wallpaper_pair", return_value=pair), \
                mock.patch.object(cs, "apply_theme") as set_theme, \
                mock.patch.object(cs, "apply_wallpaper_of_look") as set_wallpaper:
            done = helper.align_desktop(dark)
        if session != "polonic":
            assert not read_theme.called, "Bors: xfconf is not even read"
        assert done is set_theme.called is set_wallpaper.called
        return done and (set_theme.call_args.args, set_wallpaper.call_args.args[:3])

    assert start("polonic", False, "Ciorba-dark") == (("Ciorba", "Ciorba", False), (False, *pair))
    assert start("polonic", True, "Ciorba") == (("Ciorba-dark", "Ciorba", True), (True, *pair))
    for session, dark, theme in (("polonic", True, "Ciorba-dark"), ("polonic", False, "Ciorba"),
                                 ("polonic", False, "Greybird"), ("polonic", False, None),
                                 ("bors", False, "Ciorba-dark"), ("ubuntu", False, "Ciorba-dark")):
        assert start(session, dark, theme) is False, (session, dark, theme)
    # at start only: once in main(), never from sync()
    with mock.patch.object(helper, "interface", return_value=types.SimpleNamespace(get_string=lambda _k: "prefer-dark")), \
            mock.patch.object(helper, "align_desktop") as align, \
            mock.patch.object(helper.theme, "sync_followers", return_value=[]), \
            mock.patch.dict(os.environ, {"DESKTOP_SESSION": "bors"}):
        assert helper.main(["--once"]) == 0
        helper.sync(helper.interface())
    align.assert_called_once_with(True)


def main():
    failed = 0
    for fn in TESTS:
        try:
            fn()
            print(f"ok    {fn.__name__}")
        except Exception as exc:  # noqa: BLE001 - a test runner
            import traceback
            failed += 1
            print(f"FAIL  {fn.__name__}: {type(exc).__name__}: {exc}")
            traceback.print_exc()
    print(f"{len(TESTS) - failed}/{len(TESTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
