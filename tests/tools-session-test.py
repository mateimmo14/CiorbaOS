#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Bun venit and the small tools in a Bors and in a Polonic session, with the Bors schema "installed" in both.

GTK is replaced by a stand-in that only records texts, so this needs no display, gi or GTK (runs on macOS too).
It checks what each session is shown, not how it looks.

Run:  python3 -I tests/tools-session-test.py
"""
import importlib.machinery
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import types
from unittest.mock import MagicMock, patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "overlay/usr/bin")
LIB = os.path.join(ROOT, "overlay/usr/lib/ciorba")
os.environ["CIORBA_LIB_DIR"] = LIB
sys.path.insert(0, LIB)

MADE = []  # every stand-in widget, in creation order


class Meta(type):
    def __getattr__(cls, name):  # Gtk.Label, Gtk.Align.CENTER, Adw.Toast.new ...
        if name.startswith("__"):
            raise AttributeError(name)
        value = Meta(name, (Widget,), {})
        setattr(cls, name, value)
        return value


class Widget(metaclass=Meta):
    def __init__(self, *args, **kwargs):
        self.kw = dict(kwargs)
        MADE.append(self)

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        if name.startswith("set_") and name[4:] in ("label", "title", "subtitle", "description", "button_label"):
            return lambda value: self.kw.__setitem__(name[4:], value)
        if name.startswith("get_") and name[4:] in ("title",):
            return lambda: self.kw.get(name[4:], "")
        return MagicMock(name=name)


class Namespace(types.ModuleType):
    def __getattr__(self, name):
        value = Meta(name, (Widget,), {})
        setattr(self, name, value)
        return value


repository = types.ModuleType("gi.repository")
for _name in ("Adw", "Gdk", "Gio", "GLib", "GObject", "Gtk"):
    setattr(repository, _name, Namespace(_name))
repository.GLib.get_user_config_dir = lambda: tempfile.gettempdir()
gi = types.ModuleType("gi")
gi.require_version = lambda *_: None
gi.repository = repository
sys.modules["gi"], sys.modules["gi.repository"] = gi, repository

look = MagicMock(name="ciorba_look")
look.LOOKS = look.ACCENTS = []
sys.modules["ciorba_look"] = look


def load(name):
    path = os.path.join(BIN, name)
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(mod)
    return mod


welcome = load("ciorba-welcome")
info = load("ciorba-info")
cheatsheet = load("ciorba-cheatsheet")
fetch = load("ciorbafetch")


def session(name):
    return patch.dict(os.environ, {"DESKTOP_SESSION": name,
                                   "XDG_CURRENT_DESKTOP": "XFCE" if name == "polonic" else "Bors:ubuntu:GNOME"})


def texts():
    return [v for w in MADE for k, v in w.kw.items()
            if k in ("label", "title", "subtitle", "description", "button_label") and isinstance(v, str)]


def window(name, live=False, missing=None, installed=()):
    """A Bun venit window built in session `name`; the Bors schema is there in both."""
    MADE.clear()
    look.reset_mock()
    look.has_key.return_value = True
    with tempfile.TemporaryDirectory() as tmp, session(name):
        path = os.path.join(tmp, "apps-not-installed")
        if missing is not None:
            with open(path, "w", encoding="utf-8") as f:
                f.write(missing)
        files = {k: __file__ if k in installed else os.path.join(tmp, "no-" + k) for k in welcome.SESSION_FILES}
        with patch.object(welcome, "MISSING_APPS", path), patch.object(welcome, "SESSION_FILES", files), \
                patch.object(welcome, "bors_settings", return_value=MagicMock(name="bors", **{"get_boolean.return_value": False})) as bors, \
                patch.object(welcome, "desktop_info", return_value=object()), \
                patch.object(welcome, "_combo_row_enum", return_value=None), \
                patch.object(welcome.lowend, "detect", return_value=MagicMock(weak=True, reasons=["low-ram"])):
            win = welcome.WelcomeWindow(MagicMock(), live)
            entries = win._shortcut_entries(True)
    return win, bors, entries


def test_welcome_bors():
    win, bors, entries = window("bors")
    assert bors.called and win._bors is not None
    assert [b.kw["label"] for b in win._step_buttons] == [
        "1. Aspect", "2. Masă & Mod ușor", "3. Obiceiuri & Vreme", "4. Aplicații"]
    shown = texts()
    assert "Bors Desktop · versiunea 2.0.0 „Perișoare”" in shown
    assert "Pornește Modul ușor" in shown, "the weak-PC suggestion stays on Bors"
    desktops = [e[3] for e in entries]
    assert {"org.gnome.Settings.desktop", "kitty.desktop", welcome.CONNECT_DESKTOP} <= set(desktops)


def test_welcome_polonic():
    for live in (False, True):
        win, bors, entries = window("polonic", live)
        assert not bors.called and win._bors is None and win._dock is None and win._color is None
        look.layout_chooser_group.assert_not_called()
        shown = texts()
        assert "Polonic Desktop · versiunea 2.0.0 „Perișoare”" in shown
        assert not [t for t in shown if "Bors" in t or "Mod ușor" in t or "Modul ușor" in t or "XFCE" in t.upper()], shown
        assert not [t for t in shown if " dock" in t], shown
        if not live:
            assert [b.kw["label"] for b in win._step_buttons] == ["1. Aspect", "2. Aplicații"]
    desktops = [e[3] for e in entries]
    assert {"xfce-settings-manager.desktop", "xfce4-terminal.desktop", "org.gnome.Epiphany.desktop"} <= set(desktops)
    assert not {"org.gnome.Settings.desktop", "kitty.desktop", welcome.CONNECT_DESKTOP} & set(desktops)


def test_missing_file():
    assert welcome.parse_missing(["vlc\n", "\n", "drivere\n", "desktop:polonic\n"]) == (["vlc"], True, ["polonic"])
    apps = "Unele aplicații alese la instalare"
    window("bors", missing="desktop:polonic\n")
    shown = texts()
    assert "Polonic Desktop nu s-a instalat. Calculatorul funcționează normal fără el." in shown
    assert "Încearcă din nou" in shown and not [t for t in shown if apps in t or "desktop:" in t]
    window("polonic", missing="desktop:bors\nvlc\n")
    shown = texts()
    assert "Bors Desktop nu s-a instalat. Calculatorul funcționează normal fără el." in shown
    assert "Încearcă din nou" in shown, "Bors can be retried too"
    assert [t for t in shown if apps in t and "(vlc)" in t]
    window("bors", missing="desktop:polonic\ndesktop:kde\n", installed=("polonic",))  # installed since, unknown id
    assert not [t for t in texts() if "nu s-a instalat" in t or apps in t]
    window("bors", missing="")  # as before: an empty file still shows the plain banner
    assert [t for t in texts() if apps in t]


def test_retry_runs_the_store_helper():
    with tempfile.TemporaryDirectory() as tmp:
        manager = os.path.join(tmp, "default-display-manager")

        def answer(code, after="/usr/sbin/lightdm"):
            def run(*_args, **_kwargs):
                with open(manager, "w", encoding="utf-8") as f:
                    f.write(after + "\n")
                return MagicMock(returncode=code)
            return run

        with patch.object(welcome, "LOGIN_MANAGER_FILE", manager):
            for code, after, want in ((0, "/usr/sbin/lightdm", "ok"), (0, "/usr/sbin/gdm3", "restart"),
                                      (4, "/usr/sbin/lightdm", "login"), (1, "/usr/sbin/lightdm", "failed"),
                                      (126, "/usr/sbin/lightdm", "failed")):
                answer(0)()  # before
                with patch("subprocess.run", side_effect=answer(code, after)) as run:
                    assert welcome.install_desktop("bors") == want, (code, after)
                assert [c.args[0] for c in run.call_args_list] == [
                    ["pkexec", welcome.STORE_HELPER, "desktop-install", "bors"]]
            with patch("subprocess.run", side_effect=OSError):
                assert welcome.install_desktop("polonic") == "failed"


def test_retry_tells_what_happens_next():
    win, _bors, _entries = window("polonic")
    for result, words, button in (("restart", "Repornește calculatorul", ""), ("login", "nu s-au putut actualiza", ""),
                                  ("failed", "Bors Desktop nu s-a instalat", "Încearcă din nou")):
        with patch.object(welcome, "SESSION_FILES", {"bors": "/no/such/file"}):
            banner = win._desktop_banner("bors")
        with patch.object(welcome, "install_desktop", return_value=result) as install, \
                patch.object(welcome.GLib, "idle_add", side_effect=lambda call, *args: call(*args)), \
                patch.object(welcome.threading, "Thread", side_effect=lambda target, daemon: MagicMock(start=target)):
            win._retry_desktop(banner, "bors", "Bors Desktop")
        install.assert_called_once_with("bors")
        assert words in banner.kw["title"] and banner.kw["button_label"] == button, banner.kw


def test_info_and_fetch():
    for name, want in (("bors", "Bors Desktop"), ("polonic", "Polonic Desktop")):
        with session(name):
            assert fetch.desktop() == want
            with patch.object(info.Path, "read_text", return_value="model name : x\n"), \
                    patch.object(info.os, "sysconf", return_value=4096):
                assert info.hardware()[0] == ("Desktop", want)
            MADE.clear()
            info.connection(MagicMock())
            shown = texts()
            assert ("Activează și deschide GSConnect" in shown) == (name == "bors"), shown
            assert any("are nevoie de Bors Desktop" in t for t in shown) == (name == "polonic"), shown


def test_cheatsheet():
    with session("bors"):
        assert cheatsheet.tables() == (cheatsheet.SHORTCUTS, cheatsheet.DICTIONARY)
    with session("polonic"):
        shortcuts, dictionary = cheatsheet.tables()
    text = repr(shortcuts) + repr([d[:3] for d in dictionary])
    for bad in ("Super+K", "Super+V", "Super+/", "GNOME", "Nautilus", "Kitty", "Bors", "XFCE", "Xfce"):
        assert bad not in text, bad
    ids = {name: did for name, _real, _desc, did in dictionary}
    assert ids["Cămara"] == "thunar.desktop" and ids["Oala"] == "xfce4-terminal.desktop"
    assert "Murături" not in ids and len(ids) == len(dictionary)
    with open(os.path.join(ROOT, "overlay/etc/xdg/xdg-polonic/xfce4/xfconf/xfce-perchannel-xml/"
                                 "xfce4-keyboard-shortcuts.xml"), encoding="utf-8") as f:
        keys = f.read()
    for key in ("&lt;Alt&gt;F1", "&lt;Super&gt;t", "&lt;Super&gt;e", "&lt;Super&gt;l", "&lt;Super&gt;d", "&lt;Super&gt;p",
                "&lt;Super&gt;r", "&lt;Super&gt;Left", "&lt;Super&gt;Up", "&lt;Primary&gt;&lt;Shift&gt;Escape"):
        assert f'name="{key}"' in keys, f"the cheatsheet lists a key Polonic does not set: {key}"


def test_settings_launcher():
    with tempfile.TemporaryDirectory() as tmp:
        for cmd in ("xfce4-settings-manager", "xfce4-display-settings", "pavucontrol"):
            with open(os.path.join(tmp, cmd), "w") as f:
                f.write(f"#!/bin/sh\necho {cmd} \"$@\"\n")
            os.chmod(f.name, 0o755)
        for args, want in (([], "xfce4-settings-manager"), (["display"], "xfce4-display-settings"),
                           (["sound"], "pavucontrol"), (["wifi-unknown"], "xfce4-settings-manager")):
            out = subprocess.run(["/bin/sh", os.path.join(BIN, "ciorba-settings"), *args], capture_output=True,
                                 text=True, env={"PATH": tmp, "DESKTOP_SESSION": "polonic"}, check=True).stdout
            assert out.strip() == want, (args, out)


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print(f"ok    {fn.__name__}")
    print(f"{len(tests)}/{len(tests)} passed")
