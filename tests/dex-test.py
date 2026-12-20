#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit tests for ciorba_dex (offline glossary, dexonline.ro parser, cedilla fixer, AltGr table)."""

from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "overlay/usr/lib/ciorba"))

import ciorba_dex  # noqa: E402


# 1. Offline glossary sanity
assert len(ciorba_dex.OFFLINE_GLOSSARY) >= 24
for expected_word in (
    "ciorbă", "borș", "tarhon", "leuștean", "smântână", "burtă", "oală",
    "cămară", "gust", "mărar", "pătrunjel", "sfeclă", "lingură", "dor",
    "mândru", "a fierbe", "harnic", "cuminte", "poftă", "gospodar",
):
    assert expected_word in ciorba_dex.OFFLINE_GLOSSARY, f"missing {expected_word}"

for word, definition in ciorba_dex.OFFLINE_GLOSSARY.items():
    assert definition.strip(), f"empty definition for {word}"
    for bad in ("ş", "Ş", "ţ", "Ţ"):
        assert bad not in word and bad not in definition, f"cedilla in {word}"

# 2. Offline lookup: exact, case-insensitive, diacritic-insensitive, cedilla-tolerant, verbs, misses
exact = ciorba_dex.lookup_offline("ciorbă")
assert len(exact) == 1 and exact[0]["word"] == "ciorbă" and exact[0]["source"] == "local"
assert exact[0]["definition"] == ciorba_dex.OFFLINE_GLOSSARY["ciorbă"]

for query, target in (
    ("CIORBA", "ciorbă"),
    ("bors", "borș"),
    ("borş", "borș"),
    ("Leustean", "leuștean"),
    ("leuşt", "leuștean"),
    ("SMANTANA", "smântână"),
    ("patrunjel", "pătrunjel"),
    ("camara", "cămară"),
    ("sfecLa", "sfeclă"),
    ("pofta", "poftă"),
    ("fierbe", "a fierbe"),
    ("a fierbe", "a fierbe"),
    ("gosp", "gospodar"),
):
    hits = ciorba_dex.lookup_offline(query)
    assert hits, f"no offline hit for {query!r}"
    assert hits[0]["word"] == target, f"expected {target!r} for {query!r}, got {hits[0]!r}"
    assert all(set(item.keys()) == {"word", "definition", "source"} and item["source"] == "local" for item in hits)

assert ciorba_dex.lookup_offline("") == []
assert ciorba_dex.lookup_offline("   ") == []
assert ciorba_dex.lookup_offline("inexistent") == []

# 3. dexonline.ro JSON parser & HTML stripping
sample_json = """{
  "word": "ciorbă",
  "definitions": [
    {
      "id": 1,
      "sourceName": "DEX '09",
      "htmlRep": "<p><b>CIÓRBĂ,</b> <i>ciorbe,</i> <span class=\\"abbrev\\">s. f.</span> Supă acră &bdquo;românească&rdquo; &amp; caldă.<br/>Servită fierbinte.<script>alert(1)</script></p>",
      "internalRep": "fallback"
    },
    {
      "id": 2,
      "sourceName": "NODEX",
      "htmlRep": "",
      "internalRep": "<b>Preparat</b> din <i>legume</i> și verdețuri."
    },
    {
      "id": 3,
      "htmlRep": "   "
    }
  ]
}"""
parsed = ciorba_dex.parse_dexonline_json(sample_json)
assert len(parsed) == 2, parsed
assert parsed[0]["word"] == "ciorbă"
assert parsed[0]["source"] == "DEX '09"
assert "<" not in parsed[0]["definition"] and ">" not in parsed[0]["definition"]
assert "alert(1)" not in parsed[0]["definition"]
assert "CIÓRBĂ, ciorbe, s. f. Supă acră „românească” & caldă. Servită fierbinte." == parsed[0]["definition"]
assert parsed[1]["source"] == "NODEX"
assert parsed[1]["definition"] == "Preparat din legume și verdețuri."

# Dict payload and malformed inputs
assert ciorba_dex.parse_dexonline_json({"word": "dor", "definitions": [{"internalRep": "<span>Dorință</span>"}]}) == [
    {"word": "dor", "definition": "Dorință", "source": "dexonline.ro"}
]
for bad_payload in ("", "   ", "{broken", "[]", None, 42, {"definitions": None}, {"definitions": ["x", {}]}):
    assert ciorba_dex.parse_dexonline_json(bad_payload) == []

# 4. fix_cedillas & count formatting
fixed, count = ciorba_dex.fix_cedillas("Maşină Şi Ţară ţesută")
assert fixed == "Mașină Și Țară țesută" and count == 4

fixed_all, count_all = ciorba_dex.fix_cedillas("şŞţŢ")
assert fixed_all == "șȘțȚ" and count_all == 4

clean_text, zero_count = ciorba_dex.fix_cedillas("Ciorbă fierbinte cu știr și țelină")
assert clean_text == "Ciorbă fierbinte cu știr și țelină" and zero_count == 0
assert ciorba_dex.fix_cedillas("") == ("", 0)

assert ciorba_dex.format_cedilla_count(0) == "0 sedile înlocuite"
assert ciorba_dex.format_cedilla_count(1) == "1 sedilă înlocuită"
assert ciorba_dex.format_cedilla_count(5) == "5 sedile înlocuite"
assert ciorba_dex.format_cedilla_count(20) == "20 de sedile înlocuite"
assert ciorba_dex.format_cedilla_count(101) == "101 sedile înlocuite"

# 5. ALTGR_TABLE validation
assert isinstance(ciorba_dex.ALTGR_TABLE, tuple) and len(ciorba_dex.ALTGR_TABLE) >= 5
chars = {row[1] for row in ciorba_dex.ALTGR_TABLE}
for ch in ("ș", "ț", "ă", "â", "î"):
    assert ch in chars, f"missing {ch} in ALTGR_TABLE"
for row in ciorba_dex.ALTGR_TABLE:
    assert isinstance(row, tuple) and len(row) == 3
    combo, char, note = row
    assert combo and char and note
    for bad in ("ş", "Ş", "ţ", "Ţ"):
        assert bad not in note, f"cedilla in ALTGR_TABLE note: {note}"

# 6. GNOME input-sources helper
merged, added = ciorba_dex.merge_romanian_standard_sources([("xkb", "us"), ("xkb", "de")])
assert added is True and merged == [("xkb", "us"), ("xkb", "de"), ("xkb", "ro+std")]
merged2, added2 = ciorba_dex.merge_romanian_standard_sources(merged)
assert added2 is False and merged2 == merged

print("DEX rapid unit tests passed")
