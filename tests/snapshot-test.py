#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for ciorba-snapshot, 80ciorba-snapshot, and 42_ciorba_snapshots."""

from datetime import datetime
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_BIN = ROOT / "overlay/usr/lib/ciorba/ciorba-snapshot"
APT_CONF = ROOT / "overlay/etc/apt/apt.conf.d/80ciorba-snapshot"
GRUB_SCRIPT = ROOT / "overlay/etc/grub.d/42_ciorba_snapshots"

loader = importlib.machinery.SourceFileLoader("ciorba_snapshot", str(SNAPSHOT_BIN))
spec = importlib.util.spec_from_loader("ciorba_snapshot", loader)
snap = importlib.util.module_from_spec(spec)
loader.exec_module(snap)

fails = 0


def check(cond, desc):
    global fails
    print(("ok   " if cond else "FAIL ") + desc)
    if not cond:
        fails += 1


# 1. File permissions and APT hook
check(os.access(SNAPSHOT_BIN, os.X_OK), "ciorba-snapshot is executable")
check(bool(SNAPSHOT_BIN.stat().st_mode & stat.S_IXUSR), "ciorba-snapshot has user +x bit")
check(os.access(GRUB_SCRIPT, os.X_OK), "42_ciorba_snapshots is executable")
check(bool(GRUB_SCRIPT.stat().st_mode & stat.S_IXUSR), "42_ciorba_snapshots has user +x bit")
apt_text = APT_CONF.read_text(encoding="utf-8")
check(
    "DPkg::Pre-Invoke" in apt_text
    and "/usr/lib/ciorba/ciorba-snapshot pre-upgrade || true" in apt_text,
    "80ciorba-snapshot contains safe DPkg::Pre-Invoke hook",
)

# 2. is_btrfs
check(snap.is_btrfs("btrfs") is True, "is_btrfs('btrfs') is True")
check(snap.is_btrfs("BTRFS") is True, "is_btrfs('BTRFS') is True")
check(snap.is_btrfs("  btrfs \n") is True, "is_btrfs handles whitespace")
check(snap.is_btrfs("ext4") is False, "is_btrfs('ext4') is False")
check(snap.is_btrfs("") is False, "is_btrfs('') is False")
check(snap.is_btrfs(None) is False, "is_btrfs(None) is False")

# 3. detect_root_fstype
ext4_mounts = (
    "rootfs / rootfs rw 0 0\n"
    "/dev/nvme0n1p2 / ext4 rw,relatime,errors=remount-ro 0 0\n"
    "/dev/nvme0n1p1 /boot/efi vfat rw,relatime 0 0\n"
)
btrfs_mounts = (
    "proc /proc proc rw,nosuid,nodev,noexec,relatime 0 0\n"
    "/dev/sda2 / btrfs rw,relatime,ssd,space_cache=v2,subvol=/ 0 0\n"
)
check(snap.detect_root_fstype(ext4_mounts) == "ext4", "detect_root_fstype extracts ext4 skipping rootfs")
check(snap.detect_root_fstype(btrfs_mounts) == "btrfs", "detect_root_fstype extracts btrfs")
check(snap.detect_root_fstype("proc /proc proc rw 0 0\n") == "", "detect_root_fstype returns empty when / missing")
check(isinstance(snap.detect_root_fstype(), str), "detect_root_fstype reads /proc/mounts cleanly")

# 4. snapshot_name
fixed_dt = datetime(2026, 12, 20, 7, 5, 9)
check(snap.snapshot_name(fixed_dt) == "ciorba-20261220-070509", "snapshot_name formats ciorba-YYYYMMDD-HHMMSS")

# 5. snapshots_to_prune
sample_names = [
    "ciorba-20261220-120000",
    "ciorba-20261220-080000",
    "manual-backup",
    "ciorba-2026122-090000",
    "ciorba-20261220-110000",
    "ciorba-20261220-090000",
    "ciorba-20261220-140000",
    "ciorba-20261220-130000",
    "ciorba-20261220-100000",
    "ciorba-20261220-150000-extra",
]
check(
    snap.snapshots_to_prune(sample_names, keep=5)
    == ["ciorba-20261220-080000", "ciorba-20261220-090000"],
    "snapshots_to_prune returns sorted oldest valid names exceeding keep=5",
)
check(
    snap.snapshots_to_prune(["ciorba-20261220-080000", "ciorba-20261220-090000"], keep=5) == [],
    "snapshots_to_prune returns [] when count <= keep",
)

# 6. ext4 instant no-op (main + real subprocess)
with tempfile.TemporaryDirectory() as tmp:
    nonexistent_snaps = Path(tmp) / "should_not_exist"
    for action in ("pre-upgrade", "list", "prune"):
        rc = snap.main([action], mounts_text=ext4_mounts, snapshots_dir=nonexistent_snaps)
        check(
            rc == 0 and not nonexistent_snaps.exists(),
            f"ciorba-snapshot {action} is instant no-op on ext4 without touching disk",
        )

