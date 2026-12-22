# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Is this PC weak? Used by Bun venit to suggest "Mod ușor" (it never turns it on by itself).

Pure standard-library code. Every path is a parameter so tests can use a fake /proc and /sys.

A PC counts as weak when either:
* it has less than LOW_RAM_KIB of MemTotal (4.5 GiB: a "4 GB" PC reports a bit under 4 GiB, or up to about
  4 GiB when the GPU reserves little, and 6 GB PCs report about 5.7 GiB, so 4.5 GiB covers every 4 GB PC
  and leaves the 6 GB and 8 GB ones out), or
* its root filesystem sits on a spinning disk (queue/rotational == 1), found through partitions, NVMe
  names, device-mapper (LUKS, LVM, multipath) and md slaves.

A virtual machine skips the disk check (the disk is a file on the host, its rotational flag means nothing),
but low RAM still counts. A VM is detected by the `hypervisor` CPU flag (x86) or by a known VM vendor/product
in DMI (needed on arm64, which has no such flag).

Unknown, missing, virtual (loop, ram, zram), overlay (the live session) and virtio (vd*) all count as
"not spinning". Missing data never makes a PC weak on its own.

Known limits, on purpose: the kernel reports rotational=1 for most USB sticks and for some disks on
real hardware, so those count as "spinning" too. The suggestion text says "un disc mecanic sau un stick USB"
for that reason. The live session (overlay root) is never checked for its disk, only for RAM.
"""
import os
import re
from dataclasses import dataclass, field

MEMINFO = "/proc/meminfo"
MOUNTS = "/proc/mounts"
CPUINFO = "/proc/cpuinfo"
DEV_ROOT = "/dev"
SYS_ROOT = "/sys"

LOW_RAM_KIB = 4718592  # 4.5 GiB, see the module docstring

REASON_LOW_RAM = "low-ram"
REASON_SPINNING = "spinning-disk"

_NOT_SPINNING_PREFIXES = ("loop", "ram", "zram", "sr", "fd", "overlay", "vd")
_MAX_DEPTH = 6

# DMI sys_vendor / product_name substrings that identify a hypervisor. Microsoft is only a VM when the
# product is "Virtual Machine" (Hyper-V); Surface PCs are real hardware with vendor "Microsoft Corporation".
_VM_VENDORS = ("vmware", "innotek gmbh", "virtualbox", "qemu", "kvm", "parallels", "xen")
_HYPERV_VENDOR = "microsoft corporation"
_HYPERV_PRODUCT = "virtual machine"


@dataclass
class LowEndResult:
    weak: bool = False
    reasons: list = field(default_factory=list)
    mem_total_kib: "int | None" = None
    root_disk: "str | None" = None  # parent disk name of the root filesystem, when known
    spinning: bool = False
    virtual_machine: bool = False  # True: the disk check was skipped


def read_mem_total_kib(meminfo_path=MEMINFO):
    """MemTotal in KiB, or None when the file is missing or unreadable."""
    try:
        with open(meminfo_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r"MemTotal:\s+(\d+)\s+kB", line)
                if m:
                    return int(m.group(1))
    except OSError:
        return None
    return None


def _read_text(path):
    """File contents stripped, or '' when missing or unreadable. Never raises."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except (OSError, ValueError):
        return ""


def is_virtual_machine(cpuinfo_path=CPUINFO, sys_root=SYS_ROOT):
    """True when this system runs under a hypervisor. Missing files mean "not a VM". Never raises."""
    try:
        for line in _read_text(cpuinfo_path).splitlines():
            if line.lower().startswith("flags") and "hypervisor" in line.lower().split():
                return True
        dmi = os.path.join(sys_root, "class", "dmi", "id")
        vendor = _read_text(os.path.join(dmi, "sys_vendor")).lower()
        product = _read_text(os.path.join(dmi, "product_name")).lower()
        if any(v in vendor for v in _VM_VENDORS):
            return True
        if vendor == _HYPERV_VENDOR and product == _HYPERV_PRODUCT:
            return True
    except Exception:  # detection must never break the welcome app
        return False
    return False


