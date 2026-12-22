#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""langpatch.py merges our Romanian strings into a .mo without touching existing ones.
Everything runs in a temp dir (CIORBA_LOCALE_ROOT / CIORBA_TRANSLATIONS_DIR), nothing system-wide changes.
Catalog used as the base: $CIORBA_TEST_MO, else the installed langpack, else a synthetic one.
Run:  /usr/bin/python3.12 -I tests/langpatch-test.py
"""
import glob
import gettext
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "overlay/usr/lib/ciorba/langpatch.py")
TRANS = os.path.join(ROOT, "overlay/usr/share/ciorba/translations")
sys.path.insert(0, os.path.dirname(TOOL))
import langpatch  # noqa: E402

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)
        print("FAIL:", msg)


def run(root, trans):
    env = dict(os.environ, CIORBA_LOCALE_ROOT=root, CIORBA_TRANSLATIONS_DIR=trans)
    return subprocess.run([sys.executable, "-I", TOOL], env=env, capture_output=True, text=True)


def load(path):
    with open(path, "rb") as f:
        return gettext.GNUTranslations(f)


def snapshot(root):
    out = {}
    for p in glob.glob(os.path.join(root, "**", "*"), recursive=True):
        if os.path.isfile(p):
            with open(p, "rb") as f:
                out[p] = f.read()
    return out


# ---- the shipped JSON files ---------------------------------------------------------
files = sorted(glob.glob(os.path.join(TRANS, "*", "*.json")))
check(files, "no translation files shipped")
for p in files:
    raw = open(p, encoding="utf-8").read()
    for bad in "şţŞŢ":
        check(bad not in raw, "%s contains cedilla letter %r" % (p, bad))
    data = json.loads(raw)
    check(isinstance(data, dict) and data, "%s is not a non-empty object" % p)
    for k, v in data.items():
        if k == "":  # optional .mo header, only used when a catalog is created from scratch
            check(isinstance(v, str) and "charset=UTF-8" in v, "%s: bad header entry" % p)
            continue
        forms = v if isinstance(v, list) else [v]
        check(all(isinstance(f, str) and f.strip() != "" for f in forms), "%s: empty translation for %r" % (p, k))
        if isinstance(v, list):
            check("\0" in k and len(forms) == 3, "%s: plural entry needs a \\0 key and 3 forms: %r" % (p, k))
        for i, f in enumerate(forms):
            kk = k.split("\0")[0 if i == 0 else -1]  # the first form answers the singular, the others the plural
            check(kk.count("_") == f.count("_"), "%s: mnemonic underscores differ: %r -> %r" % (p, k, f))
            check(kk.count("%s") == f.count("%s") and kk.count("%d") == f.count("%d"), "%s: placeholders differ: %r" % (p, k))
            check(kk.count("{0}") == f.count("{0}"), "%s: {0} differs: %r" % (p, k))
            if kk.endswith(";"):  # desktop-file keyword lists
                check(kk.count(";") == f.count(";") and f.endswith(";"), "%s: ';' count differs (keywords): %r" % (p, k))

for dom in ("xfce4-whiskermenu-plugin", "xfce4-pulseaudio-plugin", "xfce4-screensaver", "xfce4-taskmanager", "pavucontrol",
            "xfce4-clipman-plugin", "lightdm-gtk-greeter", "thunar"):  # the gettext domains of the Polonic packages
    check(os.path.join(TRANS, "ro", dom + ".json") in files, "no translation file for " + dom)
whisker = json.load(open(os.path.join(TRANS, "ro", "xfce4-whiskermenu-plugin.json"), encoding="utf-8"))
check({"Search the Web", "Search for Files"} <= set(whisker), "the whisker menu search actions are not translated")
for p in files:
    for v in json.load(open(p, encoding="utf-8")).values():
        for f in v if isinstance(v, list) else [v]:
            check("xfce" not in f.lower(), "%s shows XFCE to the user: %r" % (p, f))

# ---- a synthetic base catalog (always run) ------------------------------------------
tmp = tempfile.mkdtemp(prefix="langpatch-test-")
try:
    root = os.path.join(tmp, "root")
    cat_dir = os.path.join(root, "locale-langpack", "ro", "LC_MESSAGES")
    os.makedirs(cat_dir)
    trans = os.path.join(tmp, "trans", "ro")
    os.makedirs(trans)
    base = {
        b"": b"Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=3; plural=(n==1 ? 0 : (n==0 || (n%100 > 0 && n%100 < 20)) ? 1 : 2);\n",
        b"Already": "Deja tradus".encode(),
        b"%d file\0%d files": "%d fișier\0%d fișiere\0%d de fișiere".encode(),
        b"ctx\x04Open": "Deschide".encode(),
    }
    mo = os.path.join(cat_dir, "demo.mo")
    with open(mo, "wb") as f:
        f.write(langpatch.build_mo(base))
    os.chmod(mo, 0o644)
    with open(os.path.join(trans, "demo.json"), "w", encoding="utf-8") as f:
        json.dump({"Already": "ALTCEVA", "New": "Nou", "ctx\x04Open": "ALTCEVA", "ctx\x04Close": "Închide",
                   "%d file": "NU", "Empty": ""}, f, ensure_ascii=False)
    r = run(root, os.path.join(tmp, "trans"))
    check(r.returncode == 0, "tool failed: " + r.stderr)
    t = load(mo)
    check(t.gettext("Already") == "Deja tradus", "existing translation was overwritten")
    check(t.gettext("New") == "Nou", "new key missing")
    check(t.pgettext("ctx", "Close") == "Închide", "context key missing")
    check(t.pgettext("ctx", "Open") == "Deschide", "existing context entry overwritten")
    check(t.ngettext("%d file", "%d files", 1) == "%d fișier", "plural 1 broke")
    check(t.ngettext("%d file", "%d files", 2) == "%d fișiere", "plural 2 broke")
    check(t.ngettext("%d file", "%d files", 25) == "%d de fișiere", "plural 3 broke")
    check(t.gettext("Empty") == "Empty", "empty translation must not be added")
    check(t.info().get("plural-forms", "").startswith("nplurals=3"), "header lost")
    snap = snapshot(root)
    run(root, os.path.join(tmp, "trans"))
    check(snapshot(root) == snap, "second run changed files (not idempotent)")
    check(not [p for p in snap if os.path.basename(p).startswith(".langpatch-")], "temp file left behind")

    # no catalog yet -> created under locale-langpack
    with open(os.path.join(trans, "fresh.json"), "w", encoding="utf-8") as f:
        json.dump({"Hello": "Salut"}, f)
    run(root, os.path.join(tmp, "trans"))
    fresh = os.path.join(root, "locale-langpack", "ro", "LC_MESSAGES", "fresh.mo")
    check(os.path.isfile(fresh) and load(fresh).gettext("Hello") == "Salut", "missing catalog was not created")

    # catalog only in /usr/share/locale -> that one is patched
    other = os.path.join(root, "locale", "ro", "LC_MESSAGES")
    os.makedirs(other)
    with open(os.path.join(other, "plain.mo"), "wb") as f:
        f.write(langpatch.build_mo({b"": b"Content-Type: text/plain; charset=UTF-8\n", b"A": b"B"}))
    with open(os.path.join(trans, "plain.json"), "w", encoding="utf-8") as f:
        json.dump({"X": "Y"}, f)
    run(root, os.path.join(tmp, "trans"))
    check(load(os.path.join(other, "plain.mo")).gettext("X") == "Y", "locale/ catalog not patched")
    check(not os.path.exists(os.path.join(root, "locale-langpack", "ro", "LC_MESSAGES", "plain.mo")),
          "created a duplicate in locale-langpack")

    # plural entry + header for a catalog created from scratch
    with open(os.path.join(trans, "plur.json"), "w", encoding="utf-8") as f:
        json.dump({"": "Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=3; plural=(n==1 ? 0 : (n==0 || (n%100 > 0 && n%100 < 20)) ? 1 : 2);\n",
                   "%d tab\0%d tabs": ["%d filă", "%d file", "%d de file"]}, f, ensure_ascii=False)
    run(root, os.path.join(tmp, "trans"))
    tp = load(os.path.join(root, "locale-langpack", "ro", "LC_MESSAGES", "plur.mo"))
    check([tp.ngettext("%d tab", "%d tabs", n) for n in (1, 5, 20)] == ["%d filă", "%d file", "%d de file"], "created plural entry broken")

    # a broken JSON must not stop the others and must report failure
    with open(os.path.join(trans, "broken.json"), "w") as f:
        f.write("{")
    r = run(root, os.path.join(tmp, "trans"))
    check(r.returncode == 1 and "broken.json" in r.stderr, "broken json not reported")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---- the real catalogs, when available ----------------------------------------------
candidates = [os.environ.get("CIORBA_TEST_MO", ""), "/usr/share/locale-langpack/ro/LC_MESSAGES/gnome-control-center-2.0.mo",
              "/tmp/claude-0/s/495442242934/scratchpad/gcc/lp/usr/share/locale-langpack/ro/LC_MESSAGES/gnome-control-center-2.0.mo"]
real = next((c for c in candidates if c and os.path.isfile(c)), None)
if real:
    tmp = tempfile.mkdtemp(prefix="langpatch-test-")
    try:
        root = os.path.join(tmp, "root")
        d = os.path.join(root, "locale-langpack", "ro", "LC_MESSAGES")
        os.makedirs(d)
        target = os.path.join(d, "gnome-control-center-2.0.mo")
        shutil.copy(real, target)
        before = load(target)
        orig_entries = langpatch.parse_mo(open(target, "rb").read())
        r = run(root, TRANS)
        check(r.returncode == 0, "tool failed on the real catalog: " + r.stderr)
        after = load(target)
        ours = json.load(open(os.path.join(TRANS, "ro", "gnome-control-center-2.0.json"), encoding="utf-8"))
        untranslated = 0
        for k, v in ours.items():
            got = after._catalog.get(k)
            was = before._catalog.get(k)
            if was:  # already translated upstream: must be untouched
                check(got == was, "upstream translation changed for %r" % k)
            else:
                untranslated += 1
                check(got == v, "key not resolved to ours: %r" % k)
        check(untranslated > 0, "none of our keys were missing in the real catalog (stale test input?)")
        new_entries = langpatch.parse_mo(open(target, "rb").read())
        for k, v in orig_entries.items():
            if v.replace(b"\0", b""):
                check(new_entries.get(k) == v, "entry changed: %r" % k[:40])
        check(after.gettext("Ubuntu Desktop") != "Ubuntu Desktop" or "Ubuntu Desktop" in before._catalog, "panel name not translated")
        snap = snapshot(root)
        run(root, TRANS)
        check(snapshot(root) == snap, "real catalog: second run changed files")
        print("real catalog checked (%d of our keys were untranslated): %s" % (untranslated, real))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
else:
    print("note: no real gnome-control-center .mo found, only the synthetic checks ran")

if fails:
    print("%d check(s) failed" % len(fails))
    sys.exit(1)
print("langpatch test: OK")
