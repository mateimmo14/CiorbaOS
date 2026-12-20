#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for ciorba_upgrade, ciorba-upgrade, and os.ciorba.Upgrade.desktop."""
import configparser
import importlib.util
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MOD_PATH = ROOT / "overlay/usr/lib/ciorba/ciorba_upgrade.py"
BIN_PATH = ROOT / "overlay/usr/bin/ciorba-upgrade"
DESKTOP_PATH = ROOT / "overlay/usr/share/applications/os.ciorba.Upgrade.desktop"
TEST_PATH = Path(__file__).resolve()

spec = importlib.util.spec_from_file_location("ciorba_upgrade", MOD_PATH)
ciorba_upgrade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ciorba_upgrade)

fails = 0


def check(cond, desc):
    global fails
    print(("ok   " if cond else "FAIL ") + desc)
    if not cond:
        fails += 1


# 1. Constants & release_info
check(ciorba_upgrade.MIN_FREE_BYTES == 2 * 1024**3, "MIN_FREE_BYTES is 2 GiB")

with tempfile.TemporaryDirectory() as tmp:
    tdir = Path(tmp)
    rel_file = tdir / "release.env"
    rel_file.write_text('OS_VERSION="1.0.0"\nOS_CODENAME="Burtă"\n', encoding="utf-8")
    rel = ciorba_upgrade.read_release_info(str(rel_file))
    check(rel["version"] == "1.0.0" and rel["codename"] == "Burtă", "read_release_info parses version and codename")
    check("1.0.0" in rel["label"] and "Burtă" in rel["label"], "read_release_info builds display label")
    missing_rel = ciorba_upgrade.read_release_info(str(tdir / "missing.env"))
    check(missing_rel["label"] == "CiorbaOS", "read_release_info falls back when release.env missing")

# 2. detect_on_ac with temp dirs
with tempfile.TemporaryDirectory() as tmp:
    tdir = Path(tmp)
    check(ciorba_upgrade.detect_on_ac(str(tdir / "nonexistent")) is None, "detect_on_ac missing base -> None")

    empty_ps = tdir / "empty_ps"
    empty_ps.mkdir()
    check(ciorba_upgrade.detect_on_ac(str(empty_ps)) is None, "detect_on_ac empty dir -> None")

    bat_only = tdir / "bat_only"
    (bat_only / "BAT0").mkdir(parents=True)
    (bat_only / "BAT0" / "type").write_text("Battery\n", encoding="utf-8")
    (bat_only / "BAT0" / "online").write_text("0\n", encoding="utf-8")
    check(ciorba_upgrade.detect_on_ac(str(bat_only)) is None, "detect_on_ac battery-only -> None")

    ac_on = tdir / "ac_on"
    (ac_on / "AC").mkdir(parents=True)
    (ac_on / "AC" / "type").write_text("Mains\n", encoding="utf-8")
    (ac_on / "AC" / "online").write_text("1\n", encoding="utf-8")
    check(ciorba_upgrade.detect_on_ac(str(ac_on)) is True, "detect_on_ac AC online=1 -> True")

    ac_off = tdir / "ac_off"
    (ac_off / "AC0").mkdir(parents=True)
    (ac_off / "AC0" / "type").write_text("Mains\n", encoding="utf-8")
    (ac_off / "AC0" / "online").write_text("0\n", encoding="utf-8")
    check(ciorba_upgrade.detect_on_ac(str(ac_off)) is False, "detect_on_ac AC0 online=0 -> False")

    adp_on = tdir / "adp_on"
    (adp_on / "ADP1").mkdir(parents=True)
    (adp_on / "ADP1" / "online").write_text("1\n", encoding="utf-8")
    check(ciorba_upgrade.detect_on_ac(str(adp_on)) is True, "detect_on_ac ADP1 online=1 without type -> True")

    mains_type = tdir / "mains_type"
    (mains_type / "ucsi-source-psy-0").mkdir(parents=True)
    (mains_type / "ucsi-source-psy-0" / "type").write_text("Mains\n", encoding="utf-8")
    (mains_type / "ucsi-source-psy-0" / "online").write_text("1\n", encoding="utf-8")
    check(ciorba_upgrade.detect_on_ac(str(mains_type)) is True, "detect_on_ac Mains type -> True")

    dual_adp = tdir / "dual_adp"
    (dual_adp / "ADP0").mkdir(parents=True)
    (dual_adp / "ADP0" / "online").write_text("0\n", encoding="utf-8")
    (dual_adp / "ADP1").mkdir(parents=True)
    (dual_adp / "ADP1" / "online").write_text("1\n", encoding="utf-8")
    check(ciorba_upgrade.detect_on_ac(str(dual_adp)) is True, "detect_on_ac dual ADP (0 + 1) -> True")

