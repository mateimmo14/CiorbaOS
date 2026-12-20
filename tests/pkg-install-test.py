#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for ciorba_pkg, store-helper new subcommands, and os.ciorba.PkgInstall.desktop."""
import configparser
import hashlib
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[1]
PKG_MOD_PATH = ROOT / "overlay/usr/lib/ciorba/ciorba_pkg.py"
HELPER_PATH = ROOT / "overlay/usr/lib/ciorba/store-helper"
BIN_PATH = ROOT / "overlay/usr/bin/ciorba-pkg-install"
DESKTOP_PATH = ROOT / "overlay/usr/share/applications/os.ciorba.PkgInstall.desktop"

spec = importlib.util.spec_from_file_location("ciorba_pkg", PKG_MOD_PATH)
ciorba_pkg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ciorba_pkg)

fails = 0


def check(cond, desc):
    global fails
    print(("ok   " if cond else "FAIL ") + desc)
    if not cond:
        fails += 1


# 1. detect_package_kind
check(ciorba_pkg.detect_package_kind("/tmp/foo.deb") == "deb", "detect_package_kind detects .deb")
check(ciorba_pkg.detect_package_kind("/tmp/Foo-1.0-x86_64.AppImage") == "appimage", "detect_package_kind detects .AppImage")
check(ciorba_pkg.detect_package_kind("bar.appimage") == "appimage", "detect_package_kind detects lowercase .appimage")
check(ciorba_pkg.detect_package_kind("notes.txt") is None, "detect_package_kind rejects .txt")
check(ciorba_pkg.detect_package_kind("") is None, "detect_package_kind handles empty path")
check(ciorba_pkg.detect_package_kind(None) is None, "detect_package_kind handles None")

with tempfile.TemporaryDirectory() as tmp:
    tdir = Path(tmp)
    fake_dir = tdir / "folder.deb"
    fake_dir.mkdir()
    check(ciorba_pkg.detect_package_kind(fake_dir) is None, "detect_package_kind rejects directory named .deb")

    magic_deb = tdir / "noext_deb"
    magic_deb.write_bytes(b"!<arch>\ndebian-binary")
    check(ciorba_pkg.detect_package_kind(magic_deb) == "deb", "detect_package_kind detects deb magic bytes")

    magic_ai = tdir / "noext_ai"
    magic_ai.write_bytes(b"\x7fELF\x02\x01\x01\x00AI\x02\x00\x00\x00\x00\x00")
    check(ciorba_pkg.detect_package_kind(magic_ai) == "appimage", "detect_package_kind detects AppImage magic bytes")

# 2. parse_deb_info (field and info output)
field_raw = """\
Package: ciorba-demo
Version: 1.2.3-4
Architecture: amd64
Installed-Size: 2048
Description: Aplicație de test
 Primul paragraf extins.
 .
 Al doilea paragraf.
"""
parsed_field = ciorba_pkg.parse_deb_info(field_raw)
check(parsed_field["package"] == "ciorba-demo", "parse_deb_info parses package from --field")
check(parsed_field["version"] == "1.2.3-4", "parse_deb_info parses version from --field")
check(parsed_field["architecture"] == "amd64", "parse_deb_info parses architecture from --field")
check(parsed_field["installed_size"] == "2048", "parse_deb_info parses installed_size from --field")
check(
    parsed_field["description"] == "Aplicație de test\nPrimul paragraf extins.\n\nAl doilea paragraf.",
    "parse_deb_info parses multiline description from --field",
)

info_raw = """\
 new Debian package, version 2.0.
 size 12345 bytes: control archive=456 bytes.
     210 bytes,     8 lines      control
 Package: alt-app
 Version: 0.9
 Architecture: arm64
 Installed-Size: 512
 Description: Un utilitar simplu
  Descriere pe mai multe linii.
"""
parsed_info = ciorba_pkg.parse_deb_info(info_raw)
check(parsed_info["package"] == "alt-app", "parse_deb_info parses package from --info")
check(parsed_info["version"] == "0.9", "parse_deb_info parses version from --info")
check(parsed_info["architecture"] == "arm64", "parse_deb_info parses architecture from --info")
check(parsed_info["installed_size"] == "512", "parse_deb_info parses installed_size from --info")
check(
    parsed_info["description"] == "Un utilitar simplu\nDescriere pe mai multe linii.",
    "parse_deb_info parses multiline description from --info",
)
check(ciorba_pkg.parse_deb_info("")["package"] == "", "parse_deb_info handles empty string")

# 3. appimage_slug
slug_re = re.compile(r"^[a-z0-9-]+$")
for sample, expected in [
    ("Obsidian-1.5.12-arm64.AppImage", "obsidian-1-5-12-arm64"),
    ("/tmp/My Cool App!.appimage", "my-cool-app"),
    ("___---.AppImage", "app"),
    ("", "app"),
]:
    got = ciorba_pkg.appimage_slug(sample)
    check(got == expected and bool(slug_re.match(got)), f"appimage_slug({sample!r}) -> {got!r}")

