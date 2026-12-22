#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""build/ci/install-test.py without a virtual machine: the scenarios match the workflow, the installer pages it drives
are those of settings.conf, it finds its way on a drawn page, and it types nothing that depends on the keyboard layout.
The installation itself runs only in .github/workflows/install-test.yml."""
import importlib.util
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("install_test", ROOT / "build/ci/install-test.py")
it = importlib.util.module_from_spec(spec)
spec.loader.exec_module(it)

# scenarios: the workflow offers exactly these, and its artifact name is the edition
workflow = (ROOT / ".github/workflows/install-test.yml").read_text()
options = re.search(r"options: \[(.+)\]", workflow)[1].split(", ")
matrix = re.findall(r'"([a-z-]+)"', re.search(r"'(\[.+?\])'", workflow)[1])
assert options == ["all", *it.SCENARIOS] and matrix == list(it.SCENARIOS)
assert all(s["edition"] == name.split("-")[0] for name, s in it.SCENARIOS.items())
assert sorted(s["edition"] for s in it.SCENARIOS.values() if s.get("restarts")) == ["bors", "polonic"]
assert {s["mode"] for s in it.SCENARIOS.values()} == {"bios", "uefi"}

# the pages: a new or moved one breaks the script, so say it here
settings = (ROOT / "overlay/etc/calamares/settings.conf").read_text()
pages = re.findall(r"  - (\S+)", settings[settings.index("- show:"):settings.index("- exec:")])
assert pages == ["welcome", "locale", "keyboard", "partition", "users", "packagechooser@presets",
                 "packagechooserq@desktops", "packagechooserq@apps", "summary"], pages
apps = re.findall(r'"id": "(\w+)"', (ROOT / "overlay/usr/share/calamares/branding/ciorba/Extras.js").read_text())
assert apps[5] == "gufw", "the script ticks the sixth app"
assert all((ROOT / "overlay" / name).is_file() for name in it.LIVE_FILES)

# typing
it.key_for("-")
for text in (it.PASSWORD, it.USER, "sudo systemctl start serial-getty@ttyS0", "ciorba-installer"):
    assert all(it.key_for(c) for c in text)
try:
    it.key_for("[")
    raise SystemExit("[ must be refused")
except ValueError:
    pass


# finding the page and the check box
def draw(left, top, box, height=620):
    rows = []
    for y in range(1080):
        row = bytearray(bytes((43, 24, 16)) * it.WIDTH)
        if top <= y < top + height:
            row[left * 3:(left + 834) * 3] = bytes(it.CREAM) * 834
            if abs(y - top - box) < 7:
                row[(left + 9) * 3:(left + 23) * 3] = b"\xff" * 3 * 14
        rows.append(bytes(row))
    return it.WIDTH, 1080, b"".join(rows)


for left, top, box in ((638, 248, 356), (643, 241, 329)):   # Bors, Polonic
    frame = draw(left, top, box)
    assert it.page(frame) == (left, top, top + 620) and it.autologin_box(frame, left, top) == top + box
assert it.page(draw(638, 190, 0, 819)) == (638, 190, 1009)   # the summary
a, b = draw(638, 248, 356), draw(638, 260, 356)
assert it.changed(a, a) == 0 < it.changed(a, b)

# a unit that failed and runs again is still reported, by name and once
CHECK = ROOT / "build/ci/install-check.sh"
subprocess.run(["bash", "-n", CHECK], check=True)
GOOD = "Starting accounts-daemon.service - Accounts Service...\nStarted accounts-daemon.service - Accounts Service.\n"
BAD = """accounts-daemon.service: Main process exited, code=exited, status=226/NAMESPACE
accounts-daemon.service: Failed with result 'exit-code'.
Failed to start accounts-daemon.service - Accounts Service.
"""
WHY = "[    5.1] ciorba (s-daemon)[446]: accounts-daemon.service: Failed to set up mount namespacing: /run/systemd/seats"


def journal(text):
    with tempfile.TemporaryDirectory() as tmp:
        for name, body in (("journalctl", f"case \"$*\" in *_PID=1*) cat <<'END'\n{text}END\n;; *) echo \"{WHY}\" ;; esac"),
                           ("systemctl", "echo active")):
            Path(tmp, name).write_text("#!/bin/bash\n" + body + "\n")
            Path(tmp, name).chmod(0o755)
        env = {**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}"}
        return subprocess.run(["bash", CHECK, "journal"], env=env, check=True, capture_output=True, text=True).stdout


CYCLE = """mnt-hgfs.mount: Found ordering cycle on open-vm-tools.service/start
mnt-hgfs.mount: Job open-vm-tools.service/start deleted to break ordering cycle starting with mnt-hgfs.mount/start
"""
assert journal(GOOD) == "OK no ordering cycle\nOK no unit failed since the start\n"
assert journal(CYCLE + GOOD) == f"FAIL ordering cycle: {CYCLE.strip().replace(chr(10), ';')}\nOK no unit failed since the start\n"
assert journal(GOOD + BAD + GOOD) == f"OK no ordering cycle\nFAIL accounts-daemon.service failed since the start (now active): {WHY}\n"
assert journal(GOOD + "Failed to start a.service.\nb@1.service: Failed with result 'timeout'.\n").count("FAIL ") == 2
assert journal("").startswith("FAIL ")
print("install-test-test: OK")
