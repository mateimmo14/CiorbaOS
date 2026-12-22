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
settings = load("../settings.conf")
show, steps = settings["sequence"][0]["show"], settings["sequence"][1]["exec"]
at = show.index("packagechooserq@desktops")
assert show[at - 1:at + 2] == ["packagechooser@presets", "packagechooserq@desktops", "packagechooserq@apps"]
assert {"id": "desktops", "module": "packagechooserq", "config": "packagechooser_desktops.conf"} in settings["instances"]
page = load("packagechooser_desktops.conf")
assert page["qmlFilename"] == "Desktops" and page["method"] == "legacy" and page["qmlSearch"] == "branding"
# The user has to exist before the login settings are written; the clean-up must not undo them.
assert steps.index("users") < steps.index("ciorbaapps") < steps.index("shellprocess@cleanup")
cleanup = [c if isinstance(c, str) else c["command"] for c in load("shellprocess_cleanup.conf")["script"]]
assert "systemctl enable NetworkManager || true" in cleanup and "/usr/lib/ciorba/set-display-manager || true" in cleanup
assert not any("gdm3" in c or "/usr/share/ciorba" in c for c in cleanup), "no login manager by name; keep the retry files"
assert load("users.conf")["doAutologin"] is False
with open(os.path.join(REPO, "overlay/usr/share/calamares/branding/ciorba/Desktops.js"), encoding="utf-8") as file:
    text = file.read()
assert text.count('\nvar current = "bors"\n') == 1, "the image build rewrites exactly this line"
desktops = json.loads(text.split("var desktops = ", 1)[1])
assert {d["id"] for d in desktops} == set(cfg["desktops"]) == {"bors", "polonic"} == set(cfg["editions"])
for d in desktops:
    assert d["name"] == cfg["desktops"][d["id"]] and " MB" in d["description"], d
assert "XFCE" not in text and "4 GB" in next(d for d in desktops if d["id"] == "bors")["warning"]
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
hook = {"run": None}  # a scenario may answer (or act) for single commands; None = the general result


def fake_call(cmd, *_args, **_kwargs):
    calls.append(cmd)
    answer = hook["run"](cmd) if hook["run"] else None
    return rc["value"] if answer is None else answer


utils.target_env_call = fake_call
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
swapped = {p for e in cfg["editions"].values() for p in e.get("replace", {}).values()}
want = sorted(swapped | {p for t in (cfg["presets"], cfg["apps"]) for k in t for p in job._expand(t, k)})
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

# --- extra desktops -----------------------------------------------------------------
from pathlib import Path  # noqa: E402

target = Path(root)
SETDM = "/usr/lib/ciorba/set-display-manager"
HELPER = "/usr/lib/ciorba/store-helper"  # its own work is checked in tests/store-desktop-test.py
note = target / "var/lib/ciorba/apps-not-installed"
status = target / "var/lib/dpkg/status"
status.parent.mkdir(parents=True)
(target / "etc/ciorba").mkdir()


def desktop(edition, chosen, internet=True, apps="", autologin=None, run=None):
    """Runs the job; returns (ids given to the desktop helper, set-display-manager calls, note lines)."""
    calls.clear()
    gsdata.clear()
    gsdata.update({"rootMountPoint": root, "packagechooser_presets": "minim", "packagechooser_apps": apps,
                   "packagechooser_desktops": chosen, "hasInternet": internet})
    if autologin:
        gsdata["autoLoginUser"] = autologin
    (target / "etc/ciorba/edition").write_text(f"DESKTOP={edition}\n")
    status.write_text("Package: wine\nStatus: install ok installed\n\nPackage: gimp\nStatus: install ok unpacked\n")
    note.unlink(missing_ok=True)
    rc["value"], hook["run"] = 0, run
    assert job.run() is None, "an extra desktop may never fail the installation"
    hook["run"] = None
    assert os.path.islink(root + "/etc/resolv.conf"), "resolv.conf symlink not restored"
    return ([c[2] for c in calls if c[:2] == [HELPER, "desktop-install"]], [c for c in calls if c[0] == SETDM],
            note.read_text().split() if note.exists() else [])


# desktops first, then apps, then the login; the helper sets the default session itself
assert desktop("bors", "polonic", apps="vlc,gimp", autologin="ana") == (["polonic"], [[SETDM, "--autologin", "ana"]], [])
names = [next(k for k in (HELPER, "update", "install", SETDM) if k in c) for c in calls]
assert names == [HELPER, "update", "install", SETDM], names
assert calls[2][-3:] == ["vlc", "gimp", "ciorba-screensavers"]
# the screensavers belong to the Bors ISO only; the ISO's own desktop and unknown ids are not extra desktops
assert desktop("polonic", "bors") == (["bors"], [], []) and not any("ciorba-screensavers" in c for c in calls)
assert desktop("polonic", "polonic,kde") == ([], [], [])
# automatic login works with nothing chosen and offline; without the tick nothing is touched
assert desktop("polonic", "", internet=False, autologin="ana") == ([], [[SETDM, "--autologin", "ana"]], [])
assert desktop("polonic", "", internet=False) == ([], [], [])
assert desktop("polonic", "bors", internet=False) == ([], [], ["desktop:bors"])
# failure: noted, apps and automatic login still go on; "installed, login settings failed" (4) is not a retry
fails = lambda code: lambda c: code if c[0] == HELPER else None  # noqa: E731
got = desktop("bors", "polonic", apps="vlc", autologin="ana", run=fails(1))
assert got == (["polonic"], [[SETDM, "--autologin", "ana"]], ["desktop:polonic"]) and any("vlc" in c for c in calls)
assert desktop("bors", "polonic", run=fails(4))[2] == []


# an exception anywhere is contained and everything unfinished is noted
def explode(cmd):
    if cmd[0] == HELPER:
        raise RuntimeError("boom")


assert desktop("bors", "polonic", apps="vlc,drivers", autologin="ana", run=explode)[1:] == (
    [[SETDM, "--autologin", "ana"]], ["desktop:polonic", "vlc", "ciorba-screensavers", "drivere"])
# per-edition packages
gsdata["packagechooser_presets"] = "birou"
for edition, office in (("bors", "libreoffice-gnome"), ("polonic", "libreoffice-gtk3")):
    (target / "etc/ciorba/edition").write_text(f"DESKTOP={edition}\n")
    calls.clear()
    job.run()
    assert sum("libreoffice-gnome" in c for c in calls) + sum("libreoffice-gtk3" in c for c in calls) == 1
    assert any(office in c for c in calls)
print("OK")
