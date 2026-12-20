#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "overlay/usr/lib/ciorba"))
import ciorba_radio_data as radio  # noqa: E402

# 1. Categories and default stations
expected_categories = (
    "Manele",
    "Populară",
    "Rock românesc",
    "Lo-fi de gătit",
    "Știri & Chill",
)
assert radio.CATEGORIES == expected_categories, radio.CATEGORIES

for cat in radio.CATEGORIES:
    in_cat = [s for s in radio.DEFAULT_STATIONS if s["category"] == cat]
    assert 2 <= len(in_cat) <= 4, f"{cat} has {len(in_cat)} stations"
    for st in in_cat:
        assert set(st.keys()) == {"name", "url", "category"}
        assert isinstance(st["name"], str) and st["name"].strip()
        assert radio.validate_stream_url(st["url"]), st["url"]

manele = {(s["name"], s["url"]) for s in radio.DEFAULT_STATIONS if s["category"] == "Manele"}
assert manele == {
    ("Radio Pro Manele", "http://radiopromanele.zapto.org:8000/"),
    ("Radiouri Manele", "https://play.wrhradios.com/8044/stream"),
    ("Radio VIP FM Manele", "https://radio.sonicpanel.ro/8270/stream"),
    ("RadioGoogleVirtual Manele Hit", "https://radio.sonicpanel.ro/8104/stream"),
}

assert len(radio.filter_stations(radio.DEFAULT_STATIONS, "Toate")) == len(radio.DEFAULT_STATIONS)
assert len(radio.filter_stations(radio.DEFAULT_STATIONS, "Populară")) >= 2

# 2. URL validation
valid_urls = [
    "http://radiopromanele.zapto.org:8000/",
    "https://ice1.somafm.com/groovesalad-128-aac",
    "http://89.238.227.6:8042/listen.pls",
    "https://stream.example.ro/live?quality=high",
]
for url in valid_urls:
    assert radio.validate_stream_url(url), f"Expected valid: {url}"

invalid_urls = [
    "",
    None,
    123,
    "file:///etc/passwd",
    "javascript:alert(1)",
    "ftp://example.com/stream.mp3",
    "http://",
    "https://",
    "http:///stream",
    "https://:8000/stream",
    "https://example.com/my stream",
    " https://example.com/stream",
    "https://example.com/stream ",
    "https://example.com/stream\n",
    "https://example.com/stream\t",
    "https://example.com/stream\x00",
    "https://example.com:99999/stream",
]
for url in invalid_urls:
    assert not radio.validate_stream_url(url), f"Expected invalid: {url!r}"

# 3. Favorites toggle & filtering
cfg = {"favorites": [], "custom": []}
fav_url = "https://live.rockfm.ro/rockfm.aacp"
assert radio.toggle_favorite(cfg, fav_url) is True
assert cfg["favorites"] == [fav_url]
fav_stations = radio.filter_stations(radio.all_stations(cfg), "Favorite", cfg["favorites"])
assert [s["url"] for s in fav_stations] == [fav_url]

assert radio.toggle_favorite(cfg, fav_url) is False
assert cfg["favorites"] == []
assert radio.toggle_favorite(cfg, "file:///etc/passwd") is False
assert cfg["favorites"] == []

# 4. Custom station add/remove
custom_url = "https://radio.example.ro/ciorba.mp3"
added = radio.add_custom_station(cfg, "  Ciorba FM  ", custom_url, "Lo-fi de gătit")
assert added == {"name": "Ciorba FM", "url": custom_url, "category": "Lo-fi de gătit"}
assert radio.is_custom_station(cfg, custom_url)
assert any(s["url"] == custom_url for s in radio.all_stations(cfg))

# Updating same URL replaces in place without duplicate
updated = radio.add_custom_station(cfg, "Ciorba Chill", custom_url, "Știri & Chill")
assert updated["name"] == "Ciorba Chill"
assert len([s for s in cfg["custom"] if s["url"] == custom_url]) == 1

