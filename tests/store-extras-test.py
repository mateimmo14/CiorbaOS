#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit checks (no display, no root, nothing is installed) for two Ciorba Store features:

* per-user Flatpaks: parsing `flatpak list ... installation`, the jobs that remove/update them as the user
  (no pkexec) while system-wide ones keep going through the root helper;
* Romanian extras: the catalog's optional "extras" list expanded into one apt-install job, and the helper's
  validation / skipping of extras that do not exist.

    /usr/bin/python3.12 tests/store-extras-test.py
"""
import importlib.machinery
import importlib.util
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["CIORBA_STORE_CACHE"] = tempfile.mkdtemp(prefix="ciorba-store-test-")


def load(name, rel):
    loader = importlib.machinery.SourceFileLoader(name, os.path.join(HERE, "..", *rel))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


cs = load("ciorba_store", ("overlay", "usr", "bin", "ciorba-store"))
helper = load("store_helper", ("overlay", "usr", "lib", "ciorba", "store-helper"))

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


# ---- flatpak list parsing (scope detection) ----
LISTING = ("org.mozilla.firefox\tFirefox\tFast browser\tsystem\n"
           "org.gimp.GIMP\tGIMP\tImage editor\tuser\n"
           "org.videolan.VLC\tVLC\tPlayer\tuser\n"
           "org.videolan.VLC\tVLC\tPlayer\tsystem\n"
           "org.foo.Odd\tOdd\t\textra\n"
           "org.foo.NoCols\n"
           "\n"
           "not an id\tX\tY\tuser\n")
info = cs.parse_flatpak_list(LISTING)
check("scope: system app", info["org.mozilla.firefox"][2] == frozenset({"system"}))
check("scope: user app", info["org.gimp.GIMP"][2] == frozenset({"user"}))
check("scope: installed twice -> both scopes", info["org.videolan.VLC"][2] == frozenset({"user", "system"}))
check("scope: other named installation counts as system", info["org.foo.Odd"][2] == frozenset({"system"}))
check("scope: missing column defaults to system", info["org.foo.NoCols"][2] == frozenset({"system"})
      and info["org.foo.NoCols"][0] == "org.foo.NoCols")
check("scope: junk lines skipped", "not an id" not in info and len(info) == 5)
check("scope: name and summary kept", info["org.gimp.GIMP"][:2] == ("GIMP", "Image editor"))

# ---- jobs ----
gimp = {"source": "flatpak", "ref": "org.gimp.GIMP", "name": "GIMP"}
check("remove: user flatpak -> user job only", cs.remove_jobs(gimp, frozenset({"user"})) == [["user-flatpak-remove", "org.gimp.GIMP"]])
check("remove: system flatpak -> helper job only", cs.remove_jobs(gimp, frozenset({"system"})) == [["flatpak-remove", "org.gimp.GIMP"]])
check("remove: both scopes -> both, user first",
      cs.remove_jobs(gimp, frozenset({"user", "system"})) == [["user-flatpak-remove", "org.gimp.GIMP"], ["flatpak-remove", "org.gimp.GIMP"]])
check("remove: unknown scope -> helper (old behaviour)", cs.remove_jobs(gimp, frozenset()) == [["flatpak-remove", "org.gimp.GIMP"]])
check("remove: apt app is a single apt-remove, no extras",
      cs.remove_jobs({"source": "apt", "ref": "libreoffice", "extras": ["libreoffice-l10n-ro"]}) == [["apt-remove", "libreoffice"]])
check("update: only user apps -> no root helper", cs.flatpak_update_jobs([frozenset({"user"})]) == [["user-flatpak-update"]])
check("update: only system apps -> helper only", cs.flatpak_update_jobs([frozenset({"system"})]) == [["flatpak-update"]])
check("update: mixed", cs.flatpak_update_jobs([frozenset({"user"}), frozenset({"system"})]) == [["flatpak-update"], ["user-flatpak-update"]])
check("update: nothing installed -> no jobs", cs.flatpak_update_jobs([]) == [])

argv = cs.job_argv(["user-flatpak-remove", "org.gimp.GIMP"], helper="/h", no_pkexec=False)
check("argv: user job runs as the user (no pkexec, --user)", argv == ["flatpak", "uninstall", "--user", "-y", "--noninteractive", "org.gimp.GIMP"]
      and "pkexec" not in argv)
check("argv: user update", cs.job_argv(["user-flatpak-update"], helper="/h", no_pkexec=False)
      == ["flatpak", "update", "--user", "-y", "--noninteractive"])
check("argv: helper job goes through pkexec", cs.job_argv(["flatpak-remove", "x.y"], helper="/h", no_pkexec=False) == ["pkexec", "/h", "flatpak-remove", "x.y"])
check("argv: test mode skips pkexec", cs.job_argv(["apt-update"], helper="/h", no_pkexec=True) == ["/h", "apt-update"])
for bad in ("--installation=evil", "a b", "x;y", ""):
    try:
        cs.job_argv(["user-flatpak-remove", bad], helper="/h", no_pkexec=False)
        check(f"argv: refuses user job id {bad!r}", False)
    except ValueError:
        check(f"argv: refuses user job id {bad!r}", True)

# ---- extras ----
catalog = json.load(open(os.path.join(HERE, "..", "overlay", "usr", "share", "ciorba-store", "catalog.json"), encoding="utf-8"))
lo = next(a for a in catalog["apps"] if a["id"] == "libreoffice")
check("catalog: LibreOffice carries the Romanian pack", "libreoffice-l10n-ro" in cs.app_extras(lo))
check("install: LibreOffice = one job, app first, then extras", cs.install_job(lo)[:2] == ["apt-install", "libreoffice"]
      and "libreoffice-l10n-ro" in cs.install_job(lo))
check("install: app without extras", cs.install_job({"source": "apt", "ref": "gimp"}) == ["apt-install", "gimp"])
check("install: flatpak never gets extras", cs.install_job({"source": "flatpak", "ref": "org.libreoffice.LibreOffice", "extras": ["x"]})
      == ["flatpak-install", "org.libreoffice.LibreOffice"])
check("extras: invalid names / itself / duplicates dropped",
      cs.app_extras({"source": "apt", "ref": "a", "extras": ["a", "b", "b", "-evil", "C", "d-", "e;f", 5, "ok-pkg"]}) == ["b", "ok-pkg"])
check("extras: capped at 8", len(cs.app_extras({"source": "apt", "ref": "a", "extras": [f"p{i}" for i in range(20)]})) == 8)
for a in catalog["apps"]:
    if a.get("extras") is not None:
        check(f"catalog: extras of {a['id']} are apt-only and valid", a["source"] == "apt" and cs.app_extras(a) == a["extras"])

# ---- the root helper (never really runs apt: run/has_candidate are replaced) ----
os.geteuid = lambda: 0  # the helper refuses to run unless root
calls = []
helper.run = lambda cmd: calls.append(cmd) or 0
helper.lists_empty = lambda: False
EXISTING = {"libreoffice", "libreoffice-l10n-ro"}
helper.has_candidate = lambda p: p in EXISTING


def helper_main(argv):
    calls.clear()
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = helper.main(argv)
    return rc, buf.getvalue()


rc, out = helper_main(["apt-install", "libreoffice", "libreoffice-l10n-ro", "libreoffice-help-ro"])
check("helper: existing extra installed in the same transaction, missing one skipped",
      rc == 0 and calls and calls[-1][-2:] == ["libreoffice", "libreoffice-l10n-ro"] and "libreoffice-help-ro" not in calls[-1])
check("helper: says which extra was skipped", "libreoffice-help-ro" in out)
rc, _ = helper_main(["apt-install", "libreoffice"])
check("helper: plain apt-install unchanged", rc == 0 and calls[-1][-1] == "libreoffice")
rc, _ = helper_main(["apt-install", "libreoffice", "-evil"])
check("helper: option-looking extra refused, nothing run", rc == 2 and not calls)
rc, _ = helper_main(["apt-install", "libreoffice", "foo-"])
check("helper: extra ending in '-' refused", rc == 2 and not calls)
rc, _ = helper_main(["apt-install", "libreoffice"] + [f"p{i}" for i in range(9)])
check("helper: more than 8 extras refused", rc == 2 and not calls)
rc, _ = helper_main(["apt-install"])
check("helper: apt-install needs a package", rc == 2 and not calls)
rc, _ = helper_main(["apt-remove", "libreoffice", "libreoffice-l10n-ro"])
check("helper: apt-remove still takes exactly one argument", rc == 2 and not calls)
rc, _ = helper_main(["flatpak-remove", "a.b.C", "d.e.F"])
check("helper: flatpak-remove still takes exactly one argument", rc == 2 and not calls)

print("\nFAILED" if fails else "\nall good")
sys.exit(1 if fails else 0)