# 3. detect_repo_present & detect_btrfs_root
with tempfile.TemporaryDirectory() as tmp:
    tdir = Path(tmp)
    sdir = tdir / "sources.list.d"
    sdir.mkdir()
    key = tdir / "ciorba.asc"
    key.write_text("-----BEGIN PGP PUBLIC KEY BLOCK-----\nabc\n", encoding="utf-8")
    src = sdir / "ciorba.sources"
    src.write_text(
        f"Types: deb\nURIs: https://os.ciorba.me/apt/\nSuites: stable\nComponents: main\nSigned-By: {key}\n",
        encoding="utf-8",
    )
    check(
        ciorba_upgrade.detect_repo_present(str(sdir), str(tdir / "sources.list"), str(key)) is True,
        "detect_repo_present detects signed deb822 ciorba.sources",
    )

    key.unlink()
    check(
        ciorba_upgrade.detect_repo_present(str(sdir), str(tdir / "sources.list"), str(key)) is False,
        "detect_repo_present returns False when signing keyring is missing",
    )

    key.write_text("-----BEGIN PGP PUBLIC KEY BLOCK-----\nabc\n", encoding="utf-8")
    src.write_text(
        f"Enabled: no\nTypes: deb\nURIs: https://os.ciorba.me/apt/\nSuites: stable\nComponents: main\nSigned-By: {key}\n",
        encoding="utf-8",
    )
    check(
        ciorba_upgrade.detect_repo_present(str(sdir), str(tdir / "sources.list"), str(key)) is False,
        "detect_repo_present ignores disabled stanza",
    )

    mounts_btrfs = tdir / "mounts_btrfs"
    mounts_btrfs.write_text("/dev/sda2 / btrfs rw,relatime,compress=zstd:3 0 0\n", encoding="utf-8")
    check(ciorba_upgrade.detect_btrfs_root(str(mounts_btrfs)) is True, "detect_btrfs_root True on btrfs /")

    mounts_ext4 = tdir / "mounts_ext4"
    mounts_ext4.write_text("/dev/sda2 / ext4 rw,relatime 0 0\n/dev/sda3 /home btrfs rw 0 0\n", encoding="utf-8")
    check(ciorba_upgrade.detect_btrfs_root(str(mounts_ext4)) is False, "detect_btrfs_root False when / is ext4")

# 4. preflight_checks & can_proceed
required_keys = {"id", "label", "status", "detail"}

ok_checks = ciorba_upgrade.preflight_checks(
    free_bytes=4 * 1024**3,
    on_ac=True,
    repo_present=True,
    is_btrfs_root=False,
)
check(len(ok_checks) == 3, "preflight_checks returns 3 checks when not on btrfs")
check(all(set(c.keys()) == required_keys for c in ok_checks), "preflight_checks items have expected keys")
check(all(c["status"] == "ok" for c in ok_checks), "preflight_checks all ok when conditions met")
check(ciorba_upgrade.can_proceed(ok_checks) is True, "can_proceed True when all ok")

exact_checks = ciorba_upgrade.preflight_checks(
    free_bytes=ciorba_upgrade.MIN_FREE_BYTES,
    on_ac=True,
    repo_present=True,
    is_btrfs_root=False,
)
check(ciorba_upgrade.can_proceed(exact_checks) is True, "can_proceed True at exact 2 GiB boundary")

low_space = ciorba_upgrade.preflight_checks(
    free_bytes=ciorba_upgrade.MIN_FREE_BYTES - 1,
    on_ac=True,
    repo_present=True,
    is_btrfs_root=False,
)
by_id_low = {c["id"]: c for c in low_space}
check(by_id_low["free_space"]["status"] == "fail", "preflight_checks fails below 2 GiB")
check(ciorba_upgrade.can_proceed(low_space) is False, "can_proceed False when free space fails")

