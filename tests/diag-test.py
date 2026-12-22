#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for ciorba_diag and ciorba-info diagnostics integration."""

from __future__ import annotations

import os
import shutil
import socket
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "overlay/usr/lib/ciorba"))

import ciorba_diag as diag  # noqa: E402


def test_anonymize_report() -> None:
    sample = (
        "User: ion on host ion-laptop (ion-laptop.local)\n"
        "Home: /home/ion/Documente/raport.txt\n"
        "MACs: aa:bb:cc:dd:ee:ff and 00-1A-2B-3C-4D-5E at 12:34:56\n"
        "LAN: 10.0.2.15, 192.168.100.42, 172.16.0.1, 172.31.255.254\n"
        "Public/non-private: 8.8.8.8, 172.15.0.1, 172.32.0.1, 192.169.1.1, 10.0.0.999\n"
    )
    out = diag.anonymize_report(sample, username="ion", hostname="ion-laptop")

    assert "/home/ion" not in out
    assert "/home/<utilizator>/Documente/raport.txt" in out
    assert "User: <utilizator>" in out
    assert "host <gazda>" in out
    assert "aa:bb:cc:dd:ee:ff" not in out
    assert "00-1A-2B-3C-4D-5E" not in out
    assert out.count("<mac>") == 2
    assert "12:34:56" in out
    for priv in ("10.0.2.15", "192.168.100.42", "172.16.0.1", "172.31.255.254"):
        assert priv not in out, f"private IP leaked: {priv}"
    assert out.count("<ip>") == 4
    for pub in ("8.8.8.8", "172.15.0.1", "172.32.0.1", "192.169.1.1", "10.0.0.999"):
        assert pub in out, f"non-private token should remain: {pub}"

    # Ensure username 'ciorba' does not clobber /usr/share/ciorba or os.ciorba.me
    live_sample = "User: ciorba path=/home/ciorba/.config bin=/usr/share/ciorba/stema.svg url=os.ciorba.me"
    live_out = diag.anonymize_report(live_sample, username="ciorba", hostname="ciorba-live")
    assert "User: <utilizator>" in live_out
    assert "path=/home/<utilizator>/.config" in live_out
    assert "/usr/share/ciorba/stema.svg" in live_out
    assert "os.ciorba.me" in live_out

    assert diag.anonymize_report("") == ""
    assert diag.anonymize_report(None) == ""


def test_run_diagnostics_structure() -> None:
    results = diag.run_diagnostics()
    assert isinstance(results, list) and len(results) == 7

    expected_ids = {"dns", "apt_repo", "disk_space", "gpu", "audio", "flatpak", "smart"}
    seen_ids = set()
    for item in results:
        assert set(item.keys()) == {"id", "name", "status", "detail"}
        assert item["id"] in expected_ids
        seen_ids.add(item["id"])
        assert isinstance(item["name"], str) and item["name"].strip()
        assert item["status"] in ("ok", "warn", "fail")
        assert isinstance(item["detail"], str) and item["detail"].strip()
        for bad in ("ş", "Ş", "ţ", "Ţ"):
            assert bad not in item["name"] and bad not in item["detail"], f"cedilla in {item}"

    assert seen_ids == expected_ids


