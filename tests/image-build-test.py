#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""Runs build/stages/40-customize.sh for each edition with stand-ins for the commands that need root or Ubuntu
(mount, chroot, dpkg-deb, lrelease), and checks what it puts in the image: no file of the other edition, nothing
missing from this one, the installer's files for the other desktop, and the package lists chroot/setup.sh installs.
The chroot part itself, the real packages and booting are for CI.

Run: python3 -I tests/image-build-test.py   (exit 0 = all checks passed)
"""
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("packages", ROOT / "build/updates/packages.py")
pk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pk)

STUBS = {
    "mount": "", "umount": "",
    # Not root here, so no --chown.
    "rsync": 'for a; do shift; case $a in --chown=*) ;; *) set -- "$@" "$a" ;; esac; done\nexec REAL "$@"',
    "dpkg-deb": """python3 -I - "$3" "$4" <<'PY'
import pathlib, re, sys
root, out = map(pathlib.Path, sys.argv[1:])
text = (root / "DEBIAN/control").read_text()
name, version = (re.search(f"^{k}: (.+)$", text, re.M)[1] for k in ("Package", "Version"))
(out / f"{name}_{version}_all.deb").write_text(name)
PY""",
    # Keep what the script would see, and leave the kernel that the stage copies out afterwards.
    "chroot": """root=$1; shift
if [ "$1" = dpkg-query ]; then exit 0; fi
printf '%s\\n' "$@" > "$SAVED/chroot-args"
cp -R "$root/build" "$SAVED/build"
mkdir -p "$root/boot"
touch "$root/boot/vmlinuz-6.8.0-1-generic" "$root/boot/initrd.img-6.8.0-1-generic\"""",
    # Where the real one is installed (checks.yml), calamares-apps-test.py compiles the same files with it.
    "lrelease": '[ "$1 $3" = "-silent -qm" ] && [ -s "$2" ] && printf qm > "$4"',
}
if sys.platform == "darwin":  # BSD tools
    STUBS["sed"] = 'if [ "$1" = -i ]; then shift; set -- -i "" "$@"; fi\nexec REAL "$@"'
    STUBS["install"] = 'if [ "$1" = -D ]; then shift; for d; do :; done; mkdir -p "$(dirname "$d")"; fi\nexec REAL "$@"'


def names(path):
    return [line for line in path.read_text().splitlines() if line.strip() and not line.lstrip().startswith("#")]


def tree(root):
    return {str(p.relative_to(root)) for p in root.rglob("*") if p.is_symlink() or not p.is_dir()}


