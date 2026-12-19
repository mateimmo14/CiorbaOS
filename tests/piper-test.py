#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
import contextlib
import datetime
import io
import os
from pathlib import Path
import runpy
import tempfile
from unittest.mock import patch

BIN = Path(__file__).resolve().parents[1] / "overlay/usr/bin"
daily = runpy.run_path(str(BIN / "ciorba-store"), run_name="piper_store")["daily_menu"]
apps = [{"featured": True, "id": n} for n in range(7)] + [{"featured": False}]
today = datetime.date(2026, 12, 19)
assert daily([], today) == []
assert daily(apps[:2], today) == apps[:2]
menus = [daily(apps, today + datetime.timedelta(days=i)) for i in range(7)]
assert all(len(menu) == 3 for menu in menus)
assert menus[0] == daily(apps, today) and menus[0] != menus[1]
assert {app["id"] for menu in menus for app in menu} == set(range(7))

fetch = runpy.run_path(str(BIN / "ciorbafetch"))["main"]
with patch.dict(os.environ, {"DISPLAY": ":1"}), patch.dict(fetch.__globals__, {"packages": lambda: "42"}), \
        patch("subprocess.Popen") as launch, \
        contextlib.redirect_stdout(io.StringIO()):
    for args in [["--short"], ["--version"], ["--backend", "none"], []]:
        with patch("sys.argv", ["ciorbafetch", *args]):
            assert fetch() == 0
    assert [c.args[0] for c in launch.call_args_list if c.args[0][0] == "xdg-open"] == [
        ["xdg-open", "https://gov.ciorba.me"]]

clean = runpy.run_path(str(BIN / "ciorba-clean"))
with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
    folder = Path(tmp) / "thumbnails/normal"
    folder.mkdir(parents=True)
    thumb = folder / "test.png"
    thumb.touch()
    keep = Path(tmp) / "outside.png"
    keep.touch()
    (folder / "link.png").symlink_to(keep)
    (folder.parent / "large").symlink_to(tmp)
    with patch("builtins.input", return_value="no"):
        clean["clear_cache"]()
        assert thumb.exists()
    with patch("builtins.input", return_value="YES"):
        clean["clear_cache"]()
        assert not thumb.exists() and keep.exists() and (folder / "link.png").is_symlink()
with patch("subprocess.check_output", side_effect=["a", "a\nb"]), patch("subprocess.run") as remove, \
        patch("builtins.input", return_value="YES"):
    clean["empty_trash"]()
    remove.assert_not_called()

summary = daily.__globals__["update_summary"]
assert summary("", "") == (0, "Lista CiorbaOS nu este disponibilă")
assert "la zi" in summary("", "https://ciorbaos-repo.ciorba.me")[1]
assert summary("Inst ciorba-release [0.6.0+1] (0.7.0+2 CiorbaOS:stable [all])\nInst firefox (1)", "") == (
    2, "CiorbaOS 0.7.0 este disponibil")
assert "Actualizări pentru CiorbaOS" == summary("Inst ciorba-desktop [1] (2)", "")[1]
print("Piper checks passed")