# 4. file_sha256 & build_appimage_desktop & integrate_appimage
with tempfile.TemporaryDirectory() as tmp:
    tdir = Path(tmp)
    payload = b"ciorba-appimage-test-payload" * 100
    src_ai = tdir / "My App 2.0.AppImage"
    src_ai.write_bytes(payload)
    os.chmod(src_ai, 0o644)

    expected_sha = hashlib.sha256(payload).hexdigest()
    check(ciorba_pkg.file_sha256(src_ai) == expected_sha, "file_sha256 matches hashlib.sha256")

    desktop_txt = ciorba_pkg.build_appimage_desktop("My App", "/home/user/Applications/My App 2.0.AppImage")
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    cp.read_string(desktop_txt)
    check(cp.has_section("Desktop Entry"), "build_appimage_desktop contains [Desktop Entry]")
    sec = cp["Desktop Entry"]
    check(sec.get("Type") == "Application", "build_appimage_desktop Type=Application")
    check(sec.get("Name") == "My App", "build_appimage_desktop Name matches")
    check(sec.get("Exec") == '"/home/user/Applications/My App 2.0.AppImage"', "build_appimage_desktop quotes Exec with spaces")
    check(sec.get("Icon") == "application-x-executable", "build_appimage_desktop default Icon")

    apps_dir = tdir / "Applications"
    desktop_dir = tdir / "applications"
    dest_bin, desktop_file = ciorba_pkg.integrate_appimage(src_ai, apps_dir=apps_dir, desktop_dir=desktop_dir)

    dest_p = Path(dest_bin)
    desk_p = Path(desktop_file)
    check(dest_p.parent == apps_dir and dest_p.is_file(), "integrate_appimage copies binary into apps_dir")
    check(dest_p.read_bytes() == payload, "integrate_appimage preserves binary content")
    check(stat.S_IMODE(dest_p.stat().st_mode) == 0o755, "integrate_appimage sets mode 0755")
    check(desk_p == desktop_dir / "ciorba-appimage-my-app-2-0.desktop", "integrate_appimage writes expected desktop filename")
    check(desk_p.is_file(), "integrate_appimage creates desktop file")

    cp2 = configparser.ConfigParser(interpolation=None, strict=False)
    cp2.optionxform = str
    cp2.read_string(desk_p.read_text(encoding="utf-8"))
    check(cp2["Desktop Entry"].get("Name") == "My App 2.0", "integrate_appimage sets clean Name")
    check(cp2["Desktop Entry"].get("Exec") == f'"{dest_bin}"', "integrate_appimage Exec points to dest_bin")

# 5. Desktop file and executable permissions
check(os.access(HELPER_PATH, os.X_OK), "store-helper is executable")
check(os.access(BIN_PATH, os.X_OK), "ciorba-pkg-install is executable")

cp_desk = configparser.ConfigParser(interpolation=None, strict=False)
cp_desk.optionxform = str
cp_desk.read_string(DESKTOP_PATH.read_text(encoding="utf-8"))
dsec = cp_desk["Desktop Entry"]
check(dsec.get("Exec") == "ciorba-pkg-install %f", "PkgInstall.desktop Exec=ciorba-pkg-install %f")
check(dsec.get("NoDisplay") == "true", "PkgInstall.desktop NoDisplay=true")
mimes = set(filter(None, dsec.get("MimeType", "").split(";")))
check(
    {"application/vnd.debian.binary-package", "application/x-iso9660-appimage", "application/vnd.appimage"}.issubset(mimes),
    "PkgInstall.desktop registers expected MIME types",
)

# 6. store-helper new subcommands (mocked subprocess/geteuid)
loader = importlib.machinery.SourceFileLoader("store_helper_pkg_test", str(HELPER_PATH))
helper = types.ModuleType("store_helper_pkg_test")
helper.__file__ = str(HELPER_PATH)
loader.exec_module(helper)

orig_geteuid = os.geteuid
os.geteuid = lambda: 0
calls = []
try:
    def fake_call(cmd, **kw):
        calls.append((cmd, kw))
        return 0

    def fake_run(cmd, **kw):
        if cmd[:2] == ["dpkg-deb", "--field"]:
            target = cmd[2]
            if target.endswith("good.deb"):
                return subprocess.CompletedProcess(cmd, 0, "demo-pkg\n", "")
            return subprocess.CompletedProcess(cmd, 2, "", "dpkg-deb: error")
        raise AssertionError(cmd)

    helper.subprocess = types.SimpleNamespace(
        call=fake_call,
        run=fake_run,
        DEVNULL=subprocess.DEVNULL,
    )

    check(helper.main(["apt-clean"]) == 0 and calls[-1][0] == ["apt-get", "clean"], "store-helper apt-clean runs apt-get clean")

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        txt = tdir / "secret.txt"
        txt.write_text("nope", encoding="utf-8")
        symlink_deb = tdir / "evil.deb"
        symlink_deb.symlink_to(txt)
        check(helper.main(["deb-install", str(symlink_deb)]) == 2, "store-helper deb-install rejects symlink to non-.deb")

        good_deb = tdir / "good.deb"
        good_deb.write_bytes(b"!<arch>\n")
        bad_deb = tdir / "bad.deb"
        bad_deb.write_bytes(b"corrupt")
        check(helper.main(["deb-install", str(bad_deb)]) == 2, "store-helper deb-install rejects invalid deb via dpkg-deb")

        calls.clear()
        rc = helper.main(["deb-install", str(good_deb)])
        check(rc == 0, "store-helper deb-install accepts valid deb")
        install_cmd, install_kw = calls[-1]
        check(
            install_cmd[:3] == ["apt-get", "install", "-y"]
            and install_cmd[-2:] == ["--", os.path.realpath(good_deb)]
            and install_kw["env"]["DEBIAN_FRONTEND"] == "noninteractive",
            "store-helper deb-install invokes apt-get install -y ... -- <real> with DEBIAN_FRONTEND=noninteractive",
        )

    calls.clear()
    rc_upg = helper.main(["system-upgrade"])
    check(rc_upg == 0, "store-helper system-upgrade succeeds")
    check(
        len(calls) >= 2 and calls[0][0][-1] == "update" and calls[1][0][:2] == ["apt-get", "dist-upgrade"],
        "store-helper system-upgrade runs update then dist-upgrade",
    )
finally:
    os.geteuid = orig_geteuid

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
