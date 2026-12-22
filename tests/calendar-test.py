#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
"""ciorba_calendar.py against calendar-logic.js day by day, and Ciorba zilei's recipe choice."""
import json
import runpy
import subprocess
import sys
import types
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "overlay/usr/lib/ciorba"))

import ciorba_calendar as cal  # noqa: E402

LOGIC = ROOT / "overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/calendar-logic.js"

for sunday in (date(2024, 5, 5), date(2025, 4, 20), date(2026, 4, 12), date(2027, 5, 2)):
    assert cal.easter(sunday.year) == sunday, sunday

script = f"""
import {{fasting, easterDay, dayNumber}} from {json.dumps(LOGIC.as_uri())};
const days = [], easters = [];
for (let n = dayNumber(2024, 1, 1); n <= dayNumber(2035, 12, 31); n++) {{
    const d = new Date(n * 86400000);
    const r = fasting(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate());
    days.push([d.toISOString().slice(0, 10), r.kind, r.reason]);
}}
for (let y = 1900; y <= 2099; y++)
    easters.push(new Date(easterDay(y) * 86400000).toISOString().slice(0, 10));
console.log(JSON.stringify({{days, easters}}));
"""
js = json.loads(subprocess.run(["node", "--input-type=module", "-e", script],
                               check=True, capture_output=True, text=True).stdout)
assert js["easters"] == [cal.easter(year).isoformat() for year in range(1900, 2100)]
expected_days = (date(2035, 12, 31) - date(2024, 1, 1)).days + 1
assert len(js["days"]) == expected_days
for iso, kind, reason in js["days"]:
    assert cal.fasting(date.fromisoformat(iso)) == (kind, reason), iso

# Load Ciorba zilei without GTK: only its recipes and pick() are used.
gi = types.ModuleType("gi")
gi.require_version = lambda *_args: None
repository = types.ModuleType("gi.repository")
repository.Adw = repository.Gtk = object()
with mock.patch.dict(sys.modules, {"gi": gi, "gi.repository": repository}):
    app = runpy.run_path(str(ROOT / "overlay/usr/bin/ciorba-zilei"))

recipes, pick = app["RECIPES"], app["pick"]
assert {recipe[3] for recipe in recipes} == {"post", "lactate", "carne"}
animal = ("carne", " pui", " ou,", "ouă", "gălbenuș", "smântână", "lapte", "brânză", "unt ")
for title, ingredients, method, diet in recipes:
    if diet == "post":
        assert not any(word in f" {ingredients} {method}" for word in animal), title
    assert "ş" not in title + ingredients + method and "ţ" not in title + ingredients + method

seen = set()
day = date(2026, 1, 1)
while day.year < 2028:
    recipe, note = pick(day)
    kind = cal.fasting(day)[0]
    assert recipe[3] in app["ALLOWED"][kind], day
    assert bool(note) == (kind != "none"), day
    assert pick(day) == (recipe, note)
    seen.add((kind, recipe[0]))
    day += timedelta(days=1)
# Every recipe that fits a kind of day does turn up on one.
for kind in ("post", "none"):
    assert {title for k, title in seen if k == kind} == \
        {r[0] for r in recipes if r[3] in app["ALLOWED"][kind]}, kind

print(f"calendar-test: {expected_days} days match the JS; recipe picks OK")