battery_checks = ciorba_upgrade.preflight_checks(
    free_bytes=5 * 1024**3,
    on_ac=False,
    repo_present=True,
    is_btrfs_root=False,
)
by_id_bat = {c["id"]: c for c in battery_checks}
check(by_id_bat["ac_power"]["status"] == "warn", "preflight_checks warns when on battery")
check(ciorba_upgrade.can_proceed(battery_checks) is True, "can_proceed True on AC warning alone")

orig_detect_on_ac = ciorba_upgrade.detect_on_ac
ciorba_upgrade.detect_on_ac = lambda: None
try:
    desktop_checks = ciorba_upgrade.preflight_checks(
        free_bytes=5 * 1024**3,
        on_ac=None,
        repo_present=True,
        is_btrfs_root=False,
    )
    by_id_desk = {c["id"]: c for c in desktop_checks}
    check(by_id_desk["ac_power"]["status"] == "ok", "preflight_checks desktop (on_ac=None) is ok")
finally:
    ciorba_upgrade.detect_on_ac = orig_detect_on_ac

no_repo = ciorba_upgrade.preflight_checks(
    free_bytes=5 * 1024**3,
    on_ac=True,
    repo_present=False,
    is_btrfs_root=False,
)
by_id_norepo = {c["id"]: c for c in no_repo}
check(by_id_norepo["ciorba_repo"]["status"] == "fail", "preflight_checks fails when repo missing")
check(ciorba_upgrade.can_proceed(no_repo) is False, "can_proceed False when repo fails")

btrfs_checks = ciorba_upgrade.preflight_checks(
    free_bytes=5 * 1024**3,
    on_ac=True,
    repo_present=True,
    is_btrfs_root=True,
)
check(len(btrfs_checks) == 4, "preflight_checks adds Btrfs note when is_btrfs_root=True")
check(
    any("btrfs" in c["id"].lower() and c["status"] == "ok" for c in btrfs_checks),
    "preflight_checks Btrfs note present with ok status",
)
check(ciorba_upgrade.can_proceed(btrfs_checks) is True, "can_proceed True with Btrfs note")

check(ciorba_upgrade.can_proceed([]) is True, "can_proceed True on empty checks")
check(ciorba_upgrade.can_proceed([{"status": "ok"}, {"status": "warn"}]) is True, "can_proceed True on ok+warn")
check(ciorba_upgrade.can_proceed([{"status": "ok"}, {"status": "fail"}]) is False, "can_proceed False on fail")

# 5. Desktop file, executable bit, SPDX headers, comma-below diacritics
check(os.access(BIN_PATH, os.X_OK), "ciorba-upgrade is executable")

cp = configparser.ConfigParser(interpolation=None, strict=False)
cp.optionxform = str
cp.read_string(DESKTOP_PATH.read_text(encoding="utf-8"))
check(cp.has_section("Desktop Entry"), "os.ciorba.Upgrade.desktop has [Desktop Entry]")
sec = cp["Desktop Entry"]
check(sec.get("Type") == "Application", "Upgrade.desktop Type=Application")
check(sec.get("Name") == "Actualizator CiorbaOS", "Upgrade.desktop Name=Actualizator CiorbaOS")
check(
    sec.get("Comment") == "Actualizare la o versiune nouă CiorbaOS fără reinstalare",
    "Upgrade.desktop Comment matches",
)
check(sec.get("Keywords") == "upgrade;update;release;system;", "Upgrade.desktop Keywords matches")
check(sec.get("Categories") == "System;Settings;", "Upgrade.desktop Categories=System;Settings;")
check(sec.get("Exec") == "ciorba-upgrade", "Upgrade.desktop Exec=ciorba-upgrade")
check(sec.get("StartupWMClass") == "os.ciorba.Upgrade", "Upgrade.desktop StartupWMClass=os.ciorba.Upgrade")

for fpath in (MOD_PATH, BIN_PATH, DESKTOP_PATH, TEST_PATH):
    txt = fpath.read_text(encoding="utf-8")
    check("SPDX-License-Identifier: PolyForm-Strict-1.0.0" in txt, f"{fpath.name} has SPDX license")
    check("SPDX-FileCopyrightText: 2026 mateimmo14" in txt, f"{fpath.name} has SPDX copyright")
    check(
        not any(bad in txt for bad in ("\u015f", "\u0163", "\u015e", "\u0162")),
        f"{fpath.name} uses comma-below ș/ț (no cedilla)",
    )

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
