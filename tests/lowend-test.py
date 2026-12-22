#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Checks for ciorba_lowend (Bun venit's "Mod ușor" suggestion). Pure stdlib, no display needed.

Builds a fake /proc, /sys and /dev in a temp dir and runs detect() against it. The fake follows what the
Linux kernel really creates:
* a whole disk has queue/ (rotational), an EMPTY slaves/ and a holders/ (symlinks, one per stacked device);
* a partition has a `partition` file and no queue/ (its parent disk is the real device directory above it);
* a stacked device (dm-crypt, LVM, dm-multipath, md) has slaves/ symlinks to the devices under it, and
  holders/ on each of them; its queue/rotational is 1 when any slave is rotational, as the kernel sets it;
* /sys/class/block/<name> is a symlink into the device tree; /dev/<name> and /dev/mapper/<name> are symlinks.
Covered: 2 GB and "4 GB" PCs, 8 GB SSD/HDD, HDD partition, whole-disk HDD root, NVMe (+ multipath head),
mmcblk, btrfs root, USB stick, LUKS on whole disk / partition / SSD, LVM on LUKS on HDD, md RAID on HDD and
SSD, dm-multipath over HDDs, virtio, overlay root (live session), missing files, and the exact RAM cutoff.

Run:  python3 -I tests/lowend-test.py
"""
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "overlay/usr/lib/ciorba"))

import ciorba_lowend as lowend  # noqa: E402

KIB_PER_GIB = 1024 * 1024


class Fake:
    """A small /proc + /sys + /dev layout under one temp dir, shaped like the kernel's."""

    def __init__(self, base):
        self.base = base
        self.proc = os.path.join(base, "proc")
        self.sys = os.path.join(base, "sys")
        self.dev = os.path.join(base, "dev")
        for d in (self.proc, self.sys, self.dev,
                  os.path.join(self.sys, "class", "block"),
                  os.path.join(self.sys, "devices", "fake"),
                  os.path.join(self.dev, "mapper")):
            os.makedirs(d, exist_ok=True)
        self.meminfo = os.path.join(self.proc, "meminfo")
        self.mounts = os.path.join(self.proc, "mounts")
        self.cpuinfo = os.path.join(self.proc, "cpuinfo")  # absent by default: not a VM
        self.dmi = os.path.join(self.sys, "class", "dmi", "id")
        self.devdirs = {}  # name -> its real device directory under sys/devices
        self.parent_of = {}  # partition name -> disk name
        self.stacked = {}  # dm/md name -> list of slave names

    # --- memory and mounts -------------------------------------------------
    def set_mem(self, kib):
        with open(self.meminfo, "w") as f:
            f.write("MemFree:   100 kB\n")
            if kib is not None:
                f.write(f"MemTotal:       {kib} kB\n")
            f.write("MemAvailable:  200 kB\n")

    def set_cpuinfo(self, flags=None, features=None):
        """x86 writes a 'flags' line, arm64 writes a 'Features' line (no hypervisor flag there)."""
        with open(self.cpuinfo, "w") as f:
            f.write("processor\t: 0\n")
            if flags is not None:
                f.write(f"flags\t\t: {flags}\n")
            if features is not None:
                f.write(f"Features\t: {features}\n")

    def set_dmi(self, sys_vendor=None, product_name=None):
        os.makedirs(self.dmi, exist_ok=True)
        for fname, value in (("sys_vendor", sys_vendor), ("product_name", product_name)):
            if value is not None:
                with open(os.path.join(self.dmi, fname), "w") as f:
                    f.write(value + "\n")

    def set_root(self, source, fstype="ext4", opts="rw,relatime"):
        with open(self.mounts, "w") as f:
            f.write("proc /proc proc rw 0 0\n")
            f.write(f"{source} / {fstype} {opts} 0 0\n")

    # --- devices -----------------------------------------------------------
    def add_disk(self, name, rotational=None):
        """A whole disk: queue/rotational and an empty slaves/ (the kernel makes it for every disk)."""
        ddir = os.path.join(self.sys, "devices", "fake", name)
        os.makedirs(os.path.join(ddir, "queue"), exist_ok=True)
        os.makedirs(os.path.join(ddir, "slaves"), exist_ok=True)
        os.makedirs(os.path.join(ddir, "holders"), exist_ok=True)
        if rotational is not None:
            with open(os.path.join(ddir, "queue", "rotational"), "w") as f:
                f.write(f"{rotational}\n")
        self._register(name, ddir)
        return ddir

    def add_partition(self, disk, part):
        """A partition inside its disk's device directory: a `partition` file, no queue/, no slaves/."""
        pdir = os.path.join(self.devdirs[disk], part)
        os.makedirs(pdir, exist_ok=True)
        with open(os.path.join(pdir, "partition"), "w") as f:
            f.write("1\n")
        self._register(part, pdir)
        self.parent_of[part] = disk
        return pdir

    def add_stacked(self, name, slaves):
        """A dm (LUKS, LVM, multipath) or md device: slaves/ symlinks, holders/ on each slave, queue/rotational
        set the way the kernel sets it (rotational when any slave is rotational)."""
        ddir = os.path.join(self.sys, "devices", "virtual", "block", name)
        os.makedirs(os.path.join(ddir, "queue"), exist_ok=True)
        os.makedirs(os.path.join(ddir, "slaves"), exist_ok=True)
        for s in slaves:
            self._symlink(self.devdirs[s], os.path.join(ddir, "slaves", s))
            holders = os.path.join(self.devdirs[s], "holders")
            os.makedirs(holders, exist_ok=True)
            self._symlink(ddir, os.path.join(holders, name))
        rot = "1" if any(self.rotational_of(s) == 1 for s in slaves) else "0"
        with open(os.path.join(ddir, "queue", "rotational"), "w") as f:
            f.write(rot + "\n")
        self.stacked[name] = list(slaves)
        self._register(name, ddir)
        self.dev_node(name)
        return ddir

    def add_nvme_head(self, name, paths):
        """NVMe multipath head: no slaves/ entries; each path is only a link under the head, not a slave."""
        ddir = self.add_disk(name, rotational=0)
        for p in paths:
            os.makedirs(os.path.join(ddir, p), exist_ok=True)
        return ddir

    def rotational_of(self, name):
        if name in self.parent_of:
            return self.rotational_of(self.parent_of[name])
        if name in self.stacked:
            return 1 if any(self.rotational_of(s) == 1 for s in self.stacked[name]) else 0
        try:
            with open(os.path.join(self.devdirs[name], "queue", "rotational")) as f:
                return int(f.read().strip())
        except (OSError, KeyError, ValueError):
            return None

    def dev_node(self, name):
        with open(os.path.join(self.dev, name), "w") as f:
            f.write("")

    def mapper(self, mapper_name, target):
        """/dev/mapper/<mapper_name> -> ../<target>, as udev creates it."""
        link = os.path.join(self.dev, "mapper", mapper_name)
        if os.path.lexists(link):
            os.remove(link)
        os.symlink(os.path.join("..", target), link)

    def _register(self, name, ddir):
        self.devdirs[name] = ddir
        self.dev_node(name)
        link = os.path.join(self.sys, "class", "block", name)
        self._symlink(ddir, link)

    @staticmethod
    def _symlink(target, link):
        if os.path.lexists(link):
            os.remove(link)
        os.symlink(os.path.relpath(target, os.path.dirname(link)), link)

    def detect(self):
        return lowend.detect(self.meminfo, self.mounts, self.dev, self.sys, self.cpuinfo)