def test_individual_checks_mocked() -> None:
    # DNS: ok, warn (fallback), fail
    with patch("socket.getaddrinfo", return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.2.3.4", 443))]):
        assert diag.check_dns()["status"] == "ok"

    def fallback_only(host, *_args, **_kwargs):
        if host == "os.ciorba.me":
            raise socket.gaierror("nope")
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.2.3.4", 443))]

    with patch("socket.getaddrinfo", side_effect=fallback_only):
        assert diag.check_dns()["status"] == "warn"

    with patch("socket.getaddrinfo", side_effect=socket.gaierror("offline")):
        assert diag.check_dns()["status"] == "fail"

    # APT repo
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        src = base / "ciorba.sources"
        key = base / "ciorba.asc"
        assert diag.check_apt_repo(src, key)["status"] == "fail"
        src.write_text(f"URIs: https://os.ciorba.me/apt/\nSigned-By: {key}\n", encoding="utf-8")
        assert diag.check_apt_repo(src, key)["status"] == "warn"
        key.write_text("-----BEGIN PGP PUBLIC KEY BLOCK-----\nabc\n", encoding="utf-8")
        assert diag.check_apt_repo(src, key)["status"] == "ok"

    # Disk space
    gib = 1024**3
    with patch("shutil.disk_usage", return_value=shutil._ntuple_diskusage(100 * gib, 50 * gib, 50 * gib)):
        assert diag.check_disk_space("/")["status"] == "ok"
    with patch("shutil.disk_usage", return_value=shutil._ntuple_diskusage(100 * gib, 97 * gib, 3 * gib)):
        assert diag.check_disk_space("/")["status"] == "warn"
    with patch("shutil.disk_usage", return_value=shutil._ntuple_diskusage(100 * gib, 99 * gib, 1 * gib)):
        assert diag.check_disk_space("/")["status"] == "fail"

    # GPU
    with patch("shutil.which", return_value="/usr/bin/glxinfo"):
        with patch.object(diag, "_run_cmd", return_value=(0, "OpenGL renderer string: AMD Radeon Graphics\n", "")):
            assert diag.check_gpu()["status"] == "ok"
        with patch.object(diag, "_run_cmd", return_value=(0, "OpenGL renderer string: llvmpipe (LLVM 17.0.6)\n", "")):
            assert diag.check_gpu()["status"] == "warn"

    # Audio
    with patch("shutil.which", side_effect=lambda name: f"/usr/bin/{name}" if name == "pactl" else None):
        with patch.object(diag, "_run_cmd", return_value=(0, "Server Name: PulseAudio (on PipeWire 1.0.5)\n", "")):
            assert diag.check_audio()["status"] == "ok"
        with patch.object(diag, "_run_cmd", return_value=(1, "", "Connection failure")):
            assert diag.check_audio()["status"] == "fail"

    # Flatpak
    with patch("shutil.which", return_value="/usr/bin/flatpak"):
        with patch.object(diag, "_run_cmd", return_value=(0, "flathub\n", "")):
            assert diag.check_flatpak()["status"] == "ok"
        with patch.object(diag, "_run_cmd", return_value=(0, "fedora\n", "")):
            assert diag.check_flatpak()["status"] == "warn"

    # SMART non-root note
    with patch("shutil.which", return_value="/usr/sbin/smartctl"), patch("os.geteuid", return_value=1000):
        smart_res = diag.check_smart()
        assert smart_res["status"] == "warn"
        assert "administrator" in smart_res["detail"]


def test_format_report() -> None:
    user = diag._detect_username() or "tester"
    host = diag._detect_hostname() or "testhost"
    sample_results = [
        {"id": "dns", "name": "Rezolvare DNS", "status": "ok", "detail": "OK"},
        {
            "id": "net",
            "name": "Rețea",
            "status": "warn",
            "detail": f"File /home/{user}/log on {host} ip 192.168.1.20 mac aa:bb:cc:dd:ee:ff",
        },
        {"id": "audio", "name": "Sunet (PipeWire)", "status": "fail", "detail": "No response"},
    ]
    report = diag.format_report(sample_results)
    assert report.startswith("# CiorbaOS Diagnostic Report")
    assert "## System" in report
    assert "## Checks" in report
    assert "[OK] `dns`" in report
    assert "[WARN] `net`" in report
    assert "[FAIL] `audio`" in report
    assert "/home/<utilizator>/log" in report
    assert "<gazda>" in report
    assert "<ip>" in report
    assert "<mac>" in report
    assert "192.168.1.20" not in report
    assert "aa:bb:cc:dd:ee:ff" not in report
    if user and user not in ("unknown", "root"):
        assert f"/home/{user}" not in report


def test_ciorba_info_structure() -> None:
    info_src = (ROOT / "overlay/usr/bin/ciorba-info").read_text(encoding="utf-8")
    for expected in (
        "Adw.ViewStack",
        '"Despre"',
        '"Control la bucătărie"',
        "CiorbaOS 2.0.0 „Perișoare”",
        "Ministerul Ciorbei · Direcția Generală de Burtă",
        '"--connect"',
        "Copiază raportul anonimizat",
    ):
        assert expected in info_src, f"missing {expected!r} in ciorba-info"
    for bad in ("ş", "Ş", "ţ", "Ţ"):
        assert bad not in info_src, f"cedilla found in ciorba-info: {bad}"


if __name__ == "__main__":
    test_anonymize_report()
    test_run_diagnostics_structure()
    test_individual_checks_mocked()
    test_format_report()
    test_ciorba_info_structure()
    print("Diagnostics tests passed")
