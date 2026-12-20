#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Checks the installer's app choices: ids in the chooser files match ciorbaapps.conf, every apt
package exists (needs apt lists, e.g. on Ubuntu 24.04), and the job logic works against a fake
libcalamares (no real install, no root).

  /usr/bin/python3.12 tests/calamares-apps-test.py
"""
import importlib.util
import json
import os
import subprocess
import sys
import types

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(REPO, "overlay/etc/calamares/modules")
load = lambda n: yaml.safe_load(open(os.path.join(MOD, n), encoding="utf-8"))  # noqa: E731

cfg = load("ciorbaapps.conf")
presets, apps = load("packagechooser_presets.conf"), load("packagechooser_apps.conf")
assert apps["qmlFilename"] == "Extras" and apps["method"] == "legacy"
assert load("users.conf")["hostname"]["template"] == "ciorba"
assert "packagechooserq@apps" in load("../settings.conf")["sequence"][0]["show"]
with open(os.path.join(REPO, "overlay/usr/share/calamares/branding/ciorba/Extras.js"), encoding="utf-8") as file:
    apps["items"] = json.loads(file.read().split("var apps = ", 1)[1])
errors = []

for chooser, table, name in ((presets, cfg["presets"], "presets"), (apps, cfg["apps"], "apps")):
    ids = [i["id"] for i in chooser["items"]]
    if set(ids) != set(table):
        errors.append(f"{name}: chooser ids {sorted(ids)} != conf keys {sorted(table)}")
    for i in chooser["items"]:
        if not i.get("name") or not i.get("description"):
            errors.append(f"{name}/{i['id']}: missing name or description")
if presets.get("default") not in cfg["presets"]:
    errors.append("default preset is not defined")
# entries with a `command` (the proprietary-drivers option): argv list + a marker word for Bun venit
for name, table in (("presets", cfg["presets"]), ("apps", cfg["apps"])):
    for ident, entry in table.items():
        if isinstance(entry, dict) and "command" in entry:
            if not (isinstance(entry["command"], list) and entry["command"] and all(isinstance(a, (str, int)) for a in entry["command"])):
                errors.append(f"{name}/{ident}: command must be a non-empty argv list")
            if not entry.get("marker"):
                errors.append(f"{name}/{ident}: command entries need a marker")
drv = cfg["apps"].get("drivers", {})
if drv.get("marker") != "drivere" or drv.get("command", [None, None])[:2] != ["ubuntu-drivers", "install"]:
    errors.append("apps/drivers must run `ubuntu-drivers install` and leave the marker 'drivere'")
# the Romanian chooser text promises internet + NVIDIA/Wi-Fi
drv_item = next((i for i in apps["items"] if i["id"] == "drivers"), {})
for word in ("NVIDIA", "Wi-Fi", "internet"):
    if word not in drv_item.get("name", "") + drv_item.get("description", ""):
        errors.append(f"drivers chooser text should mention {word}")

# --- fake libcalamares -------------------------------------------------------------
calls, gsdata = [], {}
lc = types.ModuleType("libcalamares")
lc.globalstorage = types.SimpleNamespace(value=lambda k: gsdata.get(k))
lc.job = types.SimpleNamespace(configuration=cfg, setprogress=lambda p: None)
utils = types.ModuleType("libcalamares.utils")
utils.debug = utils.warning = lambda *a, **k: None
rc = {"value": 0}
utils.target_env_call = lambda cmd, *a, **k: (calls.append(cmd), rc["value"])[1]
lc.utils = utils
sys.modules.update({"libcalamares": lc, "libcalamares.utils": utils})
spec = importlib.util.spec_from_file_location("ciorbaapps", os.path.join(REPO, "overlay/usr/lib/ciorba/calamares-modules/ciorbaapps/main.py"))
job = importlib.util.module_from_spec(spec)
spec.loader.exec_module(job)

import tempfile  # noqa: E402

root = tempfile.mkdtemp()
os.makedirs(root + "/etc")
os.symlink("../run/systemd/resolve/stub-resolv.conf", root + "/etc/resolv.conf")


def scenario(label, presets_v, apps_v, internet, fail_rc=0):
    calls.clear()
    gsdata.clear()
    gsdata.update({"rootMountPoint": root, "packagechooser_presets": presets_v, "packagechooser_apps": apps_v, "hasInternet": internet})
    rc["value"] = fail_rc
    marker = root + "/var/lib/ciorba/apps-not-installed"
    if os.path.exists(marker):
        os.remove(marker)
    assert job.run() is None, label
    assert os.path.islink(root + "/etc/resolv.conf"), f"{label}: resolv.conf symlink not restored"
    return [c for c in calls if "install" in c and "apt-get" in c], os.path.exists(marker)


def marker_lines():
    with open(root + "/var/lib/ciorba/apps-not-installed", encoding="utf-8") as f:
        return f.read().split()


def drivers_calls():
    return [c for c in calls if "ubuntu-drivers" in c]


inst, marker = scenario("minim", "minim", "", True)
assert inst[0][-1] == "ciorba-screensavers" and not marker
inst, marker = scenario("complet", "complet", "vlc,gimp", True)
pk = inst[0]
assert "vlc" in pk and "supertuxkart" in pk and "libreoffice-writer" in pk and pk.count("gimp") == 1, pk
assert "--no-install-recommends" in pk and "DEBIAN_FRONTEND=noninteractive" in pk and not marker
inst, marker = scenario("offline", "birou", "", False)
assert not inst and marker, "offline: skip and leave a note"
inst, marker = scenario("failing apt", "creativ", "", True, fail_rc=100)
assert len(inst) > 1 and marker, "bulk failure must fall back to one-by-one and leave a note"
# the proprietary-drivers option
inst, marker = scenario("drivers only", "minim", "drivers", True)
assert inst[0][-1] == "ciorba-screensavers" and not marker
dc = drivers_calls()
assert len(dc) == 1 and dc[0][-3:] == ["ubuntu-drivers", "install", "--no-oem"] and "DEBIAN_FRONTEND=noninteractive" in dc[0], dc
inst, marker = scenario("drivers fail", "minim", "drivers", True, fail_rc=1)
assert marker and set(marker_lines()) == {"drivere", "ciorba-screensavers"}, "failed drivers must leave exactly the line 'drivere'"
inst, marker = scenario("drivers offline", "minim", "drivers", False)
assert not drivers_calls() and marker and set(marker_lines()) == {"drivere", "ciorba-screensavers"}, "offline: do not run, leave 'drivere'"
inst, marker = scenario("apps + drivers fail", "minim", "vlc,drivers", True, fail_rc=100)
assert marker and set(marker_lines()) == {"vlc", "drivere", "ciorba-screensavers"}, marker_lines()
calls_order = [("drivers" if "ubuntu-drivers" in c else "apt") for c in calls if "install" in c]
assert calls_order[-1] == "drivers", "drivers run after the packages"
inst, marker = scenario("apps + drivers ok", "minim", "vlc,drivers", True)
assert [c for c in calls if "install" in c][0][-2:] == ["vlc", "ciorba-screensavers"] and len(drivers_calls()) == 1 and not marker
print("job logic OK")

# --- package names exist -----------------------------------------------------------
want = sorted({p for t in (cfg["presets"], cfg["apps"]) for k in t for p in job._expand(t, k)})
r = subprocess.run(["apt-cache", "policy", *want], capture_output=True, text=True)
if r.returncode != 0 or "Candidate: (none)" in r.stdout:
    errors.append("apt-cache policy reports a missing candidate (or apt unavailable)")
    print(r.stdout[-600:])
else:
    print(f"{len(want)} packages resolve")

if errors:
    print("\n".join("FAIL: " + e for e in errors))
    sys.exit(1)

# Steam is x86-only. The editor must be staged even when apt has no network.
from unittest.mock import patch
with patch.object(job.platform, "machine", return_value="x86_64"):
    inst, marker = scenario("games", "jocuri", "", True)
    assert {"steam-installer", "wine32:i386", "retroarch", "mgba-qt"} <= set(inst[0])
    assert calls.index(["dpkg", "--add-architecture", "i386"]) < calls.index(["apt-get", "-q", "update"])
with patch.object(job.platform, "machine", return_value="aarch64"):
    inst, marker = scenario("all", "complet", "", True)
    assert "steam-installer" not in inst[0] and "retroarch" in inst[0]
    assert any("/usr/local/bin/nvim" in c for c in calls)
scenario("developer offline", "dezvoltator", "", False)
assert any("/usr/local/bin/nvim" in c for c in calls)
print("OK")
