#!/usr/bin/python3.12
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit checks for the pure parts of Ciorba Store's Flathub support (no network, no display):
architecture filter, API response parsing, id validation, cache expiry, icon loader de-duplication,
Romanian number/plural helpers.

    /usr/bin/python3.12 tests/store-flathub-test.py
"""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mkdtemp(prefix="ciorba-store-test-")
os.environ["CIORBA_STORE_CACHE"] = tmp

path = os.path.join(HERE, "..", "overlay", "usr", "bin", "ciorba-store")
loader = importlib.machinery.SourceFileLoader("ciorba_store", path)
spec = importlib.util.spec_from_loader("ciorba_store", loader)
cs = importlib.util.module_from_spec(spec)
loader.exec_module(cs)

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


HIT = {"name": "Firefox", "summary": "Fast", "app_id": "org.mozilla.firefox", "id": "org_mozilla_firefox",
       "type": "desktop-application", "icon": "https://dl.flathub.org/media/icons/128x128/org.mozilla.firefox.png",
       "project_license": "MPL-2.0", "is_free_license": True, "developer_name": "Mozilla",
       "verification_verified": True, "arches": ["x86_64", "aarch64"], "installs_last_month": 204032,
       "description": "x" * 1000}

# ---- id validation ----
for good in ("org.mozilla.firefox", "io.github.Foo-Bar.baz_2", "_x.y"):
    check(f"valid id {good}", cs.valid_app_id(good))
for bad in ("", "-rf", "a b", "a;b", "a/b", "../x", "x\nrm", None, 5, "a" * 300, "$(id)", ".hidden"):
    check(f"invalid id {bad!r}", not cs.valid_app_id(bad))

# ---- parsing ----
a = cs.parse_hit(HIT)
check("parse: real id used, not the underscore one", a["ref"] == "org.mozilla.firefox" and a["id"] == "flatpak:org.mozilla.firefox")
check("parse: fields", a["name"] == "Firefox" and a["license"] == "MPL-2.0" and a["verified"] and a["installs"] == 204032
      and a["developer"] == "Mozilla" and a["source"] == "flatpak" and a["free"] is True)
check("parse: long description is dropped", "description" not in a)
check("parse: bad icon url ignored", cs.parse_hit(dict(HIT, icon="javascript:alert(1)"))["icon_url"] is None)
check("parse: no app_id, underscore id only -> rejected", cs.parse_hit({"name": "X", "id": "org_x_y"}) is None)
check("parse: appstream style (id with dots)", cs.parse_hit({"name": "X", "id": "org.x.Y", "type": "desktop"})["ref"] == "org.x.Y")
check("parse: runtime/addon types rejected", cs.parse_hit(dict(HIT, type="runtime")) is None)
check("parse: evil id rejected", cs.parse_hit(dict(HIT, app_id="x;rm -rf /")) is None)
check("parse: not a dict", cs.parse_hit("nope") is None)

lst = cs.parse_listing({"hits": [HIT, {"app_id": "bad id"}, dict(HIT, app_id="a.b.C")], "page": 2, "totalPages": 35, "totalHits": 3431})
check("listing: skips bad hits, keeps paging info", len(lst["apps"]) == 2 and lst["page"] == 2 and lst["pages"] == 35 and lst["total"] == 3431)
try:
    cs.parse_listing({"error": "x"})
    check("listing: garbage raises", False)
except cs.FlathubError:
    check("listing: garbage raises", True)

# ---- arch filter ----
apps = [cs.parse_hit(dict(HIT, app_id="a.x86", arches=["x86_64"])), cs.parse_hit(dict(HIT, app_id="a.arm", arches=["aarch64"])),
        cs.parse_hit(dict(HIT, app_id="a.both")), cs.parse_hit(dict(HIT, app_id="a.unknown", arches=None))]
check("arch x86_64", [x["ref"] for x in cs.filter_arch(apps, "x86_64")] == ["a.x86", "a.both", "a.unknown"])
check("arch aarch64", [x["ref"] for x in cs.filter_arch(apps, "aarch64")] == ["a.arm", "a.both", "a.unknown"])
check("machine_arch maps amd64/arm64 names", cs.machine_arch() in ("x86_64", "aarch64", "riscv64", "ppc64le", "s390x"))

# ---- cache expiry ----
cs.cache_write("k1", {"v": 1}, now=1000)
check("cache fresh", cs.cache_read("k1", ttl=3600, now=1000 + 3599) == {"v": 1})
check("cache expired", cs.cache_read("k1", ttl=3600, now=1000 + 3601) is None)
check("cache stale allowed", cs.cache_read("k1", ttl=3600, allow_stale=True, now=10 ** 9) == {"v": 1})
check("cache miss", cs.cache_read("nope") is None)
with open(cs._cache_file("k2"), "w") as f:
    f.write("{not json")
check("cache corrupt file ignored", cs.cache_read("k2", allow_stale=True) is None)

calls = []


def fake_http(url, body=None, timeout=15):
    calls.append((url, body))
    return {"hits": [HIT, dict(HIT, app_id="a.arm", arches=["aarch64"])], "page": 1, "totalPages": 3, "totalHits": 5}


r = cs.flathub_listing("popular", 1, arch="x86_64", http=fake_http)
check("listing via fake http, arch filtered", [x["ref"] for x in r["apps"]] == ["org.mozilla.firefox"] and r["pages"] == 3)
r = cs.flathub_listing("popular", 1, arch="aarch64", http=fake_http)
check("second call served from cache (no 2nd request), other arch still filtered right",
      len(calls) == 1 and [x["ref"] for x in r["apps"]] == ["org.mozilla.firefox", "a.arm"])
r = cs.flathub_search("Video Editor", 1, http=fake_http)
check("search posts the documented body", calls[-1][1] == {"query": "Video Editor", "hits_per_page": cs.PAGE_SIZE, "page": 1}
      and calls[-1][0].endswith("/search"))


def broken_http(url, body=None, timeout=15):
    raise cs.FlathubError("offline")


check("offline with stale cache still answers", cs.flathub_listing("popular", 1, arch="x86_64", http=broken_http)["apps"])
try:
    cs.flathub_listing("category/game", 1, http=broken_http)
    check("offline without cache raises", False)
except cs.FlathubError:
    check("offline without cache raises", True)
try:
    cs.flathub_app_info("bad id;")
    check("app_info validates id", False)
except cs.FlathubError:
    check("app_info validates id", True)

# ---- icon loader: dedupe, bounded pool, drop dead requests, failure memory ----
downloads, gate = [], threading.Event()


def fake_download(url, path):
    downloads.append(url)
    gate.wait(5)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"\x89PNG....")
    return True


got = []
il = cs.IconLoader(workers=2, download=fake_download, post=lambda fn, *a: fn(*a))
app = {"ref": "org.example.Icon", "name": "Icon"}
il.request(app, lambda: True, lambda p: got.append(("a", p)))
il.request(app, lambda: True, lambda p: got.append(("b", p)))
il.request(app, lambda: False, lambda p: got.append(("dead", p)))
gate.set()
il.pool.shutdown(wait=True)
check("icon: three requests, one download", len(downloads) == 1)
check("icon: both live waiters called with the file, dead one not",
      sorted(g[0] for g in got) == ["a", "b"] and all(g[1] == cs.icon_path("org.example.Icon") for g in got))
cached = []
il2 = cs.IconLoader(workers=1, download=fake_download, post=lambda fn, *a: fn(*a))
il2.request(app, lambda: True, cached.append)
check("icon: second time comes from disk, synchronously", cached == [cs.icon_path("org.example.Icon")] and len(downloads) == 1)

dl2 = []
il3 = cs.IconLoader(workers=1, download=lambda u, p: (dl2.append(u), False)[1], post=lambda fn, *a: fn(*a))
res = []
il3.request({"ref": "org.example.Gone"}, lambda: False, res.append)
il3.pool.shutdown(wait=True)
check("icon: nobody waiting -> no download at all", dl2 == [] and res == [])
il4 = cs.IconLoader(workers=1, download=lambda u, p: (dl2.append(u), False)[1], post=lambda fn, *a: fn(*a))
il4.request({"ref": "org.example.Fail"}, lambda: True, res.append)
il4.pool.shutdown(wait=True)
il4.request({"ref": "org.example.Fail"}, lambda: True, res.append)
check("icon: failure reported once, then not retried for a while", res == [None] and len(dl2) == 1)
check("icon url: explicit one wins, else guessed from the id",
      cs.icon_url({"ref": "a.b", "icon_url": "https://x/y.png"}) == "https://x/y.png"
      and cs.icon_url({"ref": "a.b"}).endswith("/128x128/a.b.png"))
check("looks_like_image", cs.looks_like_image(b"\x89PNG") and cs.looks_like_image(b"\xff\xd8\xff\xe0") and not cs.looks_like_image(b"<htm"))
check("download refuses non-http urls", not cs.download_icon("file:///etc/passwd", os.path.join(tmp, "x.png")))

# ---- Romanian text helpers ----
check("fmt_num", cs.fmt_num(204032) == "204.032" and cs.fmt_num(5) == "5")
check("plural 1", cs.ro_count(1, "instalare", "instalări") == "1 instalare")
check("plural 2-19", cs.ro_count(2, "instalare", "instalări") == "2 instalări" and cs.ro_count(19, "instalare", "instalări") == "19 instalări")
check("plural 20+ takes 'de'", cs.ro_count(20, "instalare", "instalări") == "20 de instalări"
      and cs.ro_count(120, "instalare", "instalări") == "120 de instalări" and cs.ro_count(112, "instalare", "instalări") == "112 instalări")
check("plural 10619", cs.ro_count(10619, "instalare", "instalări") == "10.619 instalări")

print("\n%d failure(s)" % fails)
sys.exit(1 if fails else 0)
