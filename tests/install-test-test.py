#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""build/ci/install-test.py without a virtual machine: the scenarios match the workflow, the installer pages it drives
are those of settings.conf, it finds its way on a drawn page, and it types nothing that depends on the keyboard layout.
The installation itself runs only in .github/workflows/install-test.yml."""
import importlib.util
import re
import subprocess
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
def page(top, box):
    rows = []
    for y in range(1080):
        row = bytearray(bytes((43, 24, 16)) * it.WIDTH)
        if top <= y < top + 620:
            row[638 * 3:1472 * 3] = bytes(it.CREAM) * (1472 - 638)
            if abs(y - top - box) < 7:
                row[647 * 3:661 * 3] = b"\xff" * 3 * 14
        rows.append(bytes(row))
    return it.WIDTH, 1080, b"".join(rows)


for top, box in ((248, 356), (240, 329)):
    frame = page(top, box)
    assert it.page_top(frame) == top and it.autologin_box(frame, top) == top + box
assert it.changed(page(248, 356), page(248, 356)) == 0 < it.changed(page(248, 356), page(260, 356))

subprocess.run(["bash", "-n", ROOT / "build/ci/install-check.sh"], check=True)
print("install-test-test: OK")
