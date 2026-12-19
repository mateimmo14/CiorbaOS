#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Checks for the pure parts of Bun venit's 0.4 additions (no display needed):

* the managed accent block in ~/.config/gtk-4.0/gtk.css and gtk-dark.css ("Condimentul tău"):
  idempotent, keeps the user's own CSS, handles missing files, round-trips the chosen accent, atomic write;
* contrast of every accent pair, the skel files, the shared CSS and the light Oala palette;
* the "Mai multă ciorbă" settings loader (schema present / missing).

Run:  /usr/bin/python3.12 -I tests/welcome-accent-test.py
"""
import importlib.machinery
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile

os.environ["GSETTINGS_BACKEND"] = "memory"  # never touch a real dconf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "overlay/usr/lib/ciorba")
os.environ["CIORBA_LIB_DIR"] = LIB  # ciorba-welcome imports ciorba_look from here instead of /usr/lib/ciorba
sys.path.insert(0, LIB)
WELCOME = os.path.join(ROOT, "overlay/usr/bin/ciorba-welcome")
UI_CSS = os.path.join(ROOT, "overlay/usr/share/ciorba/ciorba-ui.css")
SKEL = os.path.join(ROOT, "overlay/etc/skel/.config/gtk-4.0")
KITTY = os.path.join(ROOT, "overlay/etc/xdg/kitty")
BORS_SCHEMAS = os.path.join(ROOT, "overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas")

import ciorba_look as cw  # the shared logic (since 0.5 it lives in ciorba_look.py; Bun venit and Gusturi import it)

loader = importlib.machinery.SourceFileLoader("ciorba_welcome", WELCOME)
spec = importlib.util.spec_from_loader("ciorba_welcome", loader)
welcome = importlib.util.module_from_spec(spec)
loader.exec_module(welcome)

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def lum(hex_colour):
    h = hex_colour.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def contrast(a, b):
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# --- Bun venit still exposes what it always did -----------------------------------------------------------
@test
def welcome_uses_the_shared_module():
    for name in ("ACCENTS", "LOOKS", "write_accent", "read_accent", "bors_settings", "minutes_ro", "launch_desktop", "interface_settings"):
        assert getattr(welcome, name) is getattr(cw, name), name
    assert "ciorba_look" in read(WELCOME) and "class WelcomeWindow" in read(WELCOME)
    for gone in ("ACCENT_START", "def write_accent", "def bors_settings", "LOOKS = ["):
        assert gone not in read(WELCOME), f"{gone} should live in ciorba_look.py only"


# --- the accent table ----------------------------------------------------------------------------
@test
def accents_table():
    ids = [a[0] for a in cw.ACCENTS]
    assert len(ids) == len(set(ids)) and cw.DEFAULT_ACCENT == "tomato" and ids[0] == "tomato", ids
    assert {"tomato", "parsley", "lemon"} <= set(ids) and len(ids) >= 4, ids
    assert cw.accent_by_id("tomato")[2] == "#E2552B"
    assert cw.accent_by_id("parsley")[2] == "#5B9A3C"
    assert cw.accent_by_id("lemon")[2] == "#F2C14E"
    assert cw.accent_by_id("nope") is None


@test
def accents_readable():
    for accent_id, _name, bg, fg, text_light, text_dark in cw.ACCENTS:
        assert contrast(bg, fg) >= 3.5, (accent_id, "button text", contrast(bg, fg))
        assert contrast(text_light, "#FAFAFA") >= 4.5, (accent_id, "accent text on light", contrast(text_light, "#FAFAFA"))
        assert contrast(text_light, "#FFF4DE") >= 4.0, (accent_id, "accent text on cream")
        assert contrast(text_dark, "#231510") >= 4.5, (accent_id, "accent text on dark", contrast(text_dark, "#231510"))


# --- the block text --------------------------------------------------------------------------------
@test
def block_into_empty_text():
    for accent_id, *_ in cw.ACCENTS:
        for dark in (False, True):
            out = cw.apply_accent_block("", accent_id, dark)
            assert out == cw.accent_block(accent_id, dark)
            assert out.startswith("/* >>> CiorbaOS accent") and out.endswith("/* <<< CiorbaOS accent */\n")
            assert f"/* ciorba-accent: {accent_id} */" in out
            for name in ("accent_color", "accent_bg_color", "accent_fg_color"):
                assert f"@define-color {name} #" in out, name
    # dark file uses the lighter text accent, light file the darker one
    light = cw.accent_block("parsley", False)
    dark = cw.accent_block("parsley", True)
    assert "accent_color #3F7A2A" in light and "accent_color #8CC76A" in dark
    assert "accent_bg_color #5B9A3C" in light and "accent_bg_color #5B9A3C" in dark


@test
def idempotent_and_keeps_user_text():
    mine = "/* my own */\nwindow { border-radius: 4px; }\n\n"
    after = "\nbutton { color: red; }\n"
    start = cw.apply_accent_block(mine.rstrip("\n") + "\n", "tomato", False)
    once = cw.apply_accent_block(start + after, "lemon", False)
    twice = cw.apply_accent_block(once, "lemon", False)
    assert once == twice, "applying the same accent twice must not change anything"
    assert "window { border-radius: 4px; }" in once and "button { color: red; }" in once
    assert once.count("CiorbaOS accent (managed") == 1
    # the user's text before and after the block is untouched, and the block stays in the middle
    assert once.index("my own") < once.index(">>> CiorbaOS") < once.index("<<< CiorbaOS") < once.index("button { color: red; }")
    # switching away and back gives the original bytes
    back = cw.apply_accent_block(cw.apply_accent_block(once, "beet", False), "lemon", False)
    assert back == once


@test
def appends_after_user_text_without_block():
    base = "@define-color window_bg_color #231510;\n"
    out = cw.apply_accent_block(base, "beet", True)
    assert out.startswith(base) and out.endswith("/* <<< CiorbaOS accent */\n")
    assert cw.apply_accent_block(base.rstrip("\n"), "beet", True) == out  # missing final newline does not matter


@test
def duplicates_and_stray_markers():
    blk = cw.accent_block("parsley", False)
    out = cw.apply_accent_block("a{}\n" + blk + "b{}\n" + blk + "c{}\n", "beet", False)
    assert out.count(">>> CiorbaOS") == 1 and out.count("<<< CiorbaOS") == 1, out
    assert "a{}" in out and "b{}" in out and "c{}" in out and cw.read_accent_id(out) == "beet"
    # a hand-deleted end marker: the orphan start line goes away, the new block is appended once
    broken = "x{}\n" + blk.replace("/* <<< CiorbaOS accent */\n", "")
    fixed = cw.apply_accent_block(broken, "lemon", False)
    assert fixed.count(">>> CiorbaOS") == 1 and "x{}" in fixed and cw.read_accent_id(fixed) == "lemon", fixed


@test
def read_back():
    assert cw.read_accent_id("") == "tomato" and cw.read_accent_id("window{}\n") == "tomato"
    for accent_id, *_ in cw.ACCENTS:
        for dark in (False, True):
            assert cw.read_accent_id(cw.apply_accent_block("x{}\n", accent_id, dark)) == accent_id
    # the id comment edited away: fall back to the background colour
    blk = cw.accent_block("lemon", False).replace("/* ciorba-accent: lemon */\n", "")
    assert cw.read_accent_id(blk) == "lemon"
    # an unknown id with an unknown colour: default
    blk = cw.accent_block("lemon", False).replace("lemon", "kiwi").replace("#F2C14E", "#123456")
    assert cw.read_accent_id(blk) == "tomato"


# --- files -----------------------------------------------------------------------------------------
@test
def write_creates_from_skel_and_round_trips():
    with tempfile.TemporaryDirectory() as tmp:
        user = os.path.join(tmp, "home/.config/gtk-4.0")  # does not exist yet
        assert cw.read_accent(user) == "tomato"
        cw.write_accent("parsley", user, SKEL)
        assert sorted(os.listdir(user)) == ["gtk-dark.css", "gtk.css"], os.listdir(user)  # no temp files left
        light, dark = read(os.path.join(user, "gtk.css")), read(os.path.join(user, "gtk-dark.css"))
        assert "@define-color window_bg_color #231510;" in dark, "gtk-dark.css must start from the skel surfaces"
        assert "accent_color #3F7A2A" in light and "accent_color #8CC76A" in dark
        assert cw.read_accent(user) == "parsley"
        assert oct(os.stat(os.path.join(user, "gtk.css")).st_mode & 0o777) == "0o644"
        first = (light, dark)
        cw.write_accent("parsley", user, SKEL)  # idempotent
        assert (read(os.path.join(user, "gtk.css")), read(os.path.join(user, "gtk-dark.css"))) == first
        for accent_id, *_ in cw.ACCENTS:
            cw.write_accent(accent_id, user, SKEL)
            assert cw.read_accent(user) == accent_id


@test
def write_keeps_user_css_and_symlinks():
    with tempfile.TemporaryDirectory() as tmp:
        user = os.path.join(tmp, "gtk-4.0")
        real = os.path.join(tmp, "dotfiles")
        os.makedirs(user)
        os.makedirs(real)
        with open(os.path.join(real, "gtk.css"), "w", encoding="utf-8") as f:
            f.write("/* mine */\nheaderbar { min-height: 40px; }\n")
        os.symlink(os.path.join(real, "gtk.css"), os.path.join(user, "gtk.css"))
        cw.write_accent("lemon", user, SKEL)
        assert os.path.islink(os.path.join(user, "gtk.css")), "a symlinked gtk.css must stay a symlink"
        text = read(os.path.join(real, "gtk.css"))
        assert text.startswith("/* mine */\nheaderbar { min-height: 40px; }\n") and cw.read_accent_id(text) == "lemon"
        # gtk-dark.css did not exist: created from the skel, no user text to keep
        assert cw.read_accent(user) == "lemon" and os.path.exists(os.path.join(user, "gtk-dark.css"))
        # an existing user file wins over the skel one
        cw.write_accent("beet", user, SKEL)
        assert read(os.path.join(real, "gtk.css")).count("headerbar { min-height: 40px; }") == 1


@test
def write_without_skel_and_bad_id():
    with tempfile.TemporaryDirectory() as tmp:
        user = os.path.join(tmp, "u")
        cw.write_accent("tomato", user, os.path.join(tmp, "no-such-skel"))
        assert cw.read_accent(user) == "tomato"
        try:
            cw.write_accent("kiwi", os.path.join(tmp, "v"), SKEL)
        except ValueError:
            pass
        else:
            raise AssertionError("an unknown accent must be refused")
        assert not os.path.exists(os.path.join(tmp, "v")), "nothing may be written for a bad id"


@test
def failed_write_leaves_no_temp_file():
    with tempfile.TemporaryDirectory() as tmp:
        user = os.path.join(tmp, "gtk-4.0")
        os.makedirs(user)
        target = os.path.join(user, "gtk.css")
        os.makedirs(target)  # a directory where the file should go: os.replace must fail
        try:
            cw.write_accent("beet", user, SKEL)
        except OSError:
            pass
        else:
            raise AssertionError("expected OSError")
        assert [n for n in os.listdir(user) if n.startswith(".ciorba-accent-")] == [], os.listdir(user)


@test
def skel_files_hold_the_tomato_block():
    for name, dark in cw.GTK4_FILES:
        text = read(os.path.join(SKEL, name))
        assert cw.apply_accent_block(text, "tomato", dark) == text, f"{name}: skel block differs from what the writer produces"
        assert cw.read_accent_id(text) == "tomato"
        assert text.count("@define-color accent_bg_color") == 1, f"{name}: accent defined twice"
    assert "@define-color window_bg_color" in read(os.path.join(SKEL, "gtk-dark.css"))


# --- shared CSS ------------------------------------------------------------------------------------
@test
def shared_css_follows_the_accent():
    css = read(UI_CSS)
    hero = re.search(r"\n\.hero \{.*?\n\}", css, re.S).group(0)
    for fixed in ("#E2552B", "#F0703F", "#B8321E", "#FFF4DE"):
        assert fixed not in hero, f".hero still hard-codes {fixed}"
    assert "@accent_bg_color" in hero and "@accent_fg_color" in hero
    for sel in (".chip", ".app-card", ".wallpaper-choice", ".activity progressbar > trough > progress"):
        block = "\n".join(l for l in css.splitlines() if l.startswith(sel))
        assert "#E2552B" not in block and "#F0703F" not in block, sel
    for accent_id, _n, bg, fg, *_ in cw.ACCENTS:  # the swatch colours in the CSS are the table's
        m = re.search(r"button\.swatch-%s\s*\{\s*background-color:\s*(#[0-9A-Fa-f]{6});\s*color:\s*(#[0-9A-Fa-f]{6});" % accent_id, css)
        assert m, f"no swatch rule for {accent_id}"
        assert m.group(1).upper() == bg.upper() and m.group(2).upper() == fg.upper(), (accent_id, m.groups())


@test
def shared_css_parses():
    try:
        from gi.repository import Gtk
        prov = Gtk.CssProvider()
    except Exception as exc:  # no GTK in this interpreter
        print(f"    (skipped: {exc})")
        return
    errors = []
    prov.connect("parsing-error", lambda _p, section, err: errors.append((section.to_string(), err.message)))
    prov.load_from_path(UI_CSS)
    for accent_id, *_ in cw.ACCENTS:
        for dark in (False, True):
            prov.load_from_string(cw.accent_block(accent_id, dark))
    assert not errors, errors


# --- Oala ------------------------------------------------------------------------------------------
def kitty_options(path):
    out = {}
    for line in read(path).splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            key, _, value = line.partition(" ")
            out[key] = value.strip()
    return out


@test
def light_oala_palette():
    dark, light = kitty_options(os.path.join(KITTY, "kitty.conf")), kitty_options(os.path.join(KITTY, "ciorba-light.conf"))
    palette = {k for k in dark if re.fullmatch(r"color\d+", k) or k.endswith(("_background", "_foreground", "_color")) or k in ("background", "foreground", "cursor")}
    assert palette and palette == set(light), (sorted(palette ^ set(light)))
    bg = light["background"]
    for key in ["foreground", "url_color"] + [f"color{i}" for i in range(1, 16)]:
        assert contrast(light[key], bg) >= 4.5, (key, light[key], contrast(light[key], bg))
    assert contrast(light["selection_foreground"], light["selection_background"]) >= 3.5
    assert contrast(light["active_tab_foreground"], light["active_tab_background"]) >= 3.5
    assert contrast(light["inactive_tab_foreground"], light["inactive_tab_background"]) >= 4.5
    assert "ciorba-light.conf" in read(os.path.join(KITTY, "kitty.conf")), "kitty.conf must say how to switch"


# --- "Mai multă ciorbă" ----------------------------------------------------------------------------
@test
def minutes_plural():
    assert cw.minutes_ro(1) == "1 minut"
    assert [cw.minutes_ro(n) for n in (10, 15, 19)] == ["10 minute", "15 minute", "19 minute"]
    assert [cw.minutes_ro(n) for n in (20, 21, 50, 100, 119, 120)] == ["20 de minute", "21 de minute", "50 de minute", "100 de minute", "119 minute", "120 de minute"]


@test
def bors_settings_missing_and_present():
    old = os.environ.get("CIORBA_BORS_SCHEMA_DIR")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["CIORBA_BORS_SCHEMA_DIR"] = os.path.join(tmp, "nope")  # directory missing
            assert cw.bors_settings() is None
            os.environ["CIORBA_BORS_SCHEMA_DIR"] = tmp  # directory there, but no gschemas.compiled
            assert cw.bors_settings() is None
            compiler = shutil.which("glib-compile-schemas")
            if not compiler:
                print("    (present path skipped: no glib-compile-schemas)")
                return
            shutil.copy(os.path.join(BORS_SCHEMAS, "org.gnome.shell.extensions.bors.gschema.xml"), tmp)
            subprocess.run([compiler, "--strict", tmp], check=True)
            s = cw.bors_settings()
            assert s is not None
            schema = s.props.settings_schema
            for key in ("soup-events-enabled", "break-reminder-enabled", "auto-theme-enabled", "break-minutes"):
                assert schema.has_key(key), key
            assert s.get_boolean("soup-events-enabled") is True and s.get_boolean("break-reminder-enabled") is False
            s.set_boolean("auto-theme-enabled", True)  # memory backend: what a SwitchRow binding would do
            assert s.get_boolean("auto-theme-enabled") is True
            # a schema without the keys the section needs would still load; the window then skips those rows
    finally:
        if old is None:
            os.environ.pop("CIORBA_BORS_SCHEMA_DIR", None)
        else:
            os.environ["CIORBA_BORS_SCHEMA_DIR"] = old


def main():
    failed = 0
    for fn in TESTS:
        try:
            fn()
            print(f"ok    {fn.__name__}")
        except Exception as exc:  # noqa: BLE001 - a test runner
            failed += 1
            print(f"FAIL  {fn.__name__}: {type(exc).__name__}: {exc}")
    print(f"{len(TESTS) - failed}/{len(TESTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