def root_source(mounts_path=MOUNTS):
    """The device (or 'overlay', 'tmpfs', ...) mounted on /, or None."""
    try:
        with open(mounts_path, encoding="utf-8", errors="replace") as f:
            source = None
            for line in f:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == "/":
                    source = parts[0]  # the last entry for / wins, as the kernel stacks mounts
            return source
    except OSError:
        return None


def _device_name(source, dev_root=DEV_ROOT):
    """'/dev/sda2' -> 'sda2'; '/dev/mapper/luks-x' -> 'dm-0' (through its symlink). None when not a block device."""
    if not source or not source.startswith("/dev/"):
        return None
    path = os.path.join(dev_root, source[len("/dev/"):])
    try:
        real = os.path.realpath(path)
    except OSError:
        return None
    name = os.path.basename(real)
    if not name or name in (".", ".."):
        return None
    return name


def _is_partition(name, sys_root):
    return os.path.exists(os.path.join(sys_root, "class", "block", name, "partition"))


def _parent_disk(name, sys_root):
    """Parent disk of a partition, read from the /sys device tree; falls back to the name when unknown."""
    link = os.path.join(sys_root, "class", "block", name)
    try:
        parent = os.path.basename(os.path.dirname(os.path.realpath(link)))
    except OSError:
        parent = ""
    if parent and os.path.isdir(os.path.join(sys_root, "class", "block", parent)):
        return parent
    # name rules as a last resort: sda2 -> sda, nvme0n1p2 -> nvme0n1, mmcblk0p1 -> mmcblk0
    stripped = re.sub(r"p?\d+$", "", name)
    return stripped or None


def _is_spinning(name, sys_root, depth=0):
    if not name or depth > _MAX_DEPTH:
        return False
    if name.startswith(_NOT_SPINNING_PREFIXES):
        return False
    block = os.path.join(sys_root, "class", "block", name)
    if not os.path.isdir(block):
        return False
    slaves_dir = os.path.join(block, "slaves")
    # Every whole disk has a slaves/ directory; only stacked devices (LUKS, LVM, RAID) have entries in it.
    try:
        slaves = sorted(os.listdir(slaves_dir))
    except OSError:
        slaves = []
    if slaves:  # spinning if any underlying disk spins
        return any(_is_spinning(s, sys_root, depth + 1) for s in slaves)
    if _is_partition(name, sys_root):
        parent = _parent_disk(name, sys_root)
        if parent is None or parent == name:
            return False
        return _is_spinning(parent, sys_root, depth + 1)
    try:
        with open(os.path.join(block, "queue", "rotational"), encoding="utf-8") as f:
            return f.read().strip() == "1"
    except OSError:
        return False


def root_disk_info(mounts_path=MOUNTS, dev_root=DEV_ROOT, sys_root=SYS_ROOT):
    """(disk_name, spinning) for the root filesystem. disk_name is None when it cannot be resolved."""
    try:
        source = root_source(mounts_path)
        name = _device_name(source, dev_root)
        if name is None:
            return None, False
        disk = _parent_disk(name, sys_root) if _is_partition(name, sys_root) else name
        return disk, _is_spinning(name, sys_root)
    except Exception:  # detection must never break the welcome app
        return None, False


def detect(meminfo_path=MEMINFO, mounts_path=MOUNTS, dev_root=DEV_ROOT, sys_root=SYS_ROOT,
           cpuinfo_path=CPUINFO):
    """Return LowEndResult. Never raises."""
    result = LowEndResult()
    try:
        result.mem_total_kib = read_mem_total_kib(meminfo_path)
        if result.mem_total_kib is not None and result.mem_total_kib < LOW_RAM_KIB:
            result.reasons.append(REASON_LOW_RAM)
        result.virtual_machine = is_virtual_machine(cpuinfo_path, sys_root)
        if not result.virtual_machine:
            result.root_disk, result.spinning = root_disk_info(mounts_path, dev_root, sys_root)
        if result.spinning:
            result.reasons.append(REASON_SPINNING)
    except Exception:
        result.reasons = []
    result.weak = bool(result.reasons)
    return result
