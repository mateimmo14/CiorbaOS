#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Checks the printing and boot-service lines in build/chroot/setup.sh without running systemctl.

It replays the `systemctl enable/disable` lines of setup.sh in order, in a small model of systemd:
disabling cups.service also disables the units in its [Install] Also= list (cups.socket, cups.path),
as upstream CUPS ships it. Then it checks the end state:
  - cups.socket and cups.path are enabled (CUPS starts on demand),
  - cups.service is not enabled (it does not start at every boot),
  - avahi-daemon.service is enabled (network printer discovery, .local names),
  - earlyoom.service is enabled, and its line ends with `|| true` (the package may be missing).
It also checks that no mount unit we ship can make a boot ordering cycle.
Run:  python3 -I tests/services-test.py
"""
from pathlib import Path
import re
import sys

SETUP = Path(__file__).resolve().parents[1] / "build/chroot/setup.sh"

# [Install] Also= lists of the units we touch (from upstream CUPS scheduler/*.in).
ALSO = {
    "cups.service": ["cups.socket", "cups.path"],
}

failures = []


def check(cond, message):
    if not cond:
        failures.append(message)
    print(("ok   " if cond else "FAIL ") + message)


def systemd_block(lines):
    """Lines between the '# ---- services --' marker and the next section marker."""
    start = next((i for i, l in enumerate(lines) if "services --" in l), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("# ----")), len(lines))
    return lines[start:end]


def replay(block):
    enabled = set()
    for line in block:
        stripped = line.strip()
        if stripped.startswith("#") or not stripped:
            continue
        m = re.match(r"systemctl\s+(enable|disable)\s+(.*)$", stripped)
        if not m:
            continue
        action, rest = m.group(1), m.group(2)
        units = [u for u in re.split(r"\s+", rest.split("2>")[0].split("||")[0].strip()) if u.endswith(
            (".service", ".socket", ".path", ".timer", ".mount"))]
        for unit in units:
            if action == "enable":
                enabled.add(unit)
            else:
                enabled.discard(unit)
                for also in ALSO.get(unit, []):
                    enabled.discard(also)
    return enabled


def main():
    text = SETUP.read_text(encoding="utf-8")
    lines = text.splitlines()
    block = systemd_block(lines)
    check(block is not None, "setup.sh has a services section")
    if block is None:
        return 1

    enabled = replay(block)
    check("cups.socket" in enabled, "cups.socket is enabled (CUPS socket activation)")
    check("cups.path" in enabled, "cups.path is enabled")
    check("cups.service" not in enabled, "cups.service is not enabled (no CUPS daemon at every boot)")
    check("avahi-daemon.service" in enabled, "avahi-daemon.service is enabled (printer discovery, .local names)")
    check("earlyoom.service" in enabled, "earlyoom.service is enabled")

    earlyoom_lines = [l for l in block if re.search(r"systemctl\s+enable\s+earlyoom\.service", l)]
    check(len(earlyoom_lines) == 1 and earlyoom_lines[0].rstrip().endswith("|| true"),
          "earlyoom enable line ends with `|| true`")

    # Ordering: the cups.service disable must come before the socket/path enable, or Also= undoes it.
    order = [i for i, l in enumerate(block) if re.search(r"systemctl\s+disable\s+cups\.service", l)]
    enable_sp = [i for i, l in enumerate(block) if re.search(r"systemctl\s+enable\s+cups\.socket", l)]
    check(bool(order) and bool(enable_sp) and order[-1] < enable_sp[-1],
          "cups.service is disabled before cups.socket/cups.path are enabled")

    # cups-browsed is WantedBy=multi-user.target and Requires=cups.service, so installing it would start CUPS at every boot.
    # Every package list (common, per arch, per edition): the name must not be in any of them.
    build_dir = SETUP.parent.parent.parent / "build"
    names = set()
    for lst in sorted(build_dir.glob("packages*.list")):
        names |= {l.split()[0] for l in lst.read_text(encoding="utf-8").splitlines()
                  if l.strip() and not l.lstrip().startswith("#")}
    check("cups-browsed" not in names, "cups-browsed is in no build/packages*.list (it would pull cups.service at boot)")

    # A mount with default dependencies is Before=local-fs.target. Ordering it after a service (all of
    # which start after local-fs.target) makes a cycle, and systemd then drops a boot job at random.
    for unit in sorted((SETUP.parents[2] / "overlay/usr/lib/systemd/system").glob("*.mount")):
        body = unit.read_text(encoding="utf-8")
        if re.search(r"^(After|Requires|BindsTo)=.*\.service", body, re.M):
            check(re.search(r"^DefaultDependencies=no$", body, re.M) is not None,
                  f"{unit.name} orders after a service, so it has DefaultDependencies=no")
            check(re.search(r"^Conflicts=umount\.target$", body, re.M) is not None
                  and re.search(r"^Before=umount\.target$", body, re.M) is not None,
                  f"{unit.name} is still unmounted at shutdown")

    print()
    if failures:
        print(f"{len(failures)} check(s) failed")
        return 1
    print("all services checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
