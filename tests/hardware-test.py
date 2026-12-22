# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit and packaging checks for fingerprint support and battery charge limit."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BATTERY_SCRIPT = REPO / "overlay/usr/lib/ciorba/ciorba-battery-limit"
POLICY_FILE = REPO / "overlay/usr/share/polkit-1/actions/os.ciorba.battery.policy"
PACKAGES_LISTS = [REPO / "build/packages.list", REPO / "build/packages-bors.list"]


def load_battery_module():
    loader = importlib.machinery.SourceFileLoader("ciorba_battery_limit", str(BATTERY_SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_validate_limit(mod):
    assert mod.validate_limit(60) == 60
    assert mod.validate_limit(80) == 80
    assert mod.validate_limit(100) == 100
    assert mod.validate_limit("60") == 60
    assert mod.validate_limit("80") == 80
    assert mod.validate_limit("100") == 100

    invalid_values = [
        True,
        False,
        60.0,
        80.5,
        59,
        101,
        0,
        -10,
        "59",
        "101",
        "80.0",
        "80.5",
        "1_00",
        "+80",
        "-80",
        "abc",
        "",
        None,
        [],
    ]
    for bad in invalid_values:
        try:
            mod.validate_limit(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"validate_limit unexpectedly accepted {bad!r}")


def test_sysfs_operations_and_symlink_safety(mod):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        empty_base = root / "missing"
        assert mod.find_threshold_files(empty_base) == []
        assert mod.read_current_limit(empty_base) is None
        try:
            mod.write_limit(80, base=empty_base)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("Expected FileNotFoundError on missing base")

        base = root / "power_supply"
        base.mkdir()
        assert mod.find_threshold_files(base) == []
        assert mod.read_current_limit(base) is None

        # Valid batteries plus unrelated entries.
        bat1 = base / "BAT1"
        bat0 = base / "BAT0"
        ac = base / "AC"
        bat1.mkdir()
        bat0.mkdir()
        ac.mkdir()
        t1 = bat1 / "charge_control_end_threshold"
        t0 = bat0 / "charge_control_end_threshold"
        t1.write_text("100\n", encoding="ascii")
        t0.write_text("95\n", encoding="ascii")
        (bat0 / "capacity").write_text("88\n", encoding="ascii")
        (bat0 / "charge_control_start_threshold").write_text("40\n", encoding="ascii")
        (ac / "online").write_text("1\n", encoding="ascii")

        # Arbitrary targets outside base and wrong-basename symlinks inside base.
        outside_dir = root / "outside"
        outside_dir.mkdir()
        outside_threshold = outside_dir / "charge_control_end_threshold"
        outside_threshold.write_text("100\n", encoding="ascii")
        outside_arbitrary = outside_dir / "arbitrary.txt"
        outside_arbitrary.write_text("keep-me\n", encoding="ascii")

        # 1. BAT2 -> outside directory symlink
        (base / "BAT2").symlink_to(outside_dir)
        # 2. BAT3/charge_control_end_threshold -> outside file
        bat3 = base / "BAT3"
        bat3.mkdir()
        (bat3 / "charge_control_end_threshold").symlink_to(outside_threshold)
        # 3. BAT4/charge_control_end_threshold -> outside arbitrary file
        bat4 = base / "BAT4"
        bat4.mkdir()
        (bat4 / "charge_control_end_threshold").symlink_to(outside_arbitrary)
        # 4. BAT5/charge_control_end_threshold -> wrong basename inside base
        bat5 = base / "BAT5"
        bat5.mkdir()
        wrong_target = bat5 / "not_threshold"
        wrong_target.write_text("keep-me-too\n", encoding="ascii")
        (bat5 / "charge_control_end_threshold").symlink_to(wrong_target)

        discovered = mod.find_threshold_files(base)
        assert discovered == [str(t0), str(t1)], f"Unexpected discovered paths: {discovered!r}"
        assert mod.read_current_limit(base) == 95

        written = mod.write_limit(80, base=base)
        assert written == [str(t0), str(t1)]
        assert t0.read_text(encoding="ascii") == "80\n"
        assert t1.read_text(encoding="ascii") == "80\n"
        assert mod.read_current_limit(base) == 80

        # Ensure rejected paths were never modified.
        assert outside_threshold.read_text(encoding="ascii") == "100\n"
        assert outside_arbitrary.read_text(encoding="ascii") == "keep-me\n"
        assert wrong_target.read_text(encoding="ascii") == "keep-me-too\n"

        # Invalid limit does not modify valid threshold files.
        try:
            mod.write_limit(50, base=base)
        except ValueError:
            pass
        else:
            raise AssertionError("Expected ValueError for limit=50")
        assert t0.read_text(encoding="ascii") == "80\n"

        # Non-integer content yields None from read_current_limit.
        t0.write_text("invalid\n", encoding="ascii")
        t1.write_text("\n", encoding="ascii")
        assert mod.read_current_limit(base) is None


def test_cli_status_and_executable():
    assert os.access(BATTERY_SCRIPT, os.X_OK), f"{BATTERY_SCRIPT} must be executable"
    proc = subprocess.run(
        [sys.executable, "-I", str(BATTERY_SCRIPT), "status"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    assert isinstance(data.get("supported"), bool)
    assert data["limit"] is None or isinstance(data["limit"], int)


def test_packages_list():
    # fprintd lives in packages-bors.list since the package split (Bors-only); the common list is
    # checked too, so the test does not care which of the two holds it.
    pkgs = set()
    for path in PACKAGES_LISTS:
        pkgs |= {
            line.split("#", 1)[0].strip()
            for line in path.read_text(encoding="utf-8").splitlines()
        }
    pkgs.discard("")
    assert "fprintd" in pkgs, "fprintd missing from build/packages.list and build/packages-bors.list"
    assert "libpam-fprintd" in pkgs, "libpam-fprintd missing from build/packages.list and build/packages-bors.list"


def test_polkit_policy():
    raw = POLICY_FILE.read_text(encoding="utf-8")
    for cedilla in ("\u015f", "\u0163", "\u015e", "\u0162"):
        assert cedilla not in raw, f"Cedilla character {cedilla!r} found in {POLICY_FILE}"

    tree = ET.fromstring(raw)
    actions = tree.findall("action")
    assert len(actions) == 1
    action = actions[0]
    assert action.attrib.get("id") == "os.ciorba.battery.limit"

    message = action.findtext("message")
    assert message == "Autentifică-te pentru a seta limita de încărcare a bateriei."

    allow_active = action.findtext("defaults/allow_active")
    assert allow_active == "auth_admin_keep"

    exec_paths = [
        el.text
        for el in action.findall("annotate")
        if el.attrib.get("key") == "org.freedesktop.policykit.exec.path"
    ]
    assert exec_paths == ["/usr/lib/ciorba/ciorba-battery-limit"]


def main() -> int:
    mod = load_battery_module()
    test_validate_limit(mod)
    test_sysfs_operations_and_symlink_safety(mod)
    test_cli_status_and_executable()
    test_packages_list()
    test_polkit_policy()
    print("Hardware tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
