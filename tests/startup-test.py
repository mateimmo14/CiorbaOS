#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for ciorba-startup autostart helpers and desktop entry."""
import configparser
import os
import runpy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "overlay/usr/bin/ciorba-startup"
DESKTOP = ROOT / "overlay/usr/share/applications/os.ciorba.Startup.desktop"

# Importing / running the module must not require PyGObject (gi).
mod = runpy.run_path(str(BIN), run_name="ciorba_startup_test")
load_autostart_entries = mod["load_autostart_entries"]
set_entry_enabled = mod["set_entry_enabled"]
filter_autostart_entries = mod["filter_autostart_entries"]


def _write_desktop(path, content):
    Path(path).write_text(content, encoding="utf-8")


def test_no_mandatory_gi_import():
    assert "gi" not in sys.modules


def test_merge_override_and_romanian_preference():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        sys_dir = base / "sys"
        usr_dir = base / "usr"
        sys_dir.mkdir()
        usr_dir.mkdir()

        _write_desktop(
            sys_dir / "alpha.desktop",
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Alpha English\n"
            "Name[ro]=Alfa Română\n"
            "Comment=English comment\n"
            "Comment[ro]=Comentariu în română\n"
            "Exec=alpha --tray %u\n",
        )
        _write_desktop(
            sys_dir / "beta.desktop",
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Beta System\n"
            "Comment=Starts beta\n"
            "Exec=beta-bin\n"
            "Hidden=false\n",
        )
        _write_desktop(
            sys_dir / "fallback.desktop",
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Fallback App\n"
            "Name[ro]=\n"
            "Comment=Plain comment\n"
            "Exec=fallback-bin\n",
        )

        # User override for beta.desktop plus a user-only entry gamma.desktop
        _write_desktop(
            usr_dir / "beta.desktop",
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Beta System\n"
            "Name[ro]=Beta Utilizator\n"
            "Comment=Overridden\n"
            "Exec=beta-bin\n"
            "Hidden=true\n",
        )
        _write_desktop(
            usr_dir / "gamma.desktop",
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Gamma User\n"
            "Exec=gamma-bin\n",
        )

        # Unreadable / malformed / non-desktop items must be skipped cleanly
        (sys_dir / "bad_utf8.desktop").write_bytes(b"\xff\xfe\xfd[Desktop Entry]\n")
        _write_desktop(sys_dir / "no_section.desktop", "Name=Orphan\nExec=orphan\n")
        _write_desktop(sys_dir / "malformed.desktop", "[Desktop Entry\nName=Broken\n")
        (sys_dir / "dir.desktop").mkdir()
        _write_desktop(sys_dir / "ignored.txt", "[Desktop Entry]\nName=Ignored\n")

        entries = load_autostart_entries(system_dir=sys_dir, user_dir=usr_dir)
        by_file = {e["filename"]: e for e in entries}

        assert set(by_file.keys()) == {
            "alpha.desktop",
            "beta.desktop",
            "fallback.desktop",
            "gamma.desktop",
        }

        alpha = by_file["alpha.desktop"]
        assert alpha["name"] == "Alfa Română"
        assert alpha["comment"] == "Comentariu în română"
        assert alpha["exec"] == "alpha --tray %u"
        assert alpha["hidden"] is False
        assert alpha["enabled"] is True
        assert alpha["source"] == "system"

        beta = by_file["beta.desktop"]
        assert beta["name"] == "Beta Utilizator"
        assert beta["comment"] == "Overridden"
        assert beta["hidden"] is True
        assert beta["enabled"] is False
        assert beta["source"] == "user"

        fallback = by_file["fallback.desktop"]
        assert fallback["name"] == "Fallback App"
        assert fallback["comment"] == "Plain comment"
        assert fallback["hidden"] is False

        gamma = by_file["gamma.desktop"]
        assert gamma["name"] == "Gamma User"
        assert gamma["hidden"] is False
        assert gamma["source"] == "user"