def customize(tmp, desktop, arch):
    """Run the stage in a temporary work folder. Returns (image root, folder with what the chroot saw)."""
    repo, work, saved, bin_ = (tmp / d for d in ("repo", "work", "saved", "bin"))
    for folder in (repo / "build/ci", saved, bin_, work / "rootfs/etc/apt/sources.list.d", work / "art"):
        folder.mkdir(parents=True)
    for name in ("overlay", "LICENSE", "NOTICE.md"):
        (repo / name).symlink_to(ROOT / name)
    for path in (ROOT / "build").iterdir():
        if path.name != "ci":
            (repo / "build" / path.name).symlink_to(path)
    pk.put(repo, "build/ci/editor.sh", "")  # downloads the editor
    for name, body in STUBS.items():
        pk.put(bin_, name, "#!/bin/bash\n" + body.replace("REAL", shutil.which(name) or "") + "\n", 0o755)
    art = work / "art"
    for folder in {d for dirs in pk.ART.values() for d in dirs.split()}:
        pk.put(art, f"usr/share/{folder}/drawn.txt", "x")
    pk.put(art, "usr/share/ciorba/__pycache__/x.pyc", "x")
    for name in ("grub-bg.png", "usr/share/plymouth/themes/ciorba/logo.png",
                 "usr/share/icons/hicolor/scalable/apps/ciorba-logo.svg", "usr/share/calamares/branding/ciorba/logo.png",
                 *(f"usr/share/backgrounds/ciorba/{n}.jpg" for n in
                   ("ciorba-de-seara", "smantana", "default-dark", "default-light"))):
        pk.put(art, name, "x")
    env = {"PATH": f"{bin_}:{os.environ['PATH']}", "HOME": str(tmp), "ROOT": str(repo), "WORK": str(work),
           "CHROOT": str(work / "rootfs"), "ART": str(art), "SAVED": str(saved), "LRELEASE": "lrelease",
           "DESKTOP": desktop, "ARCH": arch}
    done = subprocess.run(["bash", str(ROOT / "build/stages/40-customize.sh")], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    assert len(list((repo / "apt-debs").glob("*.deb"))) == len(pk.FILES), "all components go to the APT feed"
    return work / "rootfs", saved


tracked = {f.removeprefix("overlay/") for f in subprocess.check_output(
    ["git", "-c", f"safe.directory={ROOT}", "ls-files", "overlay"], cwd=ROOT, text=True).splitlines()}
other = {"bors": "polonic", "polonic": "bors"}
label = {"bors": "Bors Desktop", "polonic": "Polonic Desktop"}
session = {"bors": "ciorba-desktop", "polonic": "ciorba-desktop-polonic"}
rewritten = {"usr/share/calamares/branding/ciorba/" + f for f in ("Desktops.js", "branding.desc")}

for desktop, arch in (("bors", "amd64"), ("bors", "arm64"), ("polonic", "amd64"), ("polonic", "arm64")):
    with tempfile.TemporaryDirectory() as tmp:
        root, saved = customize(Path(tmp), desktop, arch)
        files = tree(root)

        # The overlay: everything except what the other edition's packages own, unchanged.
        foreign = [p for n in pk.FILES if n not in pk.components(desktop) for p in pk.FILES[n].split()]
        expected = {f for f in tracked if not any(f == p or f.startswith(p + "/") for p in foreign)}
        assert expected <= files, expected - files
        assert not (tracked - expected) & files, (tracked - expected) & files
        for name in expected - rewritten:
            a, b = ROOT / "overlay" / name, root / name
            assert a.is_symlink() or (a.read_bytes() == b.read_bytes()
                                      and a.stat().st_mode == b.stat().st_mode), name
        assert not [f for f in files if "__pycache__" in f or f.endswith(".pyc")]
        assert ("usr/share/gnome-shell/drawn.txt" in files) == (desktop == "bors")
        sessions = {Path(f).stem for f in files if re.match(r"usr/share/(xsessions|wayland-sessions)/", f)}
        assert sessions == ({"bors", "bors-xorg"} if desktop == "bors" else {"polonic"}), sessions

        # Which edition this is.
        assert (root / "etc/ciorba/edition").read_text() == f"DESKTOP={desktop}\n"
        branding = root / "usr/share/calamares/branding/ciorba"
        assert f'\nvar current = "{desktop}"\n' in (branding / "Desktops.js").read_text()
        assert re.search(rf"^    versionedName: .+ · {label[desktop]}$", (branding / "branding.desc").read_text(), re.M)

        lang = root / "usr/share/calamares/lang"
        assert {p.name for p in lang.iterdir()} == {"calamares_ro.qm", "kb_ro.qm"}

        # The other desktop, for the installer.
        folder = root / "usr/share/ciorba/desktops"
        assert [p.name for p in folder.iterdir()] == [other[desktop]]
        folder /= other[desktop]
        assert (folder / "packages.list").read_bytes() == (ROOT / f"build/packages-{folder.name}.list").read_bytes()
        assert [p.read_text() for p in folder.glob("*.deb")] == [session[folder.name]]
        assert len(list(folder.iterdir())) == 2

        # What the chroot script gets.
        args = (saved / "chroot-args").read_text().splitlines()
        assert f"DESKTOP={desktop}" in args and f"ARCH={arch}" in args, args
        assert {p.read_text() for p in (saved / "build/debs").iterdir()} == {
            f"ciorba-{n}" for n in pk.components(desktop) if n != "screensavers"}
        assert (saved / f"build/desktop-{desktop}.sh").is_file()
        assert not (saved / f"build/desktop-{other[desktop]}.sh").exists()
        script = (saved / "build/setup.sh").read_text()
        lists = re.search(r"^LISTS=.*?(?=^mapfile)", script, re.S | re.M)[0]
        assert 'grep -vhE \'^\\s*(#|$)\' "${LISTS[@]}"' in script
        lists = lists.replace("/build/", f"{saved}/build/")
        got = subprocess.run(["bash", "-euc", lists + "grep -vhE '^[[:space:]]*(#|$)' \"${LISTS[@]}\""],
                             env={**os.environ, "DESKTOP": desktop, "ARCH": arch}, capture_output=True, text=True, check=True)
        want = []
        for part in ("", f"-{arch}", f"-{desktop}", f"-{desktop}-{arch}"):
            path = ROOT / f"build/packages{part}.list"
            want += names(path) if path.exists() else []
        assert got.stdout.splitlines() == want
        assert ("gnome-shell" in want) == ("gdm3" in want) == (desktop == "bors")
        assert ("lightdm" in want) == (desktop == "polonic")
        assert not (root / "build").exists()

# --- the scripts themselves ---------------------------------------------------------------------------
scripts = [ROOT / "build/build.sh", *(ROOT / "build").glob("stages/*.sh"), *(ROOT / "build").glob("chroot/*.sh"),
           *(ROOT / "build").glob("raspi5/*.sh")]
for path in scripts:
    subprocess.run(["bash", "-n", str(path)], check=True)
setup = (ROOT / "build/chroot/setup.sh").read_text()
assert not re.search(r"gdm3|gnome-shell|bors-shell|lightdm", setup), "edition steps belong in desktop-<id>.sh"
assert setup.index('source "/build/desktop-$DESKTOP.sh"') < setup.index("glib-compile-schemas")
menu = (ROOT / "build/iso/grub.cfg").read_text()
iso = (ROOT / "build/stages/60-iso.sh").read_text()
for name in set(re.findall(r"@[A-Z_]+@", menu)):
    assert f"s/{name}/" in iso, name

print("image-build-test: OK")