for bad_args in [
    ("", custom_url, "Manele"),
    ("Test", "javascript:alert(1)", "Manele"),
    ("Test", "https://bad host/stream", "Manele"),
]:
    try:
        radio.add_custom_station(cfg, *bad_args)
        raise AssertionError(f"Expected ValueError for {bad_args!r}")
    except ValueError:
        pass

assert radio.remove_custom_station(cfg, custom_url) is True
assert not radio.is_custom_station(cfg, custom_url)
assert radio.remove_custom_station(cfg, custom_url) is False

# 5. Config path & round-trip
with tempfile.TemporaryDirectory() as tmp:
    with patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}):
        expected_cfg_path = os.path.join(tmp, "ciorba", "radio.json")
        assert radio.config_path() == expected_cfg_path
        assert radio.load_config() == {"favorites": [], "custom": []}

        cfg2 = {"favorites": [fav_url], "custom": []}
        radio.add_custom_station(cfg2, "Post Test", custom_url, "Rock românesc")
        radio.save_config(cfg2)
        assert os.path.isfile(expected_cfg_path)

        loaded = radio.load_config()
        assert loaded == {
            "favorites": [fav_url],
            "custom": [{"name": "Post Test", "url": custom_url, "category": "Rock românesc"}],
        }

    # Corrupt / unsafe config entries are sanitized on load
    bad_path = os.path.join(tmp, "bad.json")
    Path(bad_path).write_text(
        json.dumps({
            "favorites": [fav_url, "file:///etc/passwd", fav_url],
            "custom": [
                {"name": "Ok", "url": "https://ok.ro/live", "category": "Manele"},
                {"name": "Bad", "url": "javascript:1", "category": "Manele"},
                "not-a-dict",
            ],
        }),
        encoding="utf-8",
    )
    sanitized = radio.load_config(bad_path)
    assert sanitized == {
        "favorites": [fav_url],
        "custom": [{"name": "Ok", "url": "https://ok.ro/live", "category": "Manele"}],
    }

# 6. lock-status.json merge preserving "weather" and 0700 dir
with tempfile.TemporaryDirectory() as tmp_runtime:
    ciorba_dir = Path(tmp_runtime) / "ciorba"
    ciorba_dir.mkdir(mode=0o700)
    status_file = ciorba_dir / "lock-status.json"
    status_file.write_text(
        json.dumps({"weather": "București · 14 °C · Senin"}),
        encoding="utf-8",
    )

    out_path = radio.update_lock_radio_status("Rock FM România", runtime_dir=tmp_runtime)
    assert out_path == str(status_file)
    assert stat.S_IMODE(ciorba_dir.stat().st_mode) == 0o700
    merged = json.loads(status_file.read_text(encoding="utf-8"))
    assert merged == {
        "weather": "București · 14 °C · Senin",
        "radio": "Rock FM România",
    }

    radio.update_lock_radio_status(None, runtime_dir=tmp_runtime)
    cleared = json.loads(status_file.read_text(encoding="utf-8"))
    assert cleared == {"weather": "București · 14 °C · Senin"}

    with patch.dict(os.environ, {"XDG_RUNTIME_DIR": tmp_runtime}):
        radio.update_lock_radio_status("Radio Pro Manele")
        merged_env = json.loads(status_file.read_text(encoding="utf-8"))
        assert merged_env == {
            "weather": "București · 14 °C · Senin",
            "radio": "Radio Pro Manele",
        }
        radio.update_lock_radio_status("")
        cleared_env = json.loads(status_file.read_text(encoding="utf-8"))
        assert cleared_env == {"weather": "București · 14 °C · Senin"}

# 7. Ensure Romanian comma-below diacritics (no cedilla U+015F/U+0163) in all 3 files
for rel in (
    "overlay/usr/lib/ciorba/ciorba_radio_data.py",
    "overlay/usr/bin/ciorba-radio",
    "tests/radio-test.py",
):
    text = (ROOT / rel).read_text(encoding="utf-8")
    assert "\u015f" not in text and "\u0163" not in text and "\u015e" not in text and "\u0162" not in text, rel

print("Radio data, config, validation, and lock-status checks passed")
