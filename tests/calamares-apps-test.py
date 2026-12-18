#!/usr/bin/env python3
"""Checks the installer's app choices: ids in the chooser files match ciorbaapps.conf, every apt
package exists (needs apt lists, e.g. on Ubuntu 24.04), and the job logic works against a fake
libcalamares (no real install, no root).

  /usr/bin/python3.12 tests/calamares-apps-test.py
"""
import importlib.util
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
    return [c for c in calls if "install" in c], os.path.exists(marker)


inst, marker = scenario("minim", "minim", "", True)
assert not inst and not marker, "minim must not install anything"
inst, marker = scenario("complet", "complet", "vlc,gimp", True)
pk = inst[0]
assert "vlc" in pk and "supertuxkart" in pk and "libreoffice-writer" in pk and pk.count("gimp") == 1, pk
assert "--no-install-recommends" in pk and "DEBIAN_FRONTEND=noninteractive" in pk and not marker
inst, marker = scenario("offline", "birou", "", False)
assert not inst and marker, "offline: skip and leave a note"
inst, marker = scenario("failing apt", "creativ", "", True, fail_rc=100)
assert len(inst) > 1 and marker, "bulk failure must fall back to one-by-one and leave a note"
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
print("OK")