if not snap.is_btrfs(snap.detect_root_fstype()):
    for action in ("pre-upgrade", "list", "prune"):
        proc = subprocess.run(
            [str(SNAPSHOT_BIN), action],
            capture_output=True,
            text=True,
        )
        check(
            proc.returncode == 0 and proc.stdout == "" and proc.stderr == "",
            f"subprocess ciorba-snapshot {action} exits 0 silently on non-btrfs host",
        )

# 7. btrfs mocked snapshot + prune behavior
with tempfile.TemporaryDirectory() as tmp:
    sdir = Path(tmp) / ".snapshots"
    sdir.mkdir()
    for ts in (
        "20261220-010000",
        "20261220-020000",
        "20261220-030000",
        "20261220-040000",
        "20261220-050000",
    ):
        (sdir / f"ciorba-{ts}").mkdir()
    calls = []

    def fake_runner(cmd, check=False):
        calls.append(cmd)
        if cmd[:3] == ["btrfs", "subvolume", "snapshot"]:
            Path(cmd[-1]).mkdir(exist_ok=True)
        elif cmd[:3] == ["btrfs", "subvolume", "delete"]:
            Path(cmd[-1]).rmdir()
        return subprocess.CompletedProcess(cmd, 0)

    created = snap.create_pre_upgrade_snapshot(
        snapshots_dir=sdir,
        keep=5,
        now=datetime(2026, 12, 20, 6, 0, 0),
        runner=fake_runner,
    )
    check(created == "ciorba-20261220-060000", "btrfs flow formats new snapshot name")
    check(
        calls[0] == ["btrfs", "subvolume", "snapshot", "-r", "/", str(sdir / "ciorba-20261220-060000")],
        "btrfs flow runs read-only snapshot command",
    )
    check(
        calls[1] == ["btrfs", "subvolume", "delete", str(sdir / "ciorba-20261220-010000")],
        "btrfs flow prunes oldest snapshot keeping latest 5",
    )

# 8. 42_ciorba_snapshots syntax + behavior
syntax = subprocess.run(["bash", "-n", str(GRUB_SCRIPT)], capture_output=True, text=True)
check(syntax.returncode == 0, "bash -n passes on 42_ciorba_snapshots")

sh_syntax = subprocess.run(["sh", "-n", str(GRUB_SCRIPT)], capture_output=True, text=True)
check(sh_syntax.returncode == 0, "sh -n passes on 42_ciorba_snapshots")

with tempfile.TemporaryDirectory() as tmp:
    tdir = Path(tmp)
    ext4_file = tdir / "mounts_ext4"
    ext4_file.write_text(ext4_mounts, encoding="utf-8")
    btrfs_file = tdir / "mounts_btrfs"
    btrfs_file.write_text(btrfs_mounts, encoding="utf-8")
    sdir = tdir / ".snapshots"
    sdir.mkdir()

    env_ext4 = dict(os.environ, CIORBA_PROC_MOUNTS=str(ext4_file), CIORBA_SNAPSHOTS_DIR=str(sdir))
    res_ext4 = subprocess.run([str(GRUB_SCRIPT)], env=env_ext4, capture_output=True, text=True)
    check(
        res_ext4.returncode == 0 and res_ext4.stdout == "" and res_ext4.stderr == "",
        "42_ciorba_snapshots outputs nothing on ext4",
    )

    env_empty = dict(os.environ, CIORBA_PROC_MOUNTS=str(btrfs_file), CIORBA_SNAPSHOTS_DIR=str(sdir))
    res_empty = subprocess.run([str(GRUB_SCRIPT)], env=env_empty, capture_output=True, text=True)
    check(
        res_empty.returncode == 0 and res_empty.stdout == "" and res_empty.stderr == "",
        "42_ciorba_snapshots outputs nothing when btrfs has no snapshots",
    )

    (sdir / "ciorba-20261220-100000").mkdir()
    snap_boot = sdir / "ciorba-20261220-110000" / "boot"
    snap_boot.mkdir(parents=True)
    (snap_boot / "vmlinuz-6.8.0-155-generic").write_text("", encoding="utf-8")
    (snap_boot / "initrd.img-6.8.0-155-generic").write_text("", encoding="utf-8")

    env_btrfs = dict(
        os.environ,
        CIORBA_PROC_MOUNTS=str(btrfs_file),
        CIORBA_SNAPSHOTS_DIR=str(sdir),
        GRUB_DEVICE_UUID="1111-2222",
    )
    res_btrfs = subprocess.run([str(GRUB_SCRIPT)], env=env_btrfs, capture_output=True, text=True)
    out = res_btrfs.stdout
    check(
        res_btrfs.returncode == 0
        and 'submenu "Înapoi la ultima ciorbă bună" {' in out
        and "rootflags=subvol=.snapshots/ciorba-20261220-110000" in out
        and "rootflags=subvol=.snapshots/ciorba-20261220-100000" in out
        and "/.snapshots/ciorba-20261220-110000/boot/vmlinuz-6.8.0-155-generic" in out
        and out.strip().endswith("}"),
        "42_ciorba_snapshots emits valid GRUB submenu on btrfs with snapshots",
    )

if fails:
    print(f"FAILED: {fails} check(s)")
    sys.exit(1)
print("All snapshot checks passed")
