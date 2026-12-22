#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit checks (no display, no root, no apt) for what Ciorba Store shows in a Bors and in a Polonic session:
the apt "alt" of a Flatpak entry, apt-first ordering, the curated shelf, collections and the real catalog.

    /usr/bin/python3.12 tests/store-session-test.py
"""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import types

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(HERE, "..", "overlay", "usr", "share", "ciorba-store", "catalog.json")
os.environ["CIORBA_STORE_CACHE"] = tempfile.mkdtemp(prefix="ciorba-store-test-")
os.environ["CIORBA_LIB_DIR"] = os.path.join(HERE, "..", "overlay", "usr", "lib", "ciorba")

loader = importlib.machinery.SourceFileLoader("ciorba_store", os.path.join(HERE, "..", "overlay", "usr", "bin",
                                                                           "ciorba-store"))
cs = importlib.util.module_from_spec(importlib.util.spec_from_loader("ciorba_store", loader))
loader.exec_module(cs)

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


# ---- which session ----
for desktop_session, current, want in (("bors", "Bors:GNOME", False), ("polonic", "XFCE", True),
                                       ("", "XFCE", True), ("plasma", "KDE", False)):
    os.environ["DESKTOP_SESSION"], os.environ["XDG_CURRENT_DESKTOP"] = desktop_session, current
    check(f"session {desktop_session!r}/{current!r}: polonic={want}", cs.on_polonic() is want)

# ---- the "no apt lists" banner ----
check("banner: not on the front page", not cs.apt_banner_wanted(True, "explore", False))
check("banner: in a category with apt apps", cs.apt_banner_wanted(True, "explore", True))
check("banner: on search and updates", cs.apt_banner_wanted(True, "search", False)
      and cs.apt_banner_wanted(True, "updates", False))
check("banner: not on the installed page", not cs.apt_banner_wanted(True, "installed", True))
check("banner: never once the lists are there",
      not any(cs.apt_banner_wanted(False, p, True) for p in ("explore", "search", "updates", "installed")))

# ---- apt-cache policy ----
POLICY = """kdenlive:
  Installed: (none)
  Candidate: 4:23.08.5-0ubuntu4
  Version table:
     4:23.08.5-0ubuntu4 500
lutris:
  Installed: (none)
  Candidate: (none)
"""
check("policy: only packages with a candidate", cs.parse_apt_policy(POLICY) == {"kdenlive"})
check("policy: empty output", cs.parse_apt_policy("") == set())

# ---- the real catalog ----
with open(CATALOG, encoding="utf-8") as f:
    raw = json.load(f)
alts = {a["id"]: a["alt"] for a in raw["apps"] if "alt" in a}
check("catalog: alt entries are on Flatpak apps, apt, with their own (Romanian) summary",
      alts and all(a["source"] == "flatpak" and cs.apt_alt(a) and a["alt"].get("summary") != a["summary"]
                   for a in raw["apps"] if "alt" in a))
# in noble these .debs only install a snap
check("catalog: no alt points at a snap package",
      not {a["ref"] for a in alts.values()} & {"firefox", "thunderbird", "chromium-browser"})

asked = []


def all_available(names):
    asked.append(list(names))
    return set(names)


def by_id(apps):
    return {a["id"]: a for a in apps}


cs.machine_arch = lambda: "x86_64"
_c, bors = cs.load_catalog(CATALOG, polonic=False, candidates=all_available)
_c, polonic = cs.load_catalog(CATALOG, polonic=True, candidates=all_available)
_c, no_lists = cs.load_catalog(CATALOG, polonic=True, candidates=lambda names: set())
b, p = by_id(bors), by_id(polonic)
check("bors: catalog unchanged (no alt swapped, apt-cache not asked)",
      b["kdenlive"]["source"] == "flatpak" and b["kdenlive"]["ref"] == "org.kde.kdenlive" and len(asked) == 1)
check("bors: the Polonic-only backup app is hidden", "deja-dup" not in b)
check("polonic: backup app is offered", p["deja-dup"]["source"] == "apt" and p["deja-dup"]["name"] == "Murături")
check("polonic: asks apt about the alt packages only", sorted(asked[0]) == sorted(a["ref"] for a in alts.values()))
check("polonic: alt used", all(p[i]["source"] == "apt" and p[i]["ref"] == alts[i]["ref"]
                               and p[i]["summary"] == alts[i]["summary"] for i in alts))
check("polonic: without a candidate the Flatpak stays",
      by_id(no_lists)["kdenlive"]["ref"] == "org.kde.kdenlive")
check("polonic: alt app installs through apt", cs.install_job(p["kdenlive"]) == ["apt-install", "kdenlive"])

# ---- ordering ----
curated, listed = cs.curated_shelf(bors, None, False)
check("bors: nothing listed on Toate, all curated kept as offline fallback", not listed and len(curated) == len(bors))
curated, listed = cs.curated_shelf(polonic, None, True)
check("polonic: Toate lists the apt apps only", listed and all(a["source"] == "apt" for a in listed)
      and len(listed) == sum(a["source"] == "apt" for a in polonic))


def sources(apps):
    return [a["source"] for a in apps]


media = cs.curated_shelf(polonic, "media", True)[1]
check("polonic: category lists apt first",
      sources(media) == sorted(sources(media), key=lambda s: s != "apt") and "flatpak" in sources(media))
names = [a["name"].lower() for a in cs.curated_shelf(bors, "media", False)[1]]
check("bors: category stays sorted by name", names == sorted(names))

for col in raw["collections"]:
    in_bors = {a["id"] for a in cs.resolve_collection(bors, col, False)}
    out = cs.resolve_collection(polonic, col, True)
    check(f"collection {col['id']}: nothing lost on Polonic", in_bors == {a["id"] for a in out})
    check(f"collection {col['id']}: apt first on Polonic",
          sources(out) == sorted(sources(out), key=lambda s: s != "apt"))

# ---- the shared runtime line ----
for code, out, want in ((0, "", False), (0, "org.gnome.Platform\n", True), (1, "", True)):
    cs.subprocess = types.SimpleNamespace(run=lambda *a, **k: subprocess.CompletedProcess(a, code, out, ""),
                                          SubprocessError=subprocess.SubprocessError)
    check(f"runtime installed: rc={code} out={out!r} -> {want}", cs.flatpak_has_runtime() is want)
cs.subprocess = subprocess

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