def test_toggle_hidden_without_touching_system_dir():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        sys_dir = base / "sys"
        usr_dir = base / "usr" / "autostart"
        sys_dir.mkdir()

        original_text = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Sunet pornire\n"
            "Name[ro]=Sunet de pornire\n"
            "Comment=Play login sound\n"
            "Exec=canberra-gtk-play -i desktop-login\n"
        )
        sys_file = sys_dir / "sound.desktop"
        _write_desktop(sys_file, original_text)

        # Disable system entry -> writes user override with Hidden=true, leaves system untouched
        written_path = Path(
            set_entry_enabled("sound.desktop", False, system_dir=sys_dir, user_dir=usr_dir)
        )
        assert written_path == usr_dir / "sound.desktop"
        assert written_path.is_file()
        assert sys_file.read_text(encoding="utf-8") == original_text
        assert list(p.name for p in sys_dir.iterdir()) == ["sound.desktop"]

        raw_disabled = written_path.read_text(encoding="utf-8")
        assert "Hidden=true" in raw_disabled
        assert "Exec=canberra-gtk-play -i desktop-login" in raw_disabled

        entries = load_autostart_entries(system_dir=sys_dir, user_dir=usr_dir)
        assert len(entries) == 1
        assert entries[0]["hidden"] is True
        assert entries[0]["enabled"] is False
        assert entries[0]["source"] == "user"

        # Re-enable -> updates user override to Hidden=false, still never touches system dir
        set_entry_enabled("sound.desktop", True, system_dir=sys_dir, user_dir=usr_dir)
        assert sys_file.read_text(encoding="utf-8") == original_text
        raw_enabled = written_path.read_text(encoding="utf-8")
        assert "Hidden=false" in raw_enabled

        entries = load_autostart_entries(system_dir=sys_dir, user_dir=usr_dir)
        assert entries[0]["hidden"] is False
        assert entries[0]["enabled"] is True

        # No leftover temporary files
        assert [p.name for p in usr_dir.iterdir()] == ["sound.desktop"]


def test_path_traversal_and_invalid_filenames_rejected():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        sys_dir = base / "sys"
        usr_dir = base / "usr"
        sys_dir.mkdir()
        usr_dir.mkdir()

        outside = base / "outside.desktop"
        _write_desktop(outside, "[Desktop Entry]\nName=Outside\nExec=true\n")

        bad_names = [
            "",
            "../outside.desktop",
            "..\\outside.desktop",
            "sub/app.desktop",
            "sub\\app.desktop",
            "foo..desktop",
            "plain.txt",
            ".desktop",
            "bad\x00.desktop",
        ]
        for bad in bad_names:
            raised = False
            try:
                set_entry_enabled(bad, False, system_dir=sys_dir, user_dir=usr_dir)
            except ValueError:
                raised = True
            assert raised, f"Expected ValueError for {bad!r}"

        assert outside.read_text(encoding="utf-8") == "[Desktop Entry]\nName=Outside\nExec=true\n"
        assert list(usr_dir.iterdir()) == []

        missing_raised = False
        try:
            set_entry_enabled("missing.desktop", False, system_dir=sys_dir, user_dir=usr_dir)
        except FileNotFoundError:
            missing_raised = True
        assert missing_raised


def test_filter_autostart_entries():
    entries = [
        {"filename": "a.desktop", "name": "Alfa", "comment": "Primul", "exec": "/usr/bin/a"},
        {"filename": "b.desktop", "name": "Beta", "comment": "Al doilea", "exec": "beta-cmd"},
    ]
    assert len(filter_autostart_entries(entries, "")) == 2
    assert [e["filename"] for e in filter_autostart_entries(entries, "PRIM")] == ["a.desktop"]
    assert [e["filename"] for e in filter_autostart_entries(entries, "beta-cmd")] == ["b.desktop"]
    assert filter_autostart_entries(entries, "inexistent") == []


def test_desktop_entry_file():
    assert DESKTOP.is_file()
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    cp.read(DESKTOP, encoding="utf-8")
    sec = cp["Desktop Entry"]
    assert sec["Name"] == "Ce fierbe la pornire"
    assert sec["Comment"] == "Gestionează aplicațiile care pornesc odată cu sistemul"
    assert sec["Keywords"] == "startup;autostart;boot;login;"
    assert sec["Categories"] == "Settings;System;"
    assert sec["Exec"] == "ciorba-startup"
    assert sec["StartupWMClass"] == "os.ciorba.Startup"


def main():
    test_no_mandatory_gi_import()
    test_merge_override_and_romanian_preference()
    test_toggle_hidden_without_touching_system_dir()
    test_path_traversal_and_invalid_filenames_rejected()
    test_filter_autostart_entries()
    test_desktop_entry_file()
    print("OK: startup-test.py passed all checks")


if __name__ == "__main__":
    main()
