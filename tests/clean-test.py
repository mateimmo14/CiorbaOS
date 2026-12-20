#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for ciorba-clean pure helpers, symlink safety, CLI guards, and optional GUI."""
import contextlib
import io
import os
import runpy
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "overlay/usr/bin/ciorba-clean"
mod = runpy.run_path(str(BIN), run_name="ciorba_clean_test")

format_size = mod["format_size"]
dir_size = mod["dir_size"]
thumbnails = mod["thumbnails"]
scan_cleanup = mod["scan_cleanup"]
clear_cache = mod["clear_cache"]
empty_trash = mod["empty_trash"]


def test_format_size():
    assert format_size(0) == "0 B"
    assert format_size(-50) == "0 B"
    assert format_size("invalid") == "0 B"
    assert format_size(512) == "512 B"
    assert format_size(1024) == "1,0 KiB"
    assert format_size(1536) == "1,5 KiB"
    assert format_size(1024 * 1024) == "1,0 MiB"
    assert format_size(5 * 1024**3 // 2) == "2,5 GiB"
    assert format_size(2 * 1024**4) == "2,0 TiB"


def test_dir_size_and_symlink_safety():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        outside = base / "outside"
        outside.mkdir()
        (outside / "secret.bin").write_bytes(b"X" * 5000)

        target = base / "target"
        target.mkdir()
        (target / "a.bin").write_bytes(b"A" * 120)
        sub = target / "sub"
        sub.mkdir()
        (sub / "b.bin").write_bytes(b"B" * 80)

        # Symlinks inside target must never escape or add outside bytes
        (target / "link_file.bin").symlink_to(outside / "secret.bin")
        (target / "link_dir").symlink_to(outside)
        (target / "broken").symlink_to(outside / "does_not_exist")

        assert dir_size(target) == 200

        # Hardlink inside the same tree should only be counted once
        os.link(target / "a.bin", sub / "a_hardlink.bin")
        assert dir_size(target) == 200

        # A symlink passed directly as the root path must return 0
        sym_root = base / "sym_root"
        sym_root.symlink_to(outside)
        assert dir_size(sym_root) == 0

        # Nonexistent path returns 0
        assert dir_size(base / "missing") == 0


def test_thumbnails():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        outside = base / "outside.png"
        outside.write_bytes(b"P" * 400)

        cache = base / "cache"
        normal = cache / "thumbnails/normal"
        large = cache / "thumbnails/large"
        normal.mkdir(parents=True)
        (normal / "one.png").write_bytes(b"1" * 100)
        (normal / "ignore.txt").write_bytes(b"2" * 50)
        (normal / "dir.png").mkdir()
        (normal / "link.png").symlink_to(outside)
        large.symlink_to(base)  # symlinked size dir must be skipped

        found = list(thumbnails(cache))
        assert len(found) == 1
        assert found[0][0] == normal / "one.png"
        assert found[0][1].st_size == 100

        # Symlinked thumbnails root must yield nothing
        sym_cache = base / "sym_cache"
        (sym_cache).mkdir()
        (sym_cache / "thumbnails").symlink_to(cache / "thumbnails")
        assert list(thumbnails(sym_cache)) == []


def test_scan_cleanup():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        cache = base / "cache"
        data_home = base / "data"
        apt_dir = base / "apt"
        dl_dir = base / "downloads"
        outside = base / "outside.dat"
        outside.write_bytes(b"Z" * 9999)

        (cache / "thumbnails/normal").mkdir(parents=True)
        (cache / "thumbnails/normal/t1.png").write_bytes(b"a" * 300)
        (cache / "thumbnails/x-large").mkdir(parents=True)
        (cache / "thumbnails/x-large/t2.png").write_bytes(b"b" * 200)
        (cache / "thumbnails/normal/escape.png").symlink_to(outside)

        trash_files = data_home / "Trash/files"
        trash_files.mkdir(parents=True)
        (trash_files / "old.txt").write_bytes(b"c" * 400)
        (trash_files / "folder").mkdir()
        (trash_files / "folder/nested.bin").write_bytes(b"d" * 100)
        (trash_files / "link").symlink_to(outside)

        apt_dir.mkdir()
        (apt_dir / "pkg.deb").write_bytes(b"e" * 700)
        (apt_dir / "link.deb").symlink_to(outside)

        dl_dir.mkdir()
        (dl_dir / "iso.img").write_bytes(b"f" * 2000)
        (dl_dir / "link.img").symlink_to(outside)

        with patch.dict(os.environ, {"XDG_DATA_HOME": str(data_home)}), \
             patch("shutil.which", return_value=None), \
             patch("subprocess.check_output", side_effect=subprocess.CalledProcessError(1, "gio")):
            result = scan_cleanup(cache_dir=cache, apt_dir=apt_dir, downloads_dir=dl_dir)

        assert result["thumbnails"]["bytes"] == 500
        assert result["thumbnails"]["count"] == 2
        assert result["trash"]["bytes"] == 500
        assert result["trash"]["count"] == 3  # old.txt, folder, link inside Trash/files
        assert result["apt"]["bytes"] == 700
        assert result["downloads"]["bytes"] == 2000
        assert result["downloads"]["reclaimable"] is False
        assert result["flatpak"]["available"] is False
        assert result["flatpak"]["bytes"] == 0
        # Downloads must NEVER be part of total_reclaimable
        assert result["total_reclaimable"] == 500 + 500 + 700
        assert result["total_bytes"] == 500 + 500 + 700 + 2000


def test_cli_guards():
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
        folder = Path(tmp) / "thumbnails/normal"
        folder.mkdir(parents=True)
        thumb = folder / "a.png"
        thumb.write_bytes(b"1234")
        keep = Path(tmp) / "keep.png"
        keep.write_bytes(b"5678")
        (folder / "sym.png").symlink_to(keep)

        with contextlib.redirect_stdout(io.StringIO()):
            with patch("builtins.input", return_value="no"):
                clear_cache()
                assert thumb.exists()
            with patch("builtins.input", return_value="YES"):
                clear_cache()
                assert not thumb.exists() and keep.exists() and (folder / "sym.png").is_symlink()

    with contextlib.redirect_stdout(io.StringIO()), \
         patch("subprocess.check_output", side_effect=["item1", "item1\nitem2"]), \
         patch("subprocess.run") as run_mock, \
         patch("builtins.input", return_value="YES"):
        empty_trash()
        run_mock.assert_not_called()

    with patch("builtins.input", return_value="0"), \
         contextlib.redirect_stdout(io.StringIO()):
        assert mod["main"](["--cli"]) == 0


def test_gui_optional():
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, GLib  # noqa: E402

    # Ensure gui_main builds the window cleanly when activated and exits
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
        "XDG_CACHE_HOME": tmp,
        "XDG_DATA_HOME": tmp,
        "CIORBA_UI_CSS": str(ROOT / "overlay/usr/share/ciorba/ciorba-ui.css"),
        "DBUS_SESSION_BUS_ADDRESS": "unix:path=" + os.path.join(tmp, "no-bus"),
        "GTK_A11Y": "none",
    }):
        # Quit right after activation
        orig_add = GLib.timeout_add
        def run_smoke():
            orig_add(250, lambda: (Adw.Application.get_default().quit(), False)[1])
            return mod["gui_main"](["ciorba-clean"])

        assert run_smoke() == 0


if __name__ == "__main__":
    test_format_size()
    test_dir_size_and_symlink_safety()
    test_thumbnails()
    test_scan_cleanup()
    test_cli_guards()
    test_gui_optional()
    print("Clean checks passed")
