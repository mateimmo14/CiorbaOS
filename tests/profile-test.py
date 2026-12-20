#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit and integration tests for ciorba_profile.py (Pachet la pachet).

Run standalone without a display:
  /usr/bin/python3.12 -I tests/profile-test.py
"""
from datetime import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "overlay/usr/lib/ciorba")
BORS_SCHEMAS = os.path.join(
    ROOT, "overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas"
)

sys.path.insert(0, LIB)
import ciorba_profile as prof  # noqa: E402

assert "gi" not in sys.modules, "ciorba_profile must not import gi at module import time"

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class MockSettings:
    """Minimal duck-typed GSettings stand-in supporting has_key() or schema.has_key()."""

    def __init__(self, initial=None, allowed_keys=None, readonly_keys=None, use_schema_obj=False):
        self._data = dict(initial or {})
        self._allowed = set(allowed_keys) if allowed_keys is not None else set(self._data.keys())
        self._readonly = set(readonly_keys or ())
        if use_schema_obj:
            allowed = self._allowed

            class _Schema:
                @staticmethod
                def has_key(key):
                    return key in allowed

            class _Props:
                settings_schema = _Schema()

            self.props = _Props()
        else:
            self.has_key = lambda key: key in self._allowed

    def is_writable(self, key):
        return key not in self._readonly

    def get_string(self, key):
        return str(self._data[key])

    def set_string(self, key, val):
        self._data[key] = str(val)

    def get_boolean(self, key):
        return bool(self._data[key])

    def set_boolean(self, key, val):
        self._data[key] = bool(val)

    def get_int(self, key):
        return int(self._data[key])

    def set_int(self, key, val):
        self._data[key] = int(val)

    def get_uint(self, key):
        return int(self._data[key])

    def set_uint(self, key, val):
        self._data[key] = int(val)

    def get_double(self, key):
        return float(self._data[key])

    def set_double(self, key, val):
        self._data[key] = float(val)

    def get_strv(self, key):
        return list(self._data[key])

    def set_strv(self, key, val):
        self._data[key] = list(val)


@test
def constants_and_build_profile_canonical():
    assert prof.PROFILE_VERSION == 1
    p = prof.build_profile({
        "look": {"color-scheme": "prefer-dark", "gtk-theme": "Ciorba-dark", "enable-animations": True},
        "accent": "parsley",
        "layout": "traditional",
        "dock": {"dash-max-icon-size": 40, "show-trash": False},
        "bors": {"weather-city": "cluj", "break-minutes": 45, "animation-speed": 1.25},
        "wallpaper": {"picture-uri": "file:///usr/share/backgrounds/ciorba/patrunjel-de-zi.jpg"},
        "apps": {
            "flatpak": ["org.gimp.GIMP", "org.gimp.GIMP", "bad;id"],
            "apt": ["htop", "g++", "curl:amd64", "vim; rm -rf /"],
        },
    })
    assert p["format"] == "ciorba-profile"
    assert p["version"] == 1
    assert p["exported_at"].endswith("Z")
    dt = datetime.fromisoformat(p["exported_at"])
    assert dt.tzinfo is not None
    assert p["accent"] == "parsley"
    assert p["layout"] == "traditional"
    assert p["apps"]["flatpak"] == ["org.gimp.GIMP"]
    assert p["apps"]["apt"] == ["htop", "g++", "curl:amd64"]
    # Must be strictly JSON-serializable
    dumped = json.dumps(p, allow_nan=False)
    assert json.loads(dumped) == p


@test
def validate_profile_strict_checks_and_rejects_minimalist():
    for bad in (
        None,
        [],
        "ciorba-profile",
        42,
        {},
        {"format": "other", "version": 1, "layout": "clasic"},
        {"format": "ciorba-profile", "version": 2, "layout": "clasic"},
        {"format": "ciorba-profile", "version": True, "layout": "clasic"},
        {"format": "ciorba-profile", "version": "1", "layout": "clasic"},
        {"format": "ciorba-profile", "version": 1},  # missing layout
        {"format": "ciorba-profile", "version": 1, "layout": "minimalist"},
        {"format": "ciorba-profile", "version": 1, "layout": "MINIMALIST"},
        {"format": "ciorba-profile", "version": 1, "layout": "unknown"},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "exported_at": "not-a-date"},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "accent": "neon"},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "look": "bad"},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "look": {"color-scheme": "rainbow"}},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "dock": {"dash-max-icon-size": "48"}},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "bors": {"break-minutes": 999}},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "bors": {"animation-speed": True}},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "wallpaper": {"picture-uri": "https://evil/x.jpg"}},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "wallpaper": {"picture-uri": "file:///a/../b.jpg"}},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "apps": "bad"},
        {"format": "ciorba-profile", "version": 1, "layout": "clasic", "apps": {"apt": "htop"}},
    ):
        ok, err = prof.validate_profile(bad)
        assert ok is False and isinstance(err, str) and err, (bad, ok, err)

    for layout in ("clasic", "traditional", "compact"):
        ok, cleaned = prof.validate_profile({"format": "ciorba-profile", "version": 1, "layout": layout})
        assert ok is True and cleaned["layout"] == layout

    ok, custom = prof.validate_profile({"format": "ciorba-profile", "version": 1, "layout": "clasic", "accent": "#12AB34"})
    assert ok is True and custom["accent"] == "#12ab34"

    # build_profile must also reject minimalist
    try:
        prof.build_profile({"layout": "minimalist"})
        raise AssertionError("build_profile should reject minimalist")
    except ValueError:
        pass


@test
def package_and_flatpak_id_sanitization():
    ok, cleaned = prof.validate_profile({
        "format": "ciorba-profile",
        "version": 1,
        "layout": "compact",
        "apps": {
            "flatpak": [
                "  org.mozilla.firefox ",
                "com.valvesoftware.Steam",
                "io.github.foo_bar-1",
                "org.mozilla.firefox",
                "bad/path",
                "bad;cmd",
                "-leading-dash",
                "trailing-dash-",
                "org..double",
                123,
                "",
            ],
            "apt": [
                "htop",
                "g++",
                "libstdc++6",
                "curl:amd64",
                "python3-gi",
                "foo_bar.1+deb",
                "htop",
                "$(whoami)",
                "vim; rm -rf /",
                "--purge",
                "pkg-",
                "pkg\nnewline",
            ],
        },
    })
    assert ok is True
    assert cleaned["apps"]["flatpak"] == [
        "org.mozilla.firefox",
        "com.valvesoftware.Steam",
        "io.github.foo_bar-1",
    ]
    assert cleaned["apps"]["apt"] == [
        "htop",
        "g++",
        "libstdc++6",
        "curl:amd64",
        "python3-gi",
        "foo_bar.1+deb",
    ]


@test
def export_and_import_atomic_roundtrip_and_errors():
    with tempfile.TemporaryDirectory() as tmp:
        out_path = os.path.join(tmp, "nested", "my.ciorba")
        written = prof.export_profile(out_path, {
            "accent": "lemon",
            "layout": "clasic",
            "look": {"color-scheme": "prefer-light", "gtk-theme": "Ciorba"},
            "apps": {"apt": ["neovim"], "flatpak": ["org.gnome.Calculator"]},
        })
        assert os.path.isfile(out_path)
        assert [n for n in os.listdir(os.path.dirname(out_path)) if n.startswith(".ciorba-profile-")] == []
        loaded = prof.import_profile(out_path)
        assert loaded == written

        # Overwrite atomically
        written2 = prof.export_profile(out_path, {"accent": "beet", "layout": "compact"})
        assert prof.import_profile(out_path) == written2

        # Invalid JSON raises ValueError
        bad_json = os.path.join(tmp, "bad.ciorba")
        with open(bad_json, "w", encoding="utf-8") as f:
            f.write("{not valid json")
        try:
            prof.import_profile(bad_json)
            raise AssertionError("Expected ValueError on malformed JSON")
        except ValueError:
            pass

        # Invalid schema (minimalist) raises ValueError
        bad_layout = os.path.join(tmp, "minimalist.ciorba")
        with open(bad_layout, "w", encoding="utf-8") as f:
            json.dump({"format": "ciorba-profile", "version": 1, "layout": "minimalist"}, f)
        try:
            prof.import_profile(bad_layout)
            raise AssertionError("Expected ValueError on minimalist layout")
        except ValueError:
            pass


@test
def collect_current_profile_with_none_and_mocks():
    # Works cleanly when every setting and list callback is None or fails
    empty = prof.collect_current_profile(
        list_flatpaks=lambda: (_ for _ in ()).throw(FileNotFoundError("no flatpak")),
        list_apt=lambda: (_ for _ in ()).throw(OSError("no apt-mark")),
    )
    assert empty["format"] == "ciorba-profile"
    assert empty["version"] == 1
    assert empty["layout"] == "clasic"
    assert empty["apps"] == {"flatpak": [], "apt": []}

    # Also works cleanly with list_flatpaks=None and list_apt=None without crashing
    with tempfile.TemporaryDirectory() as empty_bin:
        old_path = os.environ.get("PATH")
        os.environ["PATH"] = empty_bin
        try:
            no_bins = prof.collect_current_profile()
        finally:
            if old_path is None:
                os.environ.pop("PATH", None)
            else:
                os.environ["PATH"] = old_path
    assert no_bins["apps"] == {"flatpak": [], "apt": []}

    iface = MockSettings({
        "color-scheme": "prefer-dark",
        "gtk-theme": "Ciorba-dark",
        "icon-theme": "Ciorba",
        "enable-animations": True,
    }, use_schema_obj=True)
    bors = MockSettings({
        "accent-color": "#F2C14E",
        "desktop-layout": "compact",
        "weather-city": "brasov",
        "widget-clock": True,
        "break-minutes": 40,
        "animation-speed": 1.5,
        "bors-search": ["<Super>k"],
    }, use_schema_obj=True)
    dock = MockSettings({
        "dock-position": "LEFT",
        "extend-height": True,
        "dash-max-icon-size": 36,
        "show-trash": False,
    })
    bg = MockSettings({
        "picture-uri": "file:///usr/share/backgrounds/ciorba/lamaie-de-zi.jpg",
        "picture-uri-dark": "file:///usr/share/backgrounds/ciorba/lamaie-de-seara.jpg",
        "picture-options": "zoom",
    })
    collected = prof.collect_current_profile(
        interface_s=iface,
        bors_s=bors,
        dock_s=dock,
        bg_s=bg,
        list_flatpaks=lambda: ["org.videolan.VLC", "bad;entry"],
        list_apt=lambda: ["git", "ripgrep", "git", "--evil"],
    )
    assert collected["accent"] == "lemon"
    assert collected["layout"] == "compact"
    assert collected["look"]["color-scheme"] == "prefer-dark"
    assert collected["dock"]["dash-max-icon-size"] == 36
    assert collected["bors"]["weather-city"] == "brasov"
    assert collected["bors"]["widget-clock"] is True
    assert collected["wallpaper"]["picture-options"] == "zoom"
    assert collected["apps"] == {"flatpak": ["org.videolan.VLC"], "apt": ["git", "ripgrep"]}


@test
def apply_profile_checks_keys_and_returns_summary():
    profile = prof.build_profile({
        "look": {"color-scheme": "prefer-light", "enable-animations": False},
        "accent": "beet",
        "layout": "traditional",
        "dock": {"dash-max-icon-size": 44, "show-trash": True},
        "bors": {"weather-city": "iasi", "widget-radio": True, "vm-screensaver-override": True},
        "wallpaper": {"picture-uri": "file:///usr/share/backgrounds/ciorba/sfecla-de-zi.jpg"},
        "apps": {"flatpak": ["org.gnome.Boxes"], "apt": ["tmux"]},
    })

    # All None -> everything skipped cleanly
    res_none = prof.apply_profile(profile)
    assert res_none["applied"] == []
    assert "accent" in res_none["skipped"]
    assert "layout" in res_none["skipped"]
    assert "look.color-scheme" in res_none["skipped"]
    assert res_none["apps"] == {"flatpak": ["org.gnome.Boxes"], "apt": ["tmux"]}

    # Partial schema: missing keys and readonly keys are skipped, present keys are applied
    iface = MockSettings(
        {"color-scheme": "prefer-dark"},
        allowed_keys={"color-scheme"},  # lacks enable-animations
        use_schema_obj=True,
    )
    bors = MockSettings(
        {"accent-color": "#e2552b", "desktop-layout": "clasic", "weather-city": "bucuresti", "widget-radio": False},
        allowed_keys={"accent-color", "desktop-layout", "weather-city", "widget-radio"},  # lacks vm-screensaver-override
        use_schema_obj=True,
    )
    dock = MockSettings(
        {"dock-position": "LEFT", "extend-height": False, "dock-fixed": True, "intellihide": False,
         "dash-max-icon-size": 48, "show-apps-at-top": False, "show-trash": False},
        readonly_keys={"show-trash"},
    )
    bg = MockSettings({"picture-uri": ""}, allowed_keys={"picture-uri"})

    summary = prof.apply_profile(profile, interface_s=iface, bors_s=bors, dock_s=dock, bg_s=bg)
    assert "look.color-scheme" in summary["applied"]
    assert "look.enable-animations" in summary["skipped"]
    assert "accent" in summary["applied"]
    assert "layout" in summary["applied"]
    assert "dock.dash-max-icon-size" in summary["applied"]
    assert "dock.show-trash" in summary["skipped"]
    assert "bors.weather-city" in summary["applied"]
    assert "bors.vm-screensaver-override" in summary["skipped"]
    assert "wallpaper.picture-uri" in summary["applied"]
    assert summary["apps"] == {"flatpak": ["org.gnome.Boxes"], "apt": ["tmux"]}

    assert iface.get_string("color-scheme") == "prefer-light"
    assert bors.get_string("accent-color") == "#a8366e"
    assert bors.get_string("desktop-layout") == "traditional"
    assert bors.get_string("weather-city") == "iasi"
    assert bors.get_boolean("widget-radio") is True
    # Layout preset applied extend-height=True, show-apps-at-top=True, then dock override set icon size=44
    assert dock.get_boolean("extend-height") is True
    assert dock.get_boolean("show-apps-at-top") is True
    assert dock.get_int("dash-max-icon-size") == 44
    assert dock.get_boolean("show-trash") is False


@test
def real_gio_settings_memory_backend_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        schema_dir = os.path.join(tmp, "schemas")
        os.makedirs(schema_dir)
        shutil.copy(
            os.path.join(BORS_SCHEMAS, "org.gnome.shell.extensions.bors.gschema.xml"),
            schema_dir,
        )
        stub_files = {
            "org.gnome.desktop.interface.gschema.xml": (
                '<schemalist><schema id="org.gnome.desktop.interface" path="/org/gnome/desktop/interface/">'
                '<key name="color-scheme" type="s"><default>\'prefer-dark\'</default></key>'
                '<key name="gtk-theme" type="s"><default>\'Ciorba-dark\'</default></key>'
                '<key name="icon-theme" type="s"><default>\'Ciorba\'</default></key>'
                '<key name="enable-animations" type="b"><default>true</default></key>'
                '<key name="clock-show-weekday" type="b"><default>true</default></key>'
                '<key name="show-battery-percentage" type="b"><default>true</default></key>'
                '<key name="enable-hot-corners" type="b"><default>false</default></key>'
                '</schema></schemalist>'
            ),
            "org.gnome.desktop.background.gschema.xml": (
                '<schemalist><schema id="org.gnome.desktop.background" path="/org/gnome/desktop/background/">'
                '<key name="picture-uri" type="s"><default>\'file:///usr/share/backgrounds/ciorba/smantana.jpg\'</default></key>'
                '<key name="picture-uri-dark" type="s"><default>\'file:///usr/share/backgrounds/ciorba/ciorba-de-seara.jpg\'</default></key>'
                '<key name="picture-options" type="s"><default>\'zoom\'</default></key>'
                '<key name="primary-color" type="s"><default>\'#2B1810\'</default></key>'
                '</schema></schemalist>'
            ),
            "org.gnome.shell.extensions.dash-to-dock.gschema.xml": (
                '<schemalist>'
                '<enum id="org.gnome.shell.extensions.dash-to-dock.position">'
                '<value value="0" nick="TOP"/><value value="1" nick="RIGHT"/>'
                '<value value="2" nick="BOTTOM"/><value value="3" nick="LEFT"/>'
                '</enum>'
                '<schema id="org.gnome.shell.extensions.dash-to-dock" path="/org/gnome/shell/extensions/dash-to-dock/">'
                '<key name="dock-position" enum="org.gnome.shell.extensions.dash-to-dock.position"><default>\'BOTTOM\'</default></key>'
                '<key name="dash-max-icon-size" type="i"><default>48</default></key>'
                '<key name="dock-fixed" type="b"><default>true</default></key>'
                '<key name="intellihide" type="b"><default>false</default></key>'
                '<key name="extend-height" type="b"><default>false</default></key>'
                '<key name="show-trash" type="b"><default>false</default></key>'
                '<key name="show-apps-at-top" type="b"><default>false</default></key>'
                '</schema></schemalist>'
            ),
        }
        for name, xml in stub_files.items():
            with open(os.path.join(schema_dir, name), "w", encoding="utf-8") as f:
                f.write(xml)
        subprocess.run(["glib-compile-schemas", schema_dir], check=True)

        os.environ["GSETTINGS_BACKEND"] = "memory"
        import gi
        gi.require_version("Gio", "2.0")
        from gi.repository import Gio

        src = Gio.SettingsSchemaSource.new_from_directory(schema_dir, None, False)

        def make_settings(schema_id, backend):
            return Gio.Settings.new_full(src.lookup(schema_id, False), backend, None)

        b1 = Gio.memory_settings_backend_new()
        iface1 = make_settings("org.gnome.desktop.interface", b1)
        bors1 = make_settings("org.gnome.shell.extensions.bors", b1)
        dock1 = make_settings("org.gnome.shell.extensions.dash-to-dock", b1)
        bg1 = make_settings("org.gnome.desktop.background", b1)

        iface1.set_string("color-scheme", "prefer-light")
        iface1.set_string("gtk-theme", "Ciorba")
        bors1.set_string("accent-color", "#5b9a3c")
        bors1.set_string("desktop-layout", "compact")
        bors1.set_string("weather-city", "timisoara")
        bors1.set_uint("break-minutes", 60)
        bors1.set_double("animation-speed", 1.5)
        dock1.set_string("dock-position", "LEFT")
        dock1.set_boolean("extend-height", True)
        dock1.set_int("dash-max-icon-size", 36)
        bg1.set_string("picture-uri", "file:///usr/share/backgrounds/ciorba/patrunjel-de-zi.jpg")

        collected = prof.collect_current_profile(
            interface_s=iface1,
            bors_s=bors1,
            dock_s=dock1,
            bg_s=bg1,
            list_flatpaks=lambda: ["org.mozilla.firefox"],
            list_apt=lambda: ["neovim"],
        )
        ciorba_file = os.path.join(tmp, "backup.ciorba")
        prof.export_profile(ciorba_file, collected)
        imported = prof.import_profile(ciorba_file)

        b2 = Gio.memory_settings_backend_new()
        iface2 = make_settings("org.gnome.desktop.interface", b2)
        bors2 = make_settings("org.gnome.shell.extensions.bors", b2)
        dock2 = make_settings("org.gnome.shell.extensions.dash-to-dock", b2)
        bg2 = make_settings("org.gnome.desktop.background", b2)

        res = prof.apply_profile(imported, interface_s=iface2, bors_s=bors2, dock_s=dock2, bg_s=bg2)
        assert "accent" in res["applied"]
        assert "layout" in res["applied"]
        assert "dock.animation-time" in res["skipped"] or res["skipped"] == []
        assert iface2.get_string("color-scheme") == "prefer-light"
        assert bors2.get_string("accent-color") == "#5b9a3c"
        assert bors2.get_string("desktop-layout") == "compact"
        assert bors2.get_string("weather-city") == "timisoara"
        assert bors2.get_uint("break-minutes") == 60
        assert bors2.get_double("animation-speed") == 1.5
        assert dock2.get_string("dock-position") == "LEFT"
        assert dock2.get_int("dash-max-icon-size") == 36
        assert bg2.get_string("picture-uri") == "file:///usr/share/backgrounds/ciorba/patrunjel-de-zi.jpg"


def main():
    failed = 0
    for fn in TESTS:
        try:
            fn()
            print(f"ok    {fn.__name__}")
        except Exception as exc:  # noqa: BLE001 - test runner
            import traceback
            failed += 1
            print(f"FAIL  {fn.__name__}: {type(exc).__name__}: {exc}")
            traceback.print_exc()
    print(f"{len(TESTS) - failed}/{len(TESTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