FAILURES = []


def check(name, cond, detail=""):
    if cond:
        print(f"ok   {name}")
    else:
        print(f"FAIL {name} {detail}")
        FAILURES.append(name)


def fresh(base_dir, label, mem_gib=7.7):
    path = os.path.join(base_dir, label)
    os.makedirs(path)
    f = Fake(path)
    f.set_mem(int(mem_gib * KIB_PER_GIB))
    return f


def main():
    base = tempfile.mkdtemp(prefix="lowend-test-")
    try:
        # 1. 2 GB PC, NVMe root -> weak for low RAM only
        f = fresh(base, "two-gb", mem_gib=2)
        f.add_disk("nvme0n1", rotational=0)
        f.add_partition("nvme0n1", "nvme0n1p2")
        f.set_root("/dev/nvme0n1p2")
        r = f.detect()
        check("2 GB is weak", r.weak is True, r)
        check("2 GB reason is low-ram only", r.reasons == [lowend.REASON_LOW_RAM], r.reasons)
        check("2 GB NVMe is not spinning", r.spinning is False and r.root_disk == "nvme0n1", r)

        # 2. "4 GB" PC reports 3.7 GiB -> still weak
        f = fresh(base, "four-gb-reports-3p7", mem_gib=3.7)
        f.add_disk("sda", rotational=0)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("4 GB PC reporting 3.7 GiB is weak", r.weak is True and lowend.REASON_LOW_RAM in r.reasons, r)
        check("3.7 GiB value kept", r.mem_total_kib == int(3.7 * KIB_PER_GIB), r.mem_total_kib)

        # 3. 8 GB, SSD (rotational 0) -> not weak
        f = fresh(base, "eight-gb")
        f.add_disk("sda", rotational=0)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("8 GB SSD is not weak", r.weak is False and r.reasons == [], r)

        # 4. HDD partition root, 8 GB -> weak for spinning disk only
        f = fresh(base, "hdd-partition")
        f.add_disk("sdb", rotational=1)
        f.add_partition("sdb", "sdb1")
        f.set_root("/dev/sdb1")
        r = f.detect()
        check("HDD partition is weak", r.weak is True, r)
        check("HDD reason is spinning-disk only", r.reasons == [lowend.REASON_SPINNING], r.reasons)
        check("HDD parent disk resolved to sdb", r.root_disk == "sdb" and r.spinning is True, r)

        # 5. NVMe 8 GB -> not weak
        f = fresh(base, "nvme-8gb")
        f.add_disk("nvme0n1", rotational=0)
        f.add_partition("nvme0n1", "nvme0n1p2")
        f.set_root("/dev/nvme0n1p2")
        r = f.detect()
        check("NVMe 8 GB is not weak", r.weak is False and r.root_disk == "nvme0n1", r)

        # 6. LUKS on HDD partition: /dev/mapper/luks -> dm-0 -> slave sda3 (partition of HDD sda) -> weak
        f = fresh(base, "luks-hdd")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda3")
        f.add_stacked("dm-0", ["sda3"])
        f.mapper("luks-root", "dm-0")
        f.set_root("/dev/mapper/luks-root")
        r = f.detect()
        check("LUKS on HDD is weak", r.weak is True and lowend.REASON_SPINNING in r.reasons, r)
        check("LUKS resolves through slaves to the disk", r.spinning is True, r)

        # 7. LUKS on SSD -> not weak
        f = fresh(base, "luks-ssd")
        f.add_disk("nvme0n1", rotational=0)
        f.add_partition("nvme0n1", "nvme0n1p3")
        f.add_stacked("dm-0", ["nvme0n1p3"])
        f.mapper("luks-root", "dm-0")
        f.set_root("/dev/mapper/luks-root")
        r = f.detect()
        check("LUKS on SSD is not weak", r.weak is False and r.spinning is False, r)

        # 8. virtio disk reporting rotational=1 -> ignored, not spinning
        f = fresh(base, "virtio")
        f.add_disk("vda", rotational=1)
        f.add_partition("vda", "vda1")
        f.set_root("/dev/vda1")
        r = f.detect()
        check("virtio rotational=1 is ignored", r.weak is False and r.spinning is False, r)

        # 9. overlay root (live session) -> not spinning
        f = fresh(base, "overlay-root")
        f.set_root("overlay")
        r = f.detect()
        check("overlay root is not spinning", r.weak is False and r.spinning is False and r.root_disk is None, r)

        # 10. 2 GB live overlay root still weak by RAM alone
        f = fresh(base, "overlay-root-low-ram", mem_gib=2)
        f.set_root("overlay")
        r = f.detect()
        check("overlay root + 2 GB is weak by RAM only", r.weak is True and r.reasons == [lowend.REASON_LOW_RAM], r)

        # 11. missing files everywhere -> no crash, not weak
        f = fresh(base, "missing")
        os.remove(f.meminfo)
        r = f.detect()  # no meminfo, no mounts
        check("missing files: not weak, no crash", r.weak is False and r.reasons == [] and r.mem_total_kib is None, r)

        # 12. root device missing from /sys -> not spinning, RAM still counts
        f = fresh(base, "device-missing-from-sys", mem_gib=2)
        f.set_root("/dev/sdz9")
        r = f.detect()
        check("device absent from sys: not spinning, RAM still counts",
              r.weak is True and r.reasons == [lowend.REASON_LOW_RAM], r)

        # 13. rotational file missing for a known disk -> not spinning
        f = fresh(base, "no-rotational-file")
        f.add_disk("sdc", rotational=None)
        f.set_root("/dev/sdc")
        r = f.detect()
        check("missing rotational file means not spinning", r.weak is False and r.spinning is False, r)

        # 14. exact cutoff: 4718592 kB (4.5 GiB) is NOT weak, one KiB less is weak
        f = fresh(base, "cutoff-equal")
        f.set_mem(lowend.LOW_RAM_KIB)
        f.add_disk("sda", rotational=0)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("exactly the cutoff is not weak", r.weak is False, r)
        f.set_mem(lowend.LOW_RAM_KIB - 1)
        r = f.detect()
        check("one KiB under the cutoff is weak", r.weak is True, r)

        # 15. MemTotal garbled -> unknown, not a crash
        f = fresh(base, "garbled-mem")
        with open(f.meminfo, "w") as fh:
            fh.write("MemTotal: lots\n")
        check("garbled MemTotal reads as unknown", lowend.read_mem_total_kib(f.meminfo) is None)

        # 16. MemTotal found when it is not the first line
        f = fresh(base, "mem-second-line")
        with open(f.meminfo, "w") as fh:
            fh.write("MemFree:  1 kB\nMemTotal:  2097152 kB\n")
        check("MemTotal found on any line", lowend.read_mem_total_kib(f.meminfo) == 2097152)

        # 17. the module's own default paths are the real ones
        check("default paths", lowend.MEMINFO == "/proc/meminfo" and lowend.SYS_ROOT == "/sys")

        # 18. whole-disk HDD root (ext4 directly on /dev/sdb, no partition table). The empty slaves/ must not
        #     hide the disk's own queue/rotational.
        f = fresh(base, "hdd-whole-disk")
        f.add_disk("sdb", rotational=1)
        f.set_root("/dev/sdb")
        r = f.detect()
        check("whole-disk HDD root is weak", r.weak is True and r.reasons == [lowend.REASON_SPINNING], r)
        check("whole-disk HDD root is its own disk", r.root_disk == "sdb" and r.spinning is True, r)

        # 19. whole-disk SSD root -> not weak (the empty slaves/ case on an SSD)
        f = fresh(base, "ssd-whole-disk")
        f.add_disk("sdb", rotational=0)
        f.set_root("/dev/sdb")
        r = f.detect()
        check("whole-disk SSD root is not weak", r.weak is False and r.spinning is False, r)

        # 20. LVM on LUKS on HDD partition: /dev/mapper/vg-root -> dm-1 -> dm-0 (LUKS) -> sda3 -> sda (HDD)
        f = fresh(base, "lvm-on-luks-hdd")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda3")
        f.add_stacked("dm-0", ["sda3"])
        f.add_stacked("dm-1", ["dm-0"])
        f.mapper("vg-root", "dm-1")
        f.set_root("/dev/mapper/vg-root")
        r = f.detect()
        check("LVM on LUKS on HDD is weak", r.weak is True and r.reasons == [lowend.REASON_SPINNING], r)

        # 21. LVM on LUKS on SSD -> not weak
        f = fresh(base, "lvm-on-luks-ssd")
        f.add_disk("nvme0n1", rotational=0)
        f.add_partition("nvme0n1", "nvme0n1p3")
        f.add_stacked("dm-0", ["nvme0n1p3"])
        f.add_stacked("dm-1", ["dm-0"])
        f.mapper("vg-root", "dm-1")
        f.set_root("/dev/mapper/vg-root")
        r = f.detect()
        check("LVM on LUKS on SSD is not weak", r.weak is False and r.spinning is False, r)

        # 22. LUKS directly on a whole HDD (holders/ on the disk, no partition) -> weak
        f = fresh(base, "luks-whole-hdd")
        f.add_disk("sdb", rotational=1)
        f.add_stacked("dm-0", ["sdb"])
        f.mapper("luks-root", "dm-0")
        f.set_root("/dev/mapper/luks-root")
        r = f.detect()
        check("LUKS on whole HDD is weak", r.weak is True and r.spinning is True, r)

        # 23. LUKS directly on a whole SSD -> not weak
        f = fresh(base, "luks-whole-ssd")
        f.add_disk("sdb", rotational=0)
        f.add_stacked("dm-0", ["sdb"])
        f.mapper("luks-root", "dm-0")
        f.set_root("/dev/mapper/luks-root")
        r = f.detect()
        check("LUKS on whole SSD is not weak", r.weak is False and r.spinning is False, r)

        # 24. md RAID1 on two HDD partitions -> weak; on two SSD partitions -> not weak
        f = fresh(base, "md-raid-hdd")
        f.add_disk("sda", rotational=1)
        f.add_disk("sdb", rotational=1)
        f.add_partition("sda", "sda2")
        f.add_partition("sdb", "sdb2")
        f.add_stacked("md127", ["sda2", "sdb2"])
        f.set_root("/dev/md127")
        r = f.detect()
        check("md RAID on HDD is weak", r.weak is True and r.spinning is True, r)

        f = fresh(base, "md-raid-ssd")
        f.add_disk("nvme0n1", rotational=0)
        f.add_disk("nvme1n1", rotational=0)
        f.add_partition("nvme0n1", "nvme0n1p2")
        f.add_partition("nvme1n1", "nvme1n1p2")
        f.add_stacked("md127", ["nvme0n1p2", "nvme1n1p2"])
        f.set_root("/dev/md127")
        r = f.detect()
        check("md RAID on SSD is not weak", r.weak is False and r.spinning is False, r)

        # 25. dm-multipath over two HDD paths (/dev/mapper/mpatha -> dm-2 -> sdc, sdd) -> weak
        f = fresh(base, "multipath-hdd")
        f.add_disk("sdc", rotational=1)
        f.add_disk("sdd", rotational=1)
        f.add_stacked("dm-2", ["sdc", "sdd"])
        f.mapper("mpatha", "dm-2")
        f.set_root("/dev/mapper/mpatha")
        r = f.detect()
        check("dm-multipath over HDD is weak", r.weak is True and r.spinning is True, r)

        # 26. NVMe multipath head (/dev/nvme1n1 with per-path links, no slaves) -> not weak
        f = fresh(base, "nvme-multipath")
        f.add_nvme_head("nvme1n1", ["nvme1c0n1", "nvme1c1n1"])
        f.add_partition("nvme1n1", "nvme1n1p2")
        f.set_root("/dev/nvme1n1p2")
        r = f.detect()
        check("NVMe multipath head is not weak", r.weak is False and r.root_disk == "nvme1n1", r)

        # 27. eMMC/SD root (mmcblk0p2, rotational 0) -> not weak
        f = fresh(base, "mmcblk")
        f.add_disk("mmcblk0", rotational=0)
        f.add_partition("mmcblk0", "mmcblk0p2")
        f.set_root("/dev/mmcblk0p2")
        r = f.detect()
        check("mmcblk root is not weak", r.weak is False and r.root_disk == "mmcblk0", r)

        # 28. btrfs root (with subvol mount option) on an HDD partition -> weak
        f = fresh(base, "btrfs-hdd")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2", fstype="btrfs", opts="rw,relatime,subvol=/@")
        r = f.detect()
        check("btrfs root on HDD is weak", r.weak is True and r.root_disk == "sda", r)

        # 29. USB stick: the kernel reports rotational=1 for most sticks, so it counts as spinning (known limit;
        #     the suggestion text names USB sticks for this reason)
        f = fresh(base, "usb-stick")
        f.add_disk("sdb", rotational=1)
        f.add_partition("sdb", "sdb1")
        f.set_root("/dev/sdb1")
        r = f.detect()
        check("USB stick reporting rotational=1 counts as spinning (documented limit)",
              r.weak is True and r.spinning is True, r)

        # 30. USB stick reporting rotational=0 -> not spinning
        f = fresh(base, "usb-stick-nonrot")
        f.add_disk("sdb", rotational=0)
        f.add_partition("sdb", "sdb1")
        f.set_root("/dev/sdb1")
        r = f.detect()
        check("USB stick reporting rotational=0 is not spinning", r.weak is False and r.spinning is False, r)

        # 31. the 4.5 GiB cutoff: every 4 GB PC counts, 6 GB and 8 GB do not
        f = fresh(base, "cutoff-4gb-variants")
        f.add_disk("sda", rotational=0)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        for label, kib in (("3.95 GiB", int(3.95 * KIB_PER_GIB)), ("exactly 4 GiB", 4 * KIB_PER_GIB)):
            f.set_mem(kib)
            r = f.detect()
            check(f"{label} PC is weak (low RAM)", r.weak is True and lowend.REASON_LOW_RAM in r.reasons, r)
        f.set_mem(int(5.7 * KIB_PER_GIB))
        r = f.detect()
        check("6 GB PC (reports about 5.7 GiB) is not weak", r.weak is False, r)
        f.set_mem(int(7.7 * KIB_PER_GIB))
        r = f.detect()
        check("8 GB PC is not weak", r.weak is False, r)
        check("cutoff constant is 4.5 GiB", lowend.LOW_RAM_KIB == 4718592, lowend.LOW_RAM_KIB)

        # 32. VMware on x86: hypervisor flag + DMI. Spinning virtual disk is ignored, 8 GB -> not weak.
        f = fresh(base, "vmware-x86")
        f.set_cpuinfo(flags="fpu vme de pse hypervisor lahf_lm")
        f.set_dmi(sys_vendor="VMware, Inc.", product_name="VMware Virtual Platform")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("VMware x86 is a VM and skips the disk check",
              r.virtual_machine is True and r.spinning is False and r.weak is False, r)

        # 33. VMware detected by DMI alone (no hypervisor flag in cpuinfo)
        f = fresh(base, "vmware-dmi-only")
        f.set_cpuinfo(flags="fpu vme de pse lahf_lm")
        f.set_dmi(sys_vendor="VMware, Inc.")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("VMware by DMI alone is a VM", r.virtual_machine is True and r.weak is False, r)

        # 34. VirtualBox on arm64: no hypervisor flag exists there, so DMI decides. Spinning disk is skipped.
        f = fresh(base, "virtualbox-arm64")
        f.set_cpuinfo(features="fp asimd evtstrm aes pmull sha1 sha2 crc32 atomics")
        f.set_dmi(sys_vendor="innotek GmbH", product_name="VirtualBox")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("VirtualBox on arm64 is a VM and skips the disk check",
              r.virtual_machine is True and r.spinning is False and r.weak is False, r)

        # 35. VirtualBox on arm64 with 2 GB: the VM skips the disk only, low RAM still counts
        f = fresh(base, "virtualbox-arm64-2gb", mem_gib=2)
        f.set_cpuinfo(features="fp asimd evtstrm aes")
        f.set_dmi(sys_vendor="innotek GmbH", product_name="VirtualBox")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("VM with 2 GB is weak by RAM only", r.weak is True and r.reasons == [lowend.REASON_LOW_RAM], r)

        # 36. Microsoft Surface with a spinning disk is real hardware, not a VM -> weak by disk
        f = fresh(base, "surface-hdd")
        f.set_cpuinfo(flags="fpu vme de pse lahf_lm")
        f.set_dmi(sys_vendor="Microsoft Corporation", product_name="Surface Laptop 3")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("Surface with HDD is not a VM and is weak by disk",
              r.virtual_machine is False and r.reasons == [lowend.REASON_SPINNING], r)

        # 37. Hyper-V (Microsoft + product "Virtual Machine") is a VM
        f = fresh(base, "hyperv")
        f.set_dmi(sys_vendor="Microsoft Corporation", product_name="Virtual Machine")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("Hyper-V is a VM", r.virtual_machine is True and r.weak is False, r)

        # 38. missing cpuinfo and DMI files: not a VM, disk check runs, no crash
        f = fresh(base, "no-cpuinfo-no-dmi")
        f.add_disk("sda", rotational=1)
        f.add_partition("sda", "sda2")
        f.set_root("/dev/sda2")
        r = f.detect()
        check("missing cpuinfo and DMI: not a VM, disk still counts",
              r.virtual_machine is False and r.reasons == [lowend.REASON_SPINNING], r)

        # 39. is_virtual_machine never raises, even when its inputs are directories
        f = fresh(base, "vm-check-garbage")
        os.makedirs(f.cpuinfo)  # a directory where a file is expected
        os.makedirs(os.path.join(f.dmi, "sys_vendor"))
        check("is_virtual_machine never raises on bad inputs",
              lowend.is_virtual_machine(f.cpuinfo, f.sys) is False)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    if FAILURES:
        print(f"\n{len(FAILURES)} FAILED: {', '.join(FAILURES)}")
        return 1
    print("\nall lowend checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
